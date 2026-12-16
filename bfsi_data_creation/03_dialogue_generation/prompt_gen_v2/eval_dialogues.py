"""Compare dialogue runs on turn retention and logic retention (4 Dec 2026).

Each run folder is what generate_dialogues.py wrote: passed dialogues as <sid>/<id>.json, failed ones as
_failed/<sid>/<id>.json. Every dialogue is scored against the script it was made from.

Automatic metrics (no model): the generate_dialogues.py checks, turn count, words per turn, repeated content.
Judge (an LLM via vLLM): for each dialogue, blind (no run or model name, shuffled order), per turn:
  beat   followed / partial / missed      - does the turn do what its beat says (turn retention)
  fact   ok / minor / major / na          - is what it says true to the clause text in the script (logic retention)
and per dialogue: follow-up answered correctly, summary consistent with the call, turns that do not respond to the
previous turn, contradictions, facts not in the clauses.

  python3 eval_dialogues.py --runs qwen=../eval/qwen gptoss=../eval/gptoss --judge-model <path> --tp 2 --out ../eval
  python3 eval_dialogues.py --runs ... --no-judge        (automatic metrics only, no GPU)
"""
import argparse, glob, json, os, random, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate_dialogues as G
import judge as J

# The judge prompt and parsing live in judge.py (shared with generate_dialogues.py).


def load_run(folder, meta):
    """{file: (texts, passed_checks)} for every script in meta; missing dialogues are left out."""
    out = {}
    for f in meta:
        p, q = os.path.join(folder, f), os.path.join(folder, "_failed", f)
        if os.path.exists(p):
            out[f] = ([u["text"] for u in json.load(open(p, encoding="utf-8"))["utterances"]], True)
        elif os.path.exists(q):
            out[f] = (json.load(open(q, encoding="utf-8")).get("texts") or [], False)
    return out


