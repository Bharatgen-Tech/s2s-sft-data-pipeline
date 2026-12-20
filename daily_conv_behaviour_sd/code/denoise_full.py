"""Denoise a finished two-channel dialogue end to end (each channel separately, stationary noise profile), keep it in step across channels.
Usage: python denoise_full.py <in_dir> <out_dir> [prop]"""
import sys, os, shutil, numpy as np, soundfile as sf, noisereduce as nr
i, o = sys.argv[1], sys.argv[2]; prop = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
w, sr = sf.read(f"{i}/dialogue_stereo.wav"); os.makedirs(o, exist_ok=True)
y = np.stack([nr.reduce_noise(y=w[:, c], sr=sr, stationary=True, prop_decrease=prop, n_std_thresh_stationary=1.5) for c in range(2)], 1)
y *= 0.9 / max(np.abs(y).max(), 1e-6)
sf.write(f"{o}/dialogue_stereo.wav", y.astype(np.float32), sr); sf.write(f"{o}/dialogue_mono.wav", y.mean(1).astype(np.float32), sr); shutil.copy(f"{i}/timeline.json", o)
print("done", o)
