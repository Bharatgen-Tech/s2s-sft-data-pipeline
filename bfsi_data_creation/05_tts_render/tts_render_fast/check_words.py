"""Transcribes every test clip (Whisper small.en, CPU) and flags clips where the words said differ a lot from the line, or tag words are read aloud."""
import json, os, re, sys, difflib, numpy as np, soundfile as sf
from scipy.signal import resample_poly
from multiprocessing import Pool
O = sys.argv[1]; M = json.load(open(O + "/test.json"))["lines"]; TAG = set("disappointed deflated flat happy excited bright lively smiling empathetic warm caring gentle reassuring soft voice slowly speaking accent deeply".split()); m = None
W = lambda t: re.findall(r"[a-z']+", re.sub(r"\[.*?\]", "", t).lower())
def init():
    global m
    import torch, whisper; torch.set_num_threads(4); m = whisper.load_model("small.en", device="cpu", download_root=O + "/_whisper")
def one(n):
    x, sr = sf.read(f"{O}/lines/{n}/dialogue.wav", dtype="float32"); T = json.load(open(f"{O}/lines/{n}/timeline.json"))["timeline"]; r = []
    for i, ((c, k), e) in enumerate(zip(M[n]["clips"], T)):
        y = resample_poly(x[int(e["start"] * sr):int(e["end"] * sr), 0 if e["speaker"] == "S1" else 1], 2, 3 * sr // 24000).astype(np.float32)
        t = m.transcribe(y, language="en", temperature=0.0, fp16=False)["text"]; a, b = W(M[n]["line"]), W(t)
        r.append(dict(file=n, clip=i, wording=c, take=k, heard=t.strip(), extra_tag_words=sorted((set(b) & TAG) - set(a)), match=round(difflib.SequenceMatcher(None, a, b).ratio(), 2), words=[len(a), len(b)]))
    return r
if __name__ == "__main__":
    import whisper; whisper._download(whisper._MODELS["small.en"], O + "/_whisper", False) if not os.path.exists(O + "/_whisper/small.en.pt") else None
    with Pool(12, init) as p: R = [x for y in p.imap_unordered(one, sorted(M), chunksize=1) for x in y]
    json.dump(R, open(O + "/heard.json", "w"), indent=1); B = [x for x in R if x["extra_tag_words"] or x["match"] < .75]
    json.dump([[x["file"], x["clip"]] for x in B], open(O + "/wrong_words.json", "w")); print(len(R), "clips,", len(B), "flagged; median match", np.median([x["match"] for x in R]))
    for x in sorted(B, key=lambda x: (x["file"], x["clip"])): print(x["file"], x["wording"], x["take"], x["match"], x["extra_tag_words"], "|", M[x["file"]]["line"][:110], "=>", x["heard"][:140])
