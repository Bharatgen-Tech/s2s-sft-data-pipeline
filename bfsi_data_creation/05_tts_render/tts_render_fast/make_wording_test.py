"""Small test of emotion wording (20 Dec 2026, Priti approved): disappointed, happy, empathetic, reassuring. 12 lines each, 12 callers/agents; every line is
rendered in one voice as calm, as now, and with other wordings, 2 takes each. One input file per line.   python -I make_wording_test.py <out>"""
import collections, glob, json, os, re, sys
B = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../.."); O = os.path.abspath(sys.argv[1]); N, TAKES = 12, 2
WORDS = {   # None = the line exactly as it is now
 "disappointed": {"now": None, "stronger": "disappointed, low flat voice, speaking slowly", "strongest": "deeply disappointed and deflated, very low flat voice, speaking very slowly"},
 "happy": {"now": None, "stronger": "happy, bright high voice, smiling", "strongest": "very happy and excited, high lively voice, smiling, speaking a little faster"},
 "empathetic": {"now": None, "whole line": "empathetic", "stronger": "warm and empathetic, soft low voice, speaking slowly", "strongest": "very gentle and caring, very soft low voice, speaking very slowly"},
 "reassuring": {"now": None, "whole line": "reassuring", "stronger": "warm and reassuring, gentle low voice, speaking slowly", "strongest": "very gentle and reassuring, very soft low voice, speaking very slowly"}}
pers = {}; [pers.update(json.load(open(p))) for p in glob.glob(B + "/results/tts_pitch_speed_2026-12-20/personas*.json") + glob.glob(B + "/results/tts_emotion_check_2026-12-20/personas*.json")]
L, voice = collections.defaultdict(list), {}
for f in sorted(glob.glob(B + "/results/tts_pitch_speed_2026-12-20/calls*/BFSI*/timeline.json") + glob.glob(B + "/results/tts_emotion_check_2026-12-20/calls/BFSI*/timeline.json")):
    n = f.split("/")[-2]; d = json.load(open(f))
    if n not in pers: continue
    for s in ("S1", "S2"): voice[n, s] = d["refs"][s]["ref_id"]
    for e in d["timeline"]:
        w = len(re.sub(r"\[.*?\]", "", e["text"]).split())
        if e["kind"] in ("turn", "continuation") and e["emotion"] in WORDS and 8 <= w <= 30 and (e["speaker"] == "S2") == (e["emotion"] in ("empathetic", "reassuring")) and (e["emotion"] != "empathetic" or "[empathetic]" in e["text"]):
            L[e["emotion"]].append((n, e["text"]))
os.makedirs(O + "/input", exist_ok=True); P, meta = {}, {}
for emo, ws in WORDS.items():
    s = "S2" if emo in ("empathetic", "reassuring") else "S1"; pick, used, seen = [], collections.Counter(), set()
    for n, t in (L[emo] if emo != "happy" else []):                 # one line per call, as many voices as possible
        if n not in seen: seen.add(n); pick.append((used[voice[n, s]], n, t)); used[voice[n, s]] += 1
    pick = [x[1:] for x in sorted(pick, key=lambda x: x[0])][:N]
    if emo == "happy":                                             # only 6 calls have happy lines: the lines are given to 12 different callers' voices
        vs, u = [], set(); [(vs.append(n), u.add(voice[n, "S1"])) for n in sorted(pers) if (n, "S1") in voice and voice[n, "S1"] not in u]
        ts = list(dict.fromkeys(t for _, t in L[emo])); pick = list(zip(vs, ts))[:N]
    for k, (n, t) in enumerate(pick):
        plain = re.sub(r"\s+", " ", re.sub(r"\[.*?\]", "", t)).strip(); us, m = [], []
        for take in range(1, TAKES + 1):
            for c, w in {"calm": "calm", **ws}.items():
                us.append({"speaker": s, "text": t if w is None else f"[{w}] {plain}", "kind": "turn", "emotion": emo if c != "calm" else ("neutral" if s == "S1" else "calm"), "speech_rate": "medium", "pause_ms": 700}); m.append([c, take])
        name = f"{emo}_{k + 1:02d}"; json.dump({"utterances": us}, open(f"{O}/input/{name}.json", "w"), indent=1); P[name] = pers[n]; meta[name] = {"call": n, "voice": voice[n, s], "line": plain, "as_now": t, "clips": m}
    print(emo, len(pick), "lines,", len({voice[n, s] for n, _ in pick}), "voices;", len(L[emo]), "lines available")
json.dump(P, open(O + "/personas.json", "w"), indent=1); json.dump({"wordings": WORDS, "lines": meta}, open(O + "/test.json", "w"), indent=1)
print(sum(len(m["clips"]) for m in meta.values()), "clips")
