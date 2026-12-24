"""Re-assemble rendered turns (no TTS) with realistic overlaps.
- interruption: the interrupted speaker's audio is cut at a quiet point (70-92% through the line), faded out (60 ms); the interrupter starts 0.1 s before the cut.
- backchannel: only <=3 words and <=1.6 s overlap the other speaker (<=0.9 s, near its end); longer 'backchannels' are treated as ordinary turns.
Usage: python reassemble.py <audio_dir_in> <audio_dir_out> [--ids 2]"""
import sys, os, json, glob, argparse, numpy as np, soundfile as sf
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--ids", default=""); ap.add_argument("--pause-scale", type=float, default=1.0, help="multiply every pause_ms (e.g. 0.6 for shorter turn gaps)"); a = ap.parse_args()
SR = 24000


def quiet_cut(w, lo=.70, hi=.92, fr=480):
    n = len(w); best = None
    for i in range(int(n * lo), int(n * hi) - fr, fr // 2):
        e = float(np.sqrt(np.mean(w[i:i + fr] ** 2)))
        if best is None or e < best[0]: best = (e, i + fr // 2)
    return best[1] if best else int(n * .85)


for d in sorted(glob.glob(f"{a.src}/s*")):
    sid = os.path.basename(d)
    if a.ids and str(int(sid[1:])) not in a.ids.split(","): continue
    t = json.load(open(f"{d}/timeline.json")); tl = t["timeline"]; os.makedirs(f"{a.out}/{sid}", exist_ok=True)
    placed, active, prev, notes = [], {}, None, []
    for i, u in enumerate(tl):
        w = sf.read(f"{d}/turns/turn{i:02d}.wav")[0].astype(np.float32); sp = u["speaker"]; kind = u["kind"]; words = len(u["text"].split())
        if kind == "backchannel" and (words > 3 or len(w) / SR > 1.6): notes.append(f"turn {i}: long backchannel ({words} words) -> ordinary turn"); kind = "turn"
        start = max(active.values(), default=0)
        if kind == "interruption" and prev and prev["sp"] != sp:
            pre_cut = prev["text"].rstrip().endswith(("—", "-", "..."))   # text was already truncated upstream: keep the whole audio, just overlap its tail
            c = len(prev["w"]) if pre_cut else quiet_cut(prev["w"]); fade = int(.06 * SR); pw = prev["w"][:c].copy(); pw[-fade:] *= np.linspace(1, 0, fade)
            notes.append(f"turn {i}: interrupts turn {prev['i']} " + ("(line already cut in text; audio kept whole)" if pre_cut else f"at {c / SR:.1f}s of its {len(prev['w']) / SR:.1f}s")); prev["w"] = pw; prev["end"] = prev["start"] + len(pw); active[prev["sp"]] = prev["end"]
            start = prev["end"] - int(.10 * SR)
        elif kind == "backchannel" and prev and prev["sp"] != sp:
            start = max(prev["start"], prev["end"] - int(min(len(w) / SR * .7, .9) * SR))
        start = max(start, active.get(sp, 0)); end = start + len(w); active[sp] = end + int((float(os.environ.get("NULL_PAUSE_MS", "0")) if u.get("pause_ms") is None else u.get("pause_ms")) * a.pause_scale * SR / 1000)
        prev = dict(w=w, sp=sp, start=start, end=end, i=i, text=u["text"]); placed.append(prev)
    n = max(p["end"] for p in placed); st = np.zeros((n, 2), np.float32)
    for p in placed: st[p["start"]:p["start"] + len(p["w"]), 0 if p["sp"] == "S1" else 1] += p["w"]
    st /= max(float(np.abs(st).max()), 1.0); sf.write(f"{a.out}/{sid}/dialogue.wav", st, SR); sf.write(f"{a.out}/{sid}/dialogue_mono.wav", st.mean(1), SR)
    tl2 = [{**u, "start": round(p["start"] / SR, 3), "end": round(p["end"] / SR, 3)} for u, p in zip(tl, placed)]
    json.dump(dict(**{k: v for k, v in t.items() if k not in ("timeline", "duration_s")}, duration_s=round(n / SR, 1), assembly_notes=notes, timeline=tl2), open(f"{a.out}/{sid}/timeline.json", "w"), ensure_ascii=False, indent=1)
    print(sid, f"{n / SR:.0f}s |", "; ".join(notes) if notes else "no interruptions/backchannel changes")
