"""Word before each comma/full stop: how long it is held, how pitch moves into the pause, how long the pause is. CPU only (Whisper small.en word times).
python3 measure_pauses.py <out folder with list.json: [{"id","wav","start","end","channel","text","note"}]>  -> words.json"""
import json, os, re, sys
for v in ("OMP", "OPENBLAS", "MKL", "NUMBA"): os.environ[v + "_NUM_THREADS"] = "2"     # without this the 12 workers start thousands of threads and overload node 9
import numpy as np, soundfile as sf
from multiprocessing import Pool
from scipy.signal import resample_poly
O = sys.argv[1]; m = None
def init():
    global m
    import torch, whisper; torch.set_num_threads(2); m = whisper.load_model("small.en", device="cpu", download_root=O + "/_whisper")
def f0(x, sr):
    n, h = int(.04 * sr), int(.01 * sr); k = np.arange(0, len(x) - n, h); Y = x[k[:, None] + np.arange(n)]; Y = Y - Y.mean(1, keepdims=True); e = np.sqrt((Y ** 2).mean(1))
    ac = np.fft.irfft(np.abs(np.fft.rfft(Y, 2 * n)) ** 2)[:, :n]; a, b = int(sr / 400), int(sr / 70); j = a + ac[:, a:b].argmax(1); ok = (e > .06 * e.max()) & (ac[np.arange(len(k)), j] > .5 * ac[:, 0])
    f = np.where(ok, sr / j, np.nan); md = np.nanmedian(f); f[(f > 1.8 * md) | (f < md / 1.8)] = np.nan; return k / sr + .02, 12 * np.log2(f / md), 20 * np.log10(e / e.max() + 1e-6), md
def one(c):
    x, sr = sf.read(c["wav"], dtype="float32", start=0); x = x[int(c["start"] * sr):int(c["end"] * sr), c["channel"]]
    y = resample_poly(x, 2, 3 * sr // 24000).astype(np.float32); s = m.transcribe(y, language="en", temperature=0.0, fp16=False, word_timestamps=True, initial_prompt=re.sub(r"\[.*?\]\s*", "", c["text"]))["segments"]
    t, p, e, md = f0(x, sr); W = [w for g in s for w in g["words"]]
    return {**c, "median_hz": round(float(md), 1), "words": [[w["word"].strip(), round(float(w["start"]), 2), round(float(w["end"]), 2)] for w in W], "t": np.round(t, 3).tolist(), "st": [None if np.isnan(v) else round(float(v), 2) for v in p], "db": np.round(e, 1).tolist()}
if __name__ == "__main__":
    L = json.load(open(O + "/list.json")); import whisper; whisper._download(whisper._MODELS["small.en"], O + "/_whisper", False)
    with Pool(12, init) as p: R = p.map(one, L, chunksize=1)
    json.dump(R, open(O + "/words.json", "w")); print(len(R), "lines")
