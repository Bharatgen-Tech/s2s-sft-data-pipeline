"""Real-audio timing metrics: Vansh's energy VAD (vad.py) on each channel of dialogue.wav (stereo, one speaker per channel),
then duplex_metrics.conv_metrics on the VAD segments. Usage: vad_metrics.py <out.json> <dir_with_dialogue_folders> ..."""
import sys, glob, json, os, statistics as st
import numpy as np, soundfile as sf
sys.path.insert(0, "/fsx/speech_data/team_folders/vansh.pundir/e2e/duplex-investigate")
import vad
from duplex_metrics import conv_metrics
def res16(x, sr):
    if sr == 16000: return x
    n = int(len(x) * 16000 / sr); return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
out = []
for root in sys.argv[2:]:
    for w in sorted(glob.glob(root + "/*/*/*/dialogue.wav")):
        x, sr = sf.read(w); tl = json.load(open(os.path.dirname(w) + "/timeline.json"))
        # which channel is which speaker: compare channel energy in the first S1 chunk
        s1 = next(u for u in tl["timeline"] if u["speaker"] == "S1"); a, b = int(s1["start"] * sr), int(s1["end"] * sr)
        ch_s1 = int(np.argmax([np.abs(x[a:b, c]).mean() for c in range(2)]))
        dbs = [vad.frame_db((res16(x[:, c], sr) * 32767).astype(np.int16).astype(np.float32) / 32768) for c in range(2)]
        act = vad.vad_conversation(dbs); U = []
        for c in range(2):
            for s, e in vad.segments(act[c]): U.append(dict(spk="S1" if c == ch_s1 else "S2", s=s, e=e, text="", label=None))
        dur = len(x) / sr; m, ftos, pauses, _ = conv_metrics([dict(u) for u in U], dur)
        ans = sorted((u for u in U if u["spk"] == "S2"), key=lambda u: u["s"]); gaps = [b2["s"] - a2["e"] for a2, b2 in zip(ans, ans[1:])]
        span = (ans[-1]["e"] - ans[0]["s"]) if ans else 0
        m.update(id=os.path.basename(os.path.dirname(w)), set=os.path.basename(root), answer_silence=(sum(gaps) / span if span else None),
                 answer_pauses_per_min=(60 * len(gaps) / span if span else None), answer_pause_p50=(st.median(gaps) if gaps else None), ftos=ftos)
        iv = sorted((u["s"], u["e"]) for u in U); mg = []
        for a3, b3 in iv:
            if mg and a3 <= mg[-1][1]: mg[-1][1] = max(mg[-1][1], b3)
            else: mg.append([a3, b3])
        q_end = max((u["e"] for u in U if u["spk"] == "S1" and (not ans or u["s"] < ans[0]["s"])), default=None)
        m.update(silence_vad=1 - sum(b3 - a3 for a3, b3 in mg) / dur, gap_q_to_a=(ans[0]["s"] - q_end) if (ans and q_end is not None) else None)
        out.append(m)
json.dump(out, open(sys.argv[1], "w"), indent=1, default=float)
for s_ in sorted({m["set"] for m in out}):
    R = [m for m in out if m["set"] == s_]
    def md(k): v = [m[k] for m in R if isinstance(m.get(k), (int, float))]; return f"{st.median(v):.3f}" if v else "-"
    print(f"{s_:8s} n={len(R):2d} silence {md('silence_vad')} gap q->a {md('gap_q_to_a')} | answer: silence {md('answer_silence')} pauses/min {md('answer_pauses_per_min')} pause_p50 {md('answer_pause_p50')} | intra_pause {md('median_intra_pause_s')} fto {md('fto_p50')}")
