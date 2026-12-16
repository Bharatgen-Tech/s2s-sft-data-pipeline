#!/usr/bin/env python3
"""Dialogues from Claude through the Message Batches API, in three steps, so that the step that needs Claude access can be
run by anyone who has it (another team, another machine) and the rest stays here.

  1. export   (here, no credentials, standard library only)
       builds one request per script and writes them to <work>/requests.jsonl, plus <work>/files.json (the scripts
       included) and a token and cost estimate. Nothing is sent anywhere.
  2. run      (wherever Claude API access is; needs `pip install anthropic` and a sign-in: `ant auth login`, or
               ANTHROPIC_API_KEY)
       sends <work>/requests.jsonl as Message Batches (split to fit the batch limits), waits, and writes
       <work>/results.jsonl. Resumable: batch IDs are kept in <work>/batches.json.
  3. import   (here, standard library only)
       turns results.jsonl into <work>/responses/<scenario>/<id>.json and prints the token use and cost. Then the usual
       checks, marker repair and timing:
         python3 generate_dialogues.py --backend file --responses <work>/responses --files <work>/files.json \\
             --scripts <scripts> --out <dialogues> --retries 0
  Retry round: `export --retry-from <dialogues>` writes requests only for the dialogues that failed the checks, each
  with the errors of its last attempt, into a new work folder; run, import and check that folder the same way, adding
  --retry-failed to generate_dialogues.py.

The prompt is the one generate_dialogues.py gives the local models (same SYSTEM, beats and RULES), plus the ten
hand-written reference dialogues in examples/ as examples of the style (7 Dec 2026: Priti preferred them to the
gpt-oss output). The examples and the instructions form a shared, cached system prompt; each request adds one script.
The answer is JSON in the same {"turns": [...]} form, enforced with structured outputs.

Examples:
  # 52-script pilot (one per plan), Sonnet:
  python3 claude_batch.py export --scripts ../scenarios_100k/10k --per-scenario 6 --model claude-sonnet-5-5 --work ../claude_work/pilot_sonnet
  python3 claude_batch.py run    --work ../claude_work/pilot_sonnet          # where the API access is
  python3 claude_batch.py import --work ../claude_work/pilot_sonnet
  # a whole part:
  python3 claude_batch.py export --scripts ../scenarios_100k/10k --model claude-sonnet-5-5 --work ../claude_work/10k_r1
"""
import argparse
import glob
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate_dialogues as G  # noqa: E402  (prompt, schema and job selection are shared with the local-model route)

# $ per million tokens, standard rate (cached 3 Nov 2026); the Batch API charges half. Cache writes 1.25x input,
# cache reads 0.1x input. Check current prices before quoting them.
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50)}
BATCH_DISCOUNT = 0.5
MAX_REQ, MAX_BYTES = 100_000, 200 * 2**20       # batch limits are 100,000 requests / 256 MB; leave room

EXAMPLES_NOTE = """EXAMPLES
Below are reference dialogues written for other scripts. They show the style wanted: short spoken turns, backchannels
and cut-ins marked as the beats ask, plain answers without reading clauses out, natural Indian English, emotion carried
by the wording. They are not templates: take every fact, name, number and turn from your own script, never from an
example. Each example is the JSON you would return."""


def cid(f):
    """custom_id for a script file: letters, digits, _ and - only ("S01/BFSI-0009a53ae3ce.json" -> "S01__BFSI-0009a53ae3ce")."""
    return f[:-5].replace("/", "__")


def fname(custom_id):
    return custom_id.replace("__", "/") + ".json"


def schema():
    # The turn count is checked afterwards (generate_dialogues.check); the schema only fixes the shape.
    return {"type": "object", "required": ["turns"], "additionalProperties": False,
            "properties": {"turns": {"type": "array",
                                     "items": {"type": "object", "required": ["turn", "text"], "additionalProperties": False,
                                               "properties": {"turn": {"type": "integer"}, "text": {"type": "string"}}}}}}


