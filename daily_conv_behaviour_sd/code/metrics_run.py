"""Team metrics on a sample of rendered dialogues.
 - Vansh's conversation dynamics (duplex-investigate/duplex_metrics.conv_metrics) on our rendered timeline AND on the original Behavior-SD timing
 - Vedant's data quality gates (curriculum_v2/finetune/data/v2/quality_filter.check_quality) on each channel at 16 kHz
Usage: python metrics_run.py <audio_root> <out_dir> [--n 300] [--seed 0]"""
import sys, os, glob, json, random, csv, numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, "/fsx/speech_data/team_folders/vansh.pundir/e2e/duplex-investigate"); import duplex_metrics as dm
sys.path.insert(0, "/fsx/speech_data/team_folders/vedant/worktrees-vb/curriculum_v2/finetune/data/v2"); import quality_filter as qf
root, out = sys.argv[1:3]; n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 300; seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 0
D = sorted(os.path.dirname(p) for p in glob.glob(f"{root}/*/*/timeline.json")); random.Random(seed).shuffle(D); D = D[:n]; os.makedirs(out, exist_ok=True)
KEYS = ["duration_s", "n_turns", "turns_per_min", "switches_per_min", "bc_per_min", "bc_per_turn", "wpm", "silence_ratio", "overlap_ratio", "overlap_events_per_min",
        "median_pause_s", "fto_p50", "fto_p90", "n_barge", "barge_per_min", "stop_lat_p50", "early_onset_rate", "sw_overlap_frac", "sw_fast_frac", "sw_mid_frac",
        "sw_slow_frac", "sw_dead_frac", "dead_air_per_min", "longest_gap_s", "talk_share_min"]
rows = []
for d in D:
    t = json.load(open(f"{d}/timeline.json")); S = json.load(open(f"{d}/script.json")); k = os.path.basename(d)
    ours = [dict(spk=x["speaker"], s=x["start"], e=x["end"], text=x["text"].split("]")[-1], label="backchannel" if x["kind"] == "backchannel" else None) for x in t["timeline"]]
    m, *_ = dm.conv_metrics(ours, t["duration_s"])
    src = json.load(open(S["source"])); su = []
    for u in src["utterances"]:
        su.append(dict(spk=u["speaker"], s=u["start_time"], e=u["end_time"], text=u["tts_text"], label=None))
        other = [s for s in src["speakers"] if s != u["speaker"]] if isinstance(src["speakers"], list) else []
        for b in u["backchannels"]:
            su.append(dict(spk=other[0] if other else "bc", s=b["start_time"], e=b["start_time"] + 0.5, text=b["tts_text"], label="backchannel"))
    ms, *_ = dm.conv_metrics(su, max(x["e"] for x in su))
    w, sr = sf.read(f"{d}/dialogue_stereo.flac"); q = {}
    for c, x in (("ch0", w[:, 0]), ("ch1", w[:, 1]), ("mono", w.mean(1))):   # Vedant's three measures, each on its own (his pass gate needs speech > 50% of frames, made for monologues)
        x = resample_poly(x, 2, 3).astype(np.float32)
        q.update({f"{c}_vad_ratio": qf.vad_speech_ratio(x, 16000), f"{c}_snr": qf.estimate_snr(x, 16000), f"{c}_single_speaker": float(qf._single_speaker_check(x, 16000))})
    r = dict(id=k, code_switch=S["code_switch"], **{f"ours_{x}": m.get(x) for x in KEYS}, **{f"src_{x}": ms.get(x) for x in KEYS}, **q); rows.append(r)
with open(f"{out}/per_dialogue.csv", "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
def stat(c, f):
    v = [r[c] for r in rows if isinstance(r[c], (int, float))]; return round(float(f(v)), 3) if v else None
summ = dict(n=len(rows), vansh={x: dict(ours_median=stat(f"ours_{x}", np.median), ours_mean=stat(f"ours_{x}", np.mean), behavior_sd_median=stat(f"src_{x}", np.median), behavior_sd_mean=stat(f"src_{x}", np.mean)) for x in KEYS},
            vedant={f"{c}_{m}": dict(median=stat(f"{c}_{m}", np.median), mean=stat(f"{c}_{m}", np.mean)) for c in ("ch0", "ch1", "mono") for m in ("vad_ratio", "snr", "single_speaker")})
json.dump(summ, open(f"{out}/summary.json", "w"), indent=1); print(json.dumps(summ))
