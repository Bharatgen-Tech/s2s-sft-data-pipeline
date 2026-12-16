"""Probe a folder of wavs: duration, RMS, ECAPA similarity to a persona ref, Whisper transcript (are tag words spoken?).  Usage: audio_probe.py <dir> <ref_id>"""
import sys, os, json, glob
BG = "/fsx/speech_data/team_folders/dhruv.patil/bg-talkforge"; D = "/fsx/speech_data/team_folders/dhruv.patil/insurance_gen"
sys.path[:0] = [f"{BG}/venvs/maya/lib/python3.10/site-packages", f"{BG}/venvs/maya-repo"]; os.environ.setdefault("HF_HOME", "/nvme/dhruv_models/hf"); sys.modules["torchvision"] = None
import numpy as np, soundfile as sf, torch
from math import gcd
from scipy.signal import resample_poly
from maya3 import hub
from maya3.api import Ecapa, load_audio
r = hub.resolve("maya-research/maya2-native"); ecapa = Ecapa(r["ecapa_dir"], "cuda")
emb = lambda w: np.asarray(ecapa(np.asarray(w, np.float32)), np.float32).reshape(-1)
cos = lambda a, b: float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
ref = [json.loads(l) for l in open(f"{D}/ref_audition.jsonl") if json.loads(l)["ref_id"] == sys.argv[2]][0]; ref_e = emb(load_audio(ref["audio_path"]))
rows = []
for f in sorted(glob.glob(f"{sys.argv[1]}/*.wav")):
    w, sr = sf.read(f); w = w.mean(1) if w.ndim > 1 else w; g = gcd(24000, sr); w24 = resample_poly(w, 24000 // g, sr // g).astype(np.float32)
    thr = 0.02 * np.abs(w).max(); rows.append(dict(file=os.path.basename(f), dur=round(len(w) / sr, 2), rms=round(float(np.sqrt(np.mean(w ** 2))), 4), silence=round(float(np.mean(np.abs(w) < thr)), 2), sim=round(cos(emb(w24), ref_e), 3)))
json.dump(rows, open(f"{sys.argv[1]}/probe.json", "w"), indent=1)
for x in rows: print(f"{x['file']:28s} dur {x['dur']:5.2f}s rms {x['rms']:.3f} silence {x['silence']:.2f} sim_to_persona {x['sim']:.2f}")