def load_examples(folder, meta_by_id, skip=None):
    parts = []
    for p in sorted(glob.glob(os.path.join(folder, "*", "*.json"))):
        f = os.path.relpath(p, folder)
        if f == skip:
            continue
        d = json.load(open(p, encoding="utf-8"))
        rec = meta_by_id.get(os.path.basename(f)[:-5])
        head = f"Example: {f.split('/')[0]}" + (f", plan {rec['plan']}, customer {' -> '.join(dict.fromkeys(t['emotion'] for t in rec['turns'] if t['speaker'] == 'Customer'))}"
                                                if rec else "")
        parts.append(head + "\n" + json.dumps({"turns": d["turns"]}, ensure_ascii=False))
    return parts


def select(a, meta):
    jobs = [{"file": f, "rec": r} for f, r in sorted(meta.items())]
    if a.scenarios:
        keep = set(a.scenarios.split(","))
        jobs = [j for j in jobs if j["rec"]["scenario"] in keep]
    if a.files:
        want = set(json.load(open(a.files)))
        jobs = [j for j in jobs if j["file"] in want]
    if a.per_scenario:          # as generate_dialogues.py: spread over the plans first
        picked = []
        for sid in sorted({j["rec"]["scenario"] for j in jobs}):
            by_plan = {}
            for j in jobs:
                if j["rec"]["scenario"] == sid:
                    by_plan.setdefault(j["rec"]["plan"], []).append(j)
            order = [g[i] for i in range(max(map(len, by_plan.values()))) for g in by_plan.values() if i < len(g)]
            picked += order[:a.per_scenario]
        jobs = picked
    if a.limit:
        jobs = jobs[:a.limit]
    return jobs


def export(a):
    if os.path.exists(os.path.join(a.work, "requests.jsonl")):
        sys.exit(f"{a.work}/requests.jsonl exists; use a new --work folder (nothing is overwritten)")
    meta = {}
    for fn in sorted(glob.glob(os.path.join(a.scripts, "metadata", "*_meta.json"))):
        for r in json.load(open(fn, encoding="utf-8"))["records"]:
            meta[r["file"]] = r
    if not meta:
        sys.exit(f"no metadata in {a.scripts}/metadata")
    feedback = {}
    if a.retry_from:
        # the dialogues that failed the checks, with the errors of their last attempt
        failed = {}
        for rp in glob.glob(os.path.join(a.retry_from, "report*.json")):
            failed.update({f: v for f, v in json.load(open(rp, encoding="utf-8")).get("dialogues", {}).items()
                           if v["status"] == "fail"})
        meta = {f: r for f, r in meta.items() if f in failed}
        # "not valid JSON" with no answer at all was an API error or a refusal, not a mistake to tell the model about
        feedback = {f: [e for e in v.get("errors", []) if not e.startswith("output is not valid JSON")] for f, v in failed.items()}
        print(f"{len(meta)} failed dialogues in {a.retry_from}")
    ex_files = {os.path.relpath(p, a.examples) for p in glob.glob(os.path.join(a.examples, "*", "*.json"))} if a.examples else set()
    if not a.include_examples:
        # the example dialogues' own scripts are left out: they would not share the cached prompt, and a test on them
        # would only show that the model can copy what it was just shown
        meta = {f: r for f, r in meta.items() if f not in ex_files}
    jobs = select(a, meta)
    if not jobs:
        sys.exit("no scripts selected")
    by_id = {r["id"]: r for r in meta.values()} if not a.retry_from else {}
    if not by_id:
        for fn in glob.glob(os.path.join(a.scripts, "metadata", "*_meta.json")):
            by_id.update({r["id"]: r for r in json.load(open(fn, encoding="utf-8"))["records"]})

    def system_for(skip=None):
        text = G.SYSTEM.replace("Return JSON only.", "").strip()
        if a.examples:
            text += "\n\n" + EXAMPLES_NOTE + "\n\n" + "\n\n".join(load_examples(a.examples, by_id, skip))
        text += "\n\nReturn JSON only."
        # one cached block: identical bytes in every request, so the batch can reuse it
        return [{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}]

    shared = system_for()
    os.makedirs(a.work, exist_ok=True)
    n_in = n_sys = 0
    with open(os.path.join(a.work, "requests.jsonl"), "w", encoding="utf-8") as out:
        for j in jobs:
            script = json.load(open(os.path.join(a.scripts, j["file"]), encoding="utf-8"))
            user = G.build_messages(script, j["rec"])[1]["content"]
            if feedback.get(j["file"]):
                user += ("\n\nA previous attempt at this dialogue was rejected for these reasons; avoid them:\n"
                         + "\n".join("- " + e for e in feedback[j["file"]]))
            # an example written for this very script is left out of its own prompt
            system = system_for(skip=j["file"]) if j["file"] in ex_files else shared
            params = {"model": a.model, "max_tokens": a.max_tokens, "system": system,
                      "messages": [{"role": "user", "content": user}],
                      "output_config": {"effort": a.effort, "format": {"type": "json_schema", "schema": schema()}}}
            out.write(json.dumps({"custom_id": cid(j["file"]), "params": params}, ensure_ascii=False) + "\n")
            n_in += len(user) / 4
            n_sys = len(system[0]["text"]) / 4
    json.dump([j["file"] for j in jobs], open(os.path.join(a.work, "files.json"), "w"), indent=0)
    json.dump({"scripts": os.path.abspath(a.scripts), "model": a.model, "effort": a.effort, "count": len(jobs),
               "retry_from": a.retry_from, "examples": a.examples, "created": time.strftime("%Y-%m-%d %H:%M")},
              open(os.path.join(a.work, "export.json"), "w"), indent=1)
    # rough estimate: ~4 characters per token; output ~1,200 tokens of dialogue plus thinking at this effort
    out_tok = {"low": 2000, "medium": 3500, "high": 6000}.get(a.effort, 4000)
    n = len(jobs)
    print(f"{n} requests -> {a.work}/requests.jsonl ({os.path.getsize(os.path.join(a.work, 'requests.jsonl')) / 2**20:.0f} MB)")
    print(f"per request about {n_in / n:,.0f} script tokens + {n_sys:,.0f} shared (cached) + ~{out_tok:,} output tokens")
    print("rough cost with the Batch API (x 0.5), shared part counted as cache reads; check current prices:")
    for m, (pi, po) in PRICES.items():
        cost = n * ((n_in / n) * pi + n_sys * pi * 0.1 + out_tok * po) / 1e6 * BATCH_DISCOUNT
        print(f"  {m:20s} ~${cost:,.0f}" + ("   <- chosen" if m == a.model else ""))
    print("Nothing has been sent. Next: claude_batch.py run --work", a.work, "(where the Claude API access is)")


