"""Score every passing dialogue 1-10 for naturalness and duplex training value (gpt-oss), then pick the best pool.
score: python rank.py score OUT_ROOT --url URL [--workers 200]     -> OUT_ROOT/rank/<id>.json (sidecar; resumable)
pick:  python rank.py pick OUT_ROOT --hours 1000 --dest DIR          -> DIR/telecom_dialogues.jsonl, DIR/selection.json
Selection: best score first, with a per-situation quota so all situations stay balanced."""
import json, glob, os, re, sys, argparse, urllib.request, collections
from concurrent.futures import ThreadPoolExecutor
ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("root"); ap.add_argument("--url"); ap.add_argument("--workers", type=int, default=200)
ap.add_argument("--hours", type=float, default=1000); ap.add_argument("--dest"); a = ap.parse_args()
RD = f"{a.root}/rank"; os.makedirs(RD, exist_ok=True)
P = """You rate one synthetic Indian phone conversation for training a full-duplex speech model. Score each 1-10 (10 = indistinguishable from a real call):
- natural: sounds like real spoken Indian English between these two people (not written, not robotic, not over-polite)
- caller: caller is believable (personality, knowledge, behaviour fits the persona; messy where real people are messy)
- agent: agent is realistic and helpful within limits, not scripted, consistent
- flow: each turn follows from the last; cut-ins react to what was cut; no contradictions or repeats
- value: useful for learning duplex behaviour (interruptions, short reactions, bargaining, emotion change, varied turn lengths)
Return ONLY JSON: {"natural": int, "caller": int, "agent": int, "flow": int, "value": int, "worst": "one short phrase"}"""
def score(f):
    out = f"{RD}/{os.path.basename(f)}"
    if os.path.exists(out): return None
    d = json.load(open(f))
    if d.get("status") != "pass": return None
    c = d["card"]; txt = f"[{c['situation']} | {c['interaction_type']} | caller: {c['caller_behaviour']}, {c['caller']['age']} {c['caller']['gender']}]\n" + "\n".join(
        f"{u['speaker']}{' (cuts in)' if u['interrupts'] else ''}: {u['text']}" for u in d["utterances"])
    body = json.dumps(dict(model="openai/gpt-oss-120b", messages=[{"role": "system", "content": P}, {"role": "user", "content": txt}], reasoning_effort="low", max_tokens=1500, temperature=0.1)).encode()
    for t in range(3):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(a.url, body, {"Content-Type": "application/json"}), timeout=300))["choices"][0]["message"]["content"]
            s = json.loads(re.search(r"\{.*\}", r, re.S).group(0)); k = ["natural", "caller", "agent", "flow", "value"]
            s["score"] = round(sum(float(s[x]) for x in k) / 5, 2); json.dump(s, open(out, "w")); return s["score"]
        except Exception: pass
if a.mode == "score":
    fs = sorted(glob.glob(f"{a.root}/p*/*.json"))
    with ThreadPoolExecutor(a.workers) as ex: r = [x for x in ex.map(score, fs) if x is not None]
    print(f"scored {len(r)} new")
elif a.mode == "pick":
    rows = []
    for f in glob.glob(f"{a.root}/p*/*.json"):
        rf = f"{RD}/{os.path.basename(f)}"
        if not os.path.exists(rf): continue
        d = json.load(open(f))
        if d.get("status") == "pass": rows.append((json.load(open(rf))["score"], d))
    rows.sort(key=lambda x: -x[0]); sits = collections.Counter(d["card"]["situation"] for _, d in rows)
    quota = {s: a.hours * 3600 / len(sits) for s in sits}; used = collections.Counter(); pick = []
    for sc, d in rows:                                  # pass 1: best first within each situation's equal share
        s = d["card"]["situation"]
        if used[s] < quota[s]: pick.append((sc, d)); used[s] += d["est_seconds"]
    tot = sum(used.values()); chosen = {d["id"] for _, d in pick}
    for sc, d in rows:                                  # pass 2: fill the rest by score if a situation ran short
        if tot >= a.hours * 3600: break
        if d["id"] not in chosen: pick.append((sc, d)); tot += d["est_seconds"]; chosen.add(d["id"])
    os.makedirs(a.dest, exist_ok=True)
    with open(f"{a.dest}/telecom_dialogues.jsonl", "w") as w:
        for sc, d in pick: d["quality_score"] = sc; w.write(json.dumps(d, ensure_ascii=False) + "\n")
    cut = min(sc for sc, _ in pick) if pick else 0
    sel = dict(dialogues=len(pick), hours=round(tot / 3600, 1), score_cutoff=cut, mean_score=round(sum(s for s, _ in pick) / max(1, len(pick)), 2),
               candidates=len(rows), per_situation_hours={s: round(v / 3600, 1) for s, v in used.items()})
    json.dump(sel, open(f"{a.dest}/selection.json", "w"), indent=1); print(json.dumps(sel))
