"""Check every answer hint in the question bank against the clause text it cites (4 Dec 2026).

Why: the hints are written once and reused by every dialogue for that question and policy, so a hint the clause
does not support turns into the same wrong statement in hundreds of dialogues. Two found so far: S02-Q3 for
HDFC-OS (marked "yes", the clause says no) and S02-Q8 for NIVA-RA2 ("only if you chose the co-payment option",
which the clause text does not say).

For each question x policy answer in question_bank/<scenario>.json:
  in code   the cited sections exist for that policy; figures in the hint appear in the clause text
  judge     an LLM (blind, low temperature) reads the question, the answer type and hint, and the clause text, and says
            whether the clause supports it: supported / partly / unsupported / contradicted, with the parts it cannot
            find and a quote as evidence
Output: <out>/hint_audit.json (everything) and <out>/hint_audit.md (the ones a person should look at first, with the
clause text, then the rest).

  python3 audit_hints.py --scenarios S02,S04                  # on a GPU node, see run_audit_hints.sbatch
  python3 audit_hints.py --scenarios S02,S04 --no-judge       # code checks only, no GPU
"""
import argparse, json, os, re, sys, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate_dialogues as G
from spoken import normalize

SYSTEM = ("You check answer notes written for an insurance helpline against the policy clause text they cite. You "
          "accept only what the clause text itself says; general knowledge about insurance does not count.")

RULES = """The answer note says how the assistant should answer the customer's question from the clause text. A note may
start with "yes:" or "no:", which is the literal answer to the question.
The answer type is a category for the call plan, NOT a literal yes or no:
  "yes"        = the clause gives a clear answer, usually reassuring (it may be "no" to the literal question,
                 e.g. "is that blocked?" -> "no, accidents are covered" is type "yes");
  "limit"      = the clause gives an answer that sets a limit or condition the customer may not like;
  "not_stated" = the clause text does not answer the question, so the assistant must say so.

Judge:
- "verdict": "supported" if every statement in the note and its answer type follow from the clause text;
  "partly" if the main point is supported but a detail is not in the clause text; "unsupported" if the main point is
  not in the clause text; "contradicted" if the clause text says something different.
  For "not_stated": "supported" if the clause text indeed does not answer the question, "contradicted" if it does.
- "type_ok": true if the answer type fits the clause text as defined above (a clear answer / a limiting answer /
  no answer), else false.
- "not_in_clause": list of the statements in the note that the clause text does not contain.
- "evidence": the shortest quote from the clause text that decides the verdict (empty if none).
- "suggested_note": if the verdict is not "supported", a corrected note using only the clause text; else "".

Return JSON only:
{"verdict": "...", "type_ok": true, "not_in_clause": [], "evidence": "...", "suggested_note": ""}"""


def messages(question, ans, clauses):
    user = "\n".join([f"QUESTION FROM THE CUSTOMER: {question}", "",
                      f"ANSWER TYPE: {ans['type']}", f"ANSWER NOTE: {ans['hint']}", "",
                      "CLAUSE TEXT:", *[f"[{k}] {t}" for k, t in clauses], "", RULES])
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def parse(raw):
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", raw, re.S)
    for cand in (raw, m.group(0) if m else None):
        if cand:
            try:
                d = json.loads(cand)
                if isinstance(d, dict) and "verdict" in d:
                    return d
            except json.JSONDecodeError:
                pass
    return None