def run(a):
    try:
        import anthropic
    except ImportError:
        sys.exit("needs the anthropic package: pip install anthropic (in a container or virtual environment)")
    client = anthropic.Anthropic()          # ANTHROPIC_API_KEY, or the profile from `ant auth login`
    req_path = os.path.join(a.work, "requests.jsonl")
    state_path = os.path.join(a.work, "batches.json")
    state = json.load(open(state_path)) if os.path.exists(state_path) else {"batches": []}
    if not state["batches"]:
        chunk, size, chunks = [], 0, []
        for line in open(req_path, encoding="utf-8"):
            if chunk and (len(chunk) >= MAX_REQ or size + len(line.encode()) > MAX_BYTES):
                chunks.append(chunk)
                chunk, size = [], 0
            chunk.append(json.loads(line))
            size += len(line.encode())
        if chunk:
            chunks.append(chunk)
        for k, c in enumerate(chunks):
            b = client.messages.batches.create(requests=c)
            state["batches"].append({"id": b.id, "requests": len(c)})
            json.dump(state, open(state_path, "w"), indent=1)       # saved after each, so a restart does not resubmit
            print(f"batch {k + 1}/{len(chunks)}: {b.id} ({len(c)} requests)", flush=True)
    while True:
        status = [client.messages.batches.retrieve(b["id"]) for b in state["batches"]]
        done = sum(s.processing_status == "ended" for s in status)
        counts = {k: sum(getattr(s.request_counts, k) for s in status) for k in ("processing", "succeeded", "errored", "expired")}
        print(time.strftime("%H:%M"), f"{done}/{len(status)} batches ended", counts, flush=True)
        if done == len(status):
            break
        time.sleep(a.poll)
    res_path = os.path.join(a.work, "results.jsonl")
    n = 0
    with open(res_path + ".part", "w", encoding="utf-8") as out:
        for b in state["batches"]:
            for r in client.messages.batches.results(b["id"]):
                row = {"custom_id": r.custom_id, "type": r.result.type}
                if r.result.type == "succeeded":
                    msg = r.result.message
                    row["stop_reason"] = msg.stop_reason
                    row["text"] = next((blk.text for blk in msg.content if blk.type == "text"), "")
                    row["model"] = msg.model
                    u = msg.usage
                    row["usage"] = {k: getattr(u, k, 0) or 0 for k in ("input_tokens", "output_tokens",
                                                                      "cache_creation_input_tokens", "cache_read_input_tokens")}
                elif r.result.type == "errored":
                    row["error"] = str(r.result.error)
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                n += 1
    os.replace(res_path + ".part", res_path)
    print(f"{n} results -> {res_path}. Next, where the scripts are: claude_batch.py import --work {a.work}")