def ngrams(text, n=4):
    w = re.findall(r"[a-z']+", text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def auto_metrics(texts, rec, script):
    errs, warns = G.check(texts, rec, script) if texts else (["no output"], [])
    kinds = Counter(re.sub(r"^turn \d+: ", "", e).split(" (")[0].split(":")[0] for e in errs)
    agent = [x for t, x in zip(rec["turns"], texts) if t["speaker"] == "Agent"]
    words = [len(x.split()) for x in texts]
    seen, repeated = set(), 0
    for i, x in enumerate(texts):
        g = ngrams(x)
        if i != len(texts) - 3 and g and len(g & seen) / len(g) > 0.5:   # the customer's summary turn may repeat
            repeated += 1
        seen |= g
    return {"passes_checks": not errs, "check_errors": len(errs), "error_kinds": dict(kinds),
            "turn_count_ok": len(texts) == len(rec["turns"]),
            "avg_words": round(sum(words) / len(words), 1) if words else 0,
            "agent_max_words": max((len(x.split()) for x in agent), default=0),
            "repeated_turns": repeated}


def summarise(rows):
    n = len(rows)
    s = {"dialogues": n}
    s["passes_checks_first_try"] = sum(r["auto"]["passes_checks"] for r in rows)
    s["turn_count_ok"] = sum(r["auto"]["turn_count_ok"] for r in rows)
    s["avg_words_per_turn"] = round(sum(r["auto"]["avg_words"] for r in rows) / n, 1)
    s["max_agent_turn_words"] = max(r["auto"]["agent_max_words"] for r in rows)
    s["repeated_turns_total"] = sum(r["auto"]["repeated_turns"] for r in rows)
    ek = Counter()
    for r in rows:
        ek.update(r["auto"]["error_kinds"])
    s["check_failures_by_kind"] = dict(ek.most_common())
    J = [r["judge"] for r in rows if r.get("judge")]
    if J:
        bt = Counter(t.get("beat") for j in J for t in j["turns"])
        ft = Counter(t.get("fact") for j in J for t in j["turns"])
        tot = sum(bt.values())
        s["judged_dialogues"] = len(J)
        s["beat_followed_pct"] = round(100 * bt["followed"] / tot, 1)
        s["beat_partial_pct"] = round(100 * bt["partial"] / tot, 1)
        s["beat_missed_pct"] = round(100 * bt["missed"] / tot, 1)
        s["turn_retention_score"] = round(100 * (bt["followed"] + 0.5 * bt["partial"]) / tot, 1)
        fact_turns = ft["ok"] + ft["minor"] + ft["major"]
        s["fact_turns"] = fact_turns
        s["fact_ok_pct"] = round(100 * ft["ok"] / fact_turns, 1) if fact_turns else None
        s["fact_minor"] = ft["minor"]
        s["fact_major"] = ft["major"]
        s["dialogues_with_major_error"] = sum(any(t.get("fact") == "major" for t in j["turns"]) for j in J)
        s["followup_correct"] = dict(Counter(j.get("followup_correct") for j in J))
        s["summary_consistent"] = dict(Counter(j.get("summary_consistent") for j in J))
        s["non_responsive_turns_total"] = sum(len(j.get("non_responsive_turns") or []) for j in J)
        s["contradictions_total"] = sum(len(j.get("contradictions") or []) for j in J)
        s["invented_facts_total"] = sum(len(j.get("invented") or []) for j in J)
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="+", required=True, help="name=folder, e.g. qwen=../eval/qwen")
    ap.add_argument("--scripts", default=os.path.join(HERE, "..", "Generated_Scenerios"))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "eval"))
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--judge-model", default="/fsx/opensource-models/hub/models--openai--gpt-oss-120b/snapshots/"
                                             "b5c939de8f754692c1647ca79fbf85e8c1e70f8a")
    ap.add_argument("--reasoning-effort", default="medium")
    ap.add_argument("--tp", type=int, default=2)
    ap.add_argument("--gpu-mem", type=float, default=0.85)
    ap.add_argument("--max-model-len", type=int, default=24576)
    ap.add_argument("--max-tokens", type=int, default=12000)
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()

    meta = {}
    for fn in sorted(glob.glob(os.path.join(a.scripts, "metadata", "*_meta.json"))):
        for r in json.load(open(fn, encoding="utf-8"))["records"]:
            meta[r["file"]] = r
    scripts = {f: json.load(open(os.path.join(a.scripts, f), encoding="utf-8")) for f in meta}
    runs = dict(x.split("=", 1) for x in a.runs)
    rows = []
    for name, folder in runs.items():
        got = load_run(folder, meta)
        print(f"{name}: {len(got)} of {len(meta)} dialogues in {folder}")
        for f, (texts, passed) in sorted(got.items()):
            rows.append({"run": name, "file": f, "plan": meta[f]["plan"], "texts": texts,
                         "auto": auto_metrics(texts, meta[f], scripts[f])})

    if not a.no_judge:
        jobs = [{"file": r["file"], "rec": meta[r["file"]], "messages": J.messages(scripts[r["file"]], meta[r["file"]], r["texts"]),
                 "row": r} for r in rows if r["texts"]]
        random.Random(a.seed).shuffle(jobs)                      # blind: runs interleaved, no run name in the prompt
        a.model = a.judge_model
        backend = G.VLLMBackend(a)
        todo = jobs
        for rnd in range(3):
            if not todo:
                break
            raws = backend.generate(todo, a.seed + 1000 * rnd, effort=a.reasoning_effort, temperature=a.temperature, structured=False)
            nxt = []
            for j, raw in zip(todo, raws):
                d = J.parse(raw)
                if d is None:
                    nxt.append(j)
                else:
                    j["row"]["judge"] = d
            print(f"judge round {rnd + 1}: {len(todo) - len(nxt)} parsed, {len(nxt)} to retry")
            todo = nxt

    os.makedirs(a.out, exist_ok=True)
    summary = {name: summarise([r for r in rows if r["run"] == name]) for name in runs}
    json.dump({"summary": summary, "dialogues": rows}, open(os.path.join(a.out, "eval_results.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
