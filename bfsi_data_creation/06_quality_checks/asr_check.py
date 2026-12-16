"""ASR round-trip check for rendered dialogues: transcribe each turn wav with faster-whisper (large-v3, CPU int8) and compute WER vs the script text.

Usage: python asr_check.py <audio_dir> [--threads 48]
Writes <audio_dir>/asr_report.json. Text is normalised (lowercase, no punctuation, currency/digits left as-is, so lines with numbers score worse than they should).
"""
import sys, os, re, json, glob, argparse, glob as g
import soundfile as sf
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser(); ap.add_argument("audio"); ap.add_argument("--threads", type=int, default=48); ap.add_argument("--device", default="cuda"); a = ap.parse_args()
snap = sorted(g.glob("/fsx/speech_data/team_folders/dhruv.patil/hf_cache/hub/models--Systran--faster-whisper-large-v3/snapshots/*"))[-1]
model = WhisperModel(snap, device=a.device, compute_type="float16" if a.device == "cuda" else "int8", **({} if a.device == "cuda" else {"cpu_threads": a.threads}))


def norm(t):
    t = t.lower().replace("₹", " rupees ").replace("—", " ").replace("-", " ")
    return re.sub(r"[^a-z0-9\s]", "", t).split()


def wer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    if not r: return 0.0
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        p, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (r[i - 1] != h[j - 1]))
    return d[len(h)] / len(r)


report = []
for d in sorted(g.glob(f"{a.audio}/s*")):
    tl = json.load(open(f"{d}/timeline.json"))["timeline"]; rows = []
    for i, u in enumerate(tl):
        segs, _ = model.transcribe(f"{d}/turns/turn{i:02d}.wav", language="en", beam_size=1, vad_filter=False)
        hyp = " ".join(s.text.strip() for s in segs); w = wer(u["text"], hyp)
        rows.append(dict(turn=i, speaker=u["speaker"], kind=u["kind"], wer=round(w, 3), ref=u["text"], hyp=hyp, has_digits=bool(re.search(r"\d", u["text"]))))
    m = sum(r["wer"] for r in rows) / len(rows)
    print(f"{os.path.basename(d)}: mean WER {m:.3f} | worst {max(r['wer'] for r in rows):.2f} | turns>0.3: {sum(r['wer'] > .3 for r in rows)}/{len(rows)}", flush=True)
    report.append(dict(sample=os.path.basename(d), mean_wer=round(m, 4), turns=rows))
json.dump(report, open(f"{a.audio}/asr_report.json", "w"), ensure_ascii=False, indent=1)
allw = [r["wer"] for s in report for r in s["turns"]]
print(f"ALL: mean WER {sum(allw) / len(allw):.3f} over {len(allw)} turns; >0.3: {sum(w > .3 for w in allw)}")
