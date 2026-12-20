"""Estimate utterance timestamps from text (fit on 233 rendered dialogues: dur = 0.5156 + 0.0927 * letters; gaps = planned pause_ms)
and run duplex_metrics.conv_metrics (vansh.pundir/e2e/duplex-investigate) on them."""
import sys, json, re, os, statistics as st
from collections import defaultdict
sys.path.insert(0, "/fsx/speech_data/team_folders/vansh.pundir/e2e/duplex-investigate")
from duplex_metrics import conv_metrics
A, B = 0.5156, 0.0927
def letters(t): return len(re.sub(r"[^a-z]", "", re.sub(r"\[[^\]]*\]", "", t).lower()))
src, out_ts, out_m = sys.argv[1], sys.argv[2], sys.argv[3]
R = [json.loads(l) for l in open(src)]; base = os.path.dirname(os.path.abspath(src)); M = []
with open(out_ts, "w") as f:
    for r in R:
        U = json.load(open(f"{base}/{r['dataset']}/train/{r['id']}/4_final_input.json"))["utterances"]; t = 0.0; ts = []
        for u in U:
            d = A + B * letters(u["text"]); ts.append(dict(speaker=u["speaker"], start=round(t, 3), end=round(t + d, 3), text=re.sub(r"\[[^\]]*\]\s*", "", u["text"]).strip(), text_tagged=u["text"])); t += d + u.get("pause_ms", 0) / 1000
        dur = ts[-1]["end"]; r2 = dict(id=r["id"], dataset=r["dataset"], duration_s_est=round(dur, 3), utterances=ts); f.write(json.dumps(r2, ensure_ascii=False) + "\n")
        m, ftos, pauses, _ = conv_metrics([dict(spk=x["speaker"], s=x["start"], e=x["end"], text=x["text"], label=None) for x in ts], dur)
        m.update(id=r["id"], dataset=r["dataset"], ftos=ftos); M.append(m)
json.dump(M, open(out_m, "w"), indent=1, default=float)
keys = ["duration_s", "n_utts", "talk_share_max", "turn_dur_p50_s", "longest_turn_s", "wpm", "silence_ratio", "median_pause_s", "median_intra_pause_s", "fto_p50", "longest_gap_s", "switches", "overlap_ratio", "n_bc_heur", "n_barge", "sw_fast_frac", "sw_mid_frac", "sw_slow_frac", "sw_dead_frac", "dead_air_per_min"]
by = defaultdict(list)
for m in M: by[m["dataset"]].append(m); by["ALL"].append(m)
names = sorted(k for k in by if k != "ALL") + ["ALL"]
print("metric (median)".ljust(22) + "".join(n[:18].rjust(20) for n in names))
for k in keys:
    row = [st.median([m[k] for m in by[n] if isinstance(m.get(k), (int, float))] or [float("nan")]) for n in names]
    print(k.ljust(22) + "".join(f"{v:20.3f}" for v in row))