def do_import(a):
    res_path = os.path.join(a.work, "results.jsonl")
    dst = os.path.join(a.work, "responses")
    if os.path.exists(dst):
        sys.exit(f"{dst} exists; nothing is overwritten (move it to _archive first)")
    ok = bad = 0
    tok = {"input_tokens": 0, "output_tokens": 0, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
    models, why = set(), {}
    for line in open(res_path, encoding="utf-8"):
        r = json.loads(line)
        if r["type"] != "succeeded" or r.get("stop_reason") not in ("end_turn", None) or not r.get("text"):
            bad += 1
            why[r.get("stop_reason") or r["type"]] = why.get(r.get("stop_reason") or r["type"], 0) + 1
            continue                       # no file: generate_dialogues.py marks it failed, and a retry round redoes it
        p = os.path.join(dst, fname(r["custom_id"]))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(r["text"])
        ok += 1
        models.add(r.get("model"))
        for k in tok:
            tok[k] += r.get("usage", {}).get(k, 0)
    print(f"{ok} dialogues -> {dst}; {bad} without a usable answer {why or ''}")
    print("tokens:", {k: f"{v:,}" for k, v in tok.items()})
    for m in models:
        if m in PRICES:
            pi, po = PRICES[m]
            cost = (tok["input_tokens"] * pi + tok["cache_creation_input_tokens"] * pi * 1.25
                    + tok["cache_read_input_tokens"] * pi * 0.1 + tok["output_tokens"] * po) / 1e6 * BATCH_DISCOUNT
            print(f"cost at {m} batch prices: ~${cost:,.2f}")
    exp = json.load(open(os.path.join(a.work, "export.json")))
    print("Next:\n  python3 generate_dialogues.py --backend file --responses", dst, "--files", os.path.join(a.work, "files.json"),
          "--scripts", exp["scripts"], "--out <dialogues folder> --retries 0" + (" --retry-failed" if exp.get("retry_from") else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export", help="write the requests (no credentials needed)")
    e.add_argument("--scripts", required=True, help="a part folder, e.g. ../scenarios_100k/10k")
    e.add_argument("--work", required=True, help="new folder for requests, results and responses")
    e.add_argument("--model", default="claude-opus-5-5", help="claude-opus-5-5 / claude-sonnet-5-5 / claude-haiku-5-5")
    e.add_argument("--effort", default="low", help="thinking effort: low / medium / high (more effort, more output tokens)")
    e.add_argument("--max-tokens", type=int, default=16000)
    e.add_argument("--examples", default=os.path.join(HERE, "examples"),
                   help="folder of reference dialogues <scenario>/<id>.json; '' for none")
    e.add_argument("--scenarios")
    e.add_argument("--files", help="only these scripts: a JSON list of <scenario>/<id>.json")
    e.add_argument("--per-scenario", type=int)
    e.add_argument("--limit", type=int)
    e.add_argument("--include-examples", action="store_true",
                   help="also the scripts the example dialogues were written for (left out by default)")
    e.add_argument("--retry-from", help="a dialogues folder: export only its failed dialogues, with their errors")
    r = sub.add_parser("run", help="send the batches and collect the results (needs Claude API access)")
    r.add_argument("--work", required=True)
    r.add_argument("--poll", type=int, default=120, help="seconds between status checks")
    i = sub.add_parser("import", help="turn results.jsonl into response files for generate_dialogues.py --backend file")
    i.add_argument("--work", required=True)
    a = ap.parse_args()
    {"export": export, "run": run, "import": do_import}[a.cmd](a)


if __name__ == "__main__":
    main()