def code_checks(ans, clauses):
    issues = []
    text = " ".join(t for _, t in clauses)
    if not clauses:
        issues.append("none of the cited sections exist for this policy")
    if ans["type"] != "not_stated" and clauses:
        have = set(G.spoken_numbers(normalize(text))) | set(G.spoken_numbers(text))
        for k in list(have):
            if 0 < k <= 1200 and k % 12 == 0:
                have.add(k // 12)
        odd = [v for v in G.spoken_numbers(normalize(ans["hint"])) if v not in have and v != 1]
        if odd:
            issues.append(f"figures in the hint not in the clause text: {odd}")
    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenarios", default="S02,S04")
    ap.add_argument("--bank", default=os.path.join(HERE, "..", "question_bank"))
    ap.add_argument("--policies", default=os.path.join(HERE, "..", "policies", "policies.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "review"))
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--model", default=G.GPT_OSS)
    ap.add_argument("--tp", type=int, default=2)
    a = ap.parse_args()

    pol = {p["policy_id"]: p for p in json.load(open(a.policies, encoding="utf-8"))["policies"]}
    items = []
    for sid in a.scenarios.split(","):
        bank = json.load(open(os.path.join(a.bank, f"{sid}.json"), encoding="utf-8"))
        for q in bank["questions"]:
            for pid, ans in q["answers"].items():
                p = pol.get(pid)
                secs = (p or {}).get("sections", {})
                clauses = [(f"{k}, clause {secs[k].get('clause', '')}", secs[k]["text"]) for k in ans.get("sections", []) if k in secs]
                missing = [k for k in ans.get("sections", []) if k not in secs]
                it = {"scenario": sid, "question_id": q["id"], "question": q["ask"], "policy_id": pid,
                      "policy": (p or {}).get("name", "(policy not in policies.json)"), "type": ans["type"],
                      "hint": ans["hint"], "sections": ans.get("sections", []), "missing_sections": missing,
                      "clauses": clauses, "code_issues": code_checks(ans, clauses)}
                if missing:
                    it["code_issues"].append(f"sections not found for this policy: {missing}")
                items.append(it)
    print(f"{len(items)} answer hints in {a.scenarios}")

    if not a.no_judge:
        ns = types.SimpleNamespace(model=a.model, tp=a.tp, max_model_len=16384, gpu_mem=0.85, seed=5,
                                   temperature=0.2, max_tokens=6000, reasoning_effort="medium")
        backend = G.VLLMBackend(ns)
        jobs = [{"rec": {"turns": []}, "messages": messages(it["question"], it, it["clauses"]), "it": it}
                for it in items if it["clauses"]]
        todo = jobs
        for rnd in range(3):
            if not todo:
                break
            raws = backend.generate(todo, 5 + 100 * rnd, structured=False)
            nxt = []
            for j, raw in zip(todo, raws):
                d = parse(raw)
                (nxt.append(j) if d is None else j["it"].__setitem__("judge", d))
            print(f"judge round {rnd + 1}: {len(todo) - len(nxt)} parsed, {len(nxt)} to retry")
            todo = nxt

    order = {"contradicted": 0, "unsupported": 1, "partly": 2, None: 3, "supported": 4}
    def rank(it):
        v = (it.get("judge") or {}).get("verdict")
        return (order.get(v, 3) if not it["code_issues"] else min(order.get(v, 3), 1), it["scenario"], it["question_id"])
    items.sort(key=rank)
    os.makedirs(a.out, exist_ok=True)
    json.dump(items, open(os.path.join(a.out, "hint_audit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    flagged = [it for it in items if it["code_issues"] or (it.get("judge") or {}).get("verdict") not in ("supported",)
               or (it.get("judge") or {}).get("type_ok") is False]
    md = [f"# Answer hint audit ({a.scenarios})", "",
          f"{len(items)} hints checked; **{len(flagged)} to look at**, worst first. Each is the answer note that every "
          "dialogue for that question and policy is built from; check it against the clause (and the PDF where the "
          "clause text looks garbled), then correct `question_bank/<scenario>.json`.", "",
          "Verdicts come from gpt-oss-120b reading only the clause text. It can be wrong both ways; treat them as a to-do list.", ""]
    for it in flagged:
        j = it.get("judge") or {}
        md += [f"## {it['question_id']} / {it['policy_id']}: {j.get('verdict', 'not judged')}"
               + ("" if j.get("type_ok", True) else " (answer type does not fit)"), "",
               f"- **Question:** {it['question']}", f"- **Policy:** {it['policy']}",
               f"- **Answer type / hint:** `{it['type']}`: {it['hint']}"]
        if it["code_issues"]:
            md.append(f"- **Code checks:** {'; '.join(it['code_issues'])}")
        if j.get("not_in_clause"):
            md.append(f"- **Not in the clause text:** {'; '.join(j['not_in_clause'])}")
        if j.get("evidence"):
            md.append(f"- **Evidence:** \"{j['evidence']}\"")
        if j.get("suggested_note"):
            md.append(f"- **Suggested hint:** {j['suggested_note']}")
        md += ["- **Clause text:**", *[f"  - *{k}:* {t}".replace("\n", " ") for k, t in it["clauses"]], ""]
    ok = [it for it in items if it not in flagged]
    md += [f"## Supported ({len(ok)})", "", "| Question | Policy | Type | Hint |", "|---|---|---|---|"]
    md += [f"| {it['question_id']} | {it['policy_id']} | {it['type']} | {it['hint'].replace('|', '/')} |" for it in ok]
    open(os.path.join(a.out, "hint_audit.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(flagged)} to look at -> {os.path.join(a.out, 'hint_audit.md')}")


if __name__ == "__main__":
    main()
