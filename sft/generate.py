"""Stage 2: seeds -> transcripts (LLM), with rule checks, an LLM judge and retries.

  python3 -m sft.generate --seeds runs/pilot/seeds/T1_service.jsonl --out runs/pilot/text \
      --url http://127.0.0.1:8000/v1 --model openai/gpt-oss-120b --workers 32

Output (resumable; finished ids are skipped):
  <out>/dialogues/<id>.json   renderer input ({"utterances": [...]}, S2 = agent, S1 = user)
  <out>/meta/<id>.json        seed, system prompt, context, raw transcript, checks, judge, attempts
  <out>/_failed/<id>.json     samples that failed every attempt (with the reasons)
  <out>/report_<seeds>.json   counts and pass rates
"""
import argparse, json, os, random, time, collections
from concurrent.futures import ThreadPoolExecutor, as_completed
from . import common, prompts, checks


def system_prompt(s, A):
    if s.get("role_context"):
        return s["role_context"]
    if s["track"] == "T3_qa":
        return A["teacher_role_prompt"]
    return A["role_prompt"]


def prepare(s, llm, rng):
    """Track-specific steps before the transcript (role context, knowledge context, roleplay situation)."""
    t = s["track"]
    if s.get("domain"):   # T1, and T5 service-type traps
        j, _ = llm.chat_json(*prompts.role_context(s))
        s["role_context"], s["summary"] = j["role_context"].strip(), j["summary"].strip()
    elif t == "T2_knowledge":
        j, _ = llm.chat_json(*prompts.knowledge_context(s))
        s["context_title"], s["context"], s["summary"] = j["title"], j["context"].strip(), j["summary"].strip()
        s["context_source"] = "llm"   # TODO: swap in real Wikipedia/StackExchange paragraphs, as Moshi did
    elif t == "T4_style" and s["mode"] == "roleplay":
        j, _ = llm.chat_json(*prompts.roleplay_situation(s))
        sits = [x for x in j["situations"] if isinstance(x, str) and x.strip()]
        s["situation"] = rng.choice(sits)


def one(s, llm, A, T, args):
    rng = random.Random(s["id"])
    tcfg = T["tracks"][s["track"]]
    attempts, last_issues = [], []
    prepare(s, llm, rng)
    for k in range(args.retries + 1):
        sys_, user = prompts.transcript(s, A)
        if last_issues:
            user += "\n\nA previous draft had these problems, avoid them: " + "; ".join(last_issues[:8])
        try:
            j, usage = llm.chat_json(sys_, user)
            utts = j["utterances"]
        except Exception as e:
            attempts.append({"error": str(e)[:300]}); last_issues = ["return valid JSON exactly in the schema"]; continue
        relabels = checks.repair(utts) if isinstance(utts, list) else 0
        rule = checks.check(s, utts, tcfg)
        verdict = None
        if not rule:
            try:
                verdict, _ = llm.chat_json(*prompts.judge(s, utts), temperature=0.0, effort=args.judge_effort)
            except Exception as e:
                verdict = {"error": str(e)[:300]}
        ok = not rule and verdict and verdict.get("facts_ok") and verdict.get("intent_ok") and verdict.get("speakable_ok", True) \
            and int(verdict.get("natural", 0) or 0) >= args.min_natural
        attempts.append({"rule_issues": rule, "judge": verdict, "n_utts": len(utts), "relabelled": relabels})
        if ok:
            return s, utts, attempts
        last_issues = rule or [str(x) for x in (verdict or {}).get("issues", [])] or ["improve naturalness"]
    return s, None, attempts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--model", default="openai/gpt-oss-120b")
    ap.add_argument("--reasoning-effort", default="low")
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--retries", type=int, default=2, help="extra transcript attempts after a failed check")
    ap.add_argument("--min-natural", type=int, default=3)
    ap.add_argument("--judge-effort", default="medium", help="reasoning effort for the judge (stricter than the writer)")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    A, T = common.assistant(), common.tracks()
    llm = common.LLM(a.url, a.model, a.reasoning_effort, a.max_tokens)
    for d in ("dialogues", "meta", "_failed"):
        os.makedirs(f"{a.out}/{d}", exist_ok=True)
    seeds = common.read_jsonl(a.seeds)
    todo = [s for s in seeds if not (os.path.exists(f"{a.out}/dialogues/{s['id']}.json") or os.path.exists(f"{a.out}/_failed/{s['id']}.json"))]
    if a.limit:
        todo = todo[: a.limit]
    print(f"{len(seeds)} seeds, {len(seeds) - len(todo)} already done, generating {len(todo)} with {a.workers} workers", flush=True)
    t0, stats = time.time(), collections.Counter()
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(one, s, llm, A, T, a): s for s in todo}
        for i, f in enumerate(as_completed(futs), 1):
            s = futs[f]
            try:
                s, utts, attempts = f.result()
            except Exception as e:
                utts, attempts = None, [{"error": f"prepare failed: {str(e)[:300]}"}]
            meta = {"id": s["id"], "seed": s, "system_prompt": system_prompt(s, A) if utts else None,
                    "transcript": utts, "attempts": attempts, "generator": {"model": a.model, "reasoning_effort": a.reasoning_effort}}
            if utts:
                json.dump(checks.to_renderer(utts), open(f"{a.out}/dialogues/{s['id']}.json", "w"), ensure_ascii=False, indent=1)
                json.dump(meta, open(f"{a.out}/meta/{s['id']}.json", "w"), ensure_ascii=False, indent=1)
                stats["ok"] += 1; stats[f"ok_after_{len(attempts)}_attempts"] += 1
            else:
                json.dump(meta, open(f"{a.out}/_failed/{s['id']}.json", "w"), ensure_ascii=False, indent=1)
                stats["failed"] += 1
            if i % 10 == 0 or i == len(todo):
                el = time.time() - t0
                print(f"[{i}/{len(todo)}] ok {stats['ok']} failed {stats['failed']} | {i / el * 60:.1f} samples/min", flush=True)
    rep = {"seeds": a.seeds, "generated": len(todo), **stats, "minutes": round((time.time() - t0) / 60, 1)}
    json.dump(rep, open(f"{a.out}/report_{os.path.basename(a.seeds).replace('.jsonl', '')}.json", "w"), indent=1)
    print(json.dumps(rep), flush=True)


if __name__ == "__main__":
    main()
