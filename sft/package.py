"""Stage 4: package rendered dialogues into training samples, with QC and final checks.

  python3 -m sft.package --run /nvme/dhruv.patil_sft/runs/pilot

Per sample: <run>/final/<track>/<id>/
  dialogue.wav, dialogue_mono.wav   (hard links to the render output)
  timeline.json                     renderer timeline (per utterance: speaker, text, start, end, voice)
  system_prompt.json                {"role_prompt": text, "voice_prompt": "voice_prompt.wav", "agent_voice_id": ...}
  voice_prompt.wav                  reference clip of the agent's voice (a different recording than the dialogue)
  meta.json                         seed, transcript, generator, judge, voices, duration, qc
Report: <run>/final/report.json (counts, hours per track, failures by reason); bad ids in <run>/final/bad.json
"""
import argparse, collections, glob, json, os, re, shutil

INS = "/fsx/speech_data/team_folders/dhruv.patil/insurance_gen"


def link(src, dst):
    if os.path.exists(dst):
        os.remove(dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy(src, dst)


def wps_flags(tl, lo, hi):
    flags = []
    for i, u in enumerate(tl):
        words = len(re.sub(r"\[[^\]]*\]", "", u["text"]).split())
        dur = u["end"] - u["start"]
        if words >= 6 and dur > 0:
            r = words / dur
            if not lo <= r <= hi:
                flags.append({"utt": i, "wps": round(r, 2), "words": words, "dur_s": round(dur, 2)})
    return flags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--registry", default=f"{INS}/voice_registry.jsonl")
    ap.add_argument("--min-wps", type=float, default=1.4)
    ap.add_argument("--max-wps", type=float, default=4.9)
    a = ap.parse_args()
    REG = {x["voice_id"]: x for x in map(json.loads, open(a.registry))}
    rows, bad, reasons = [], [], collections.Counter()
    hours = collections.Counter()
    for d in sorted(glob.glob(f"{a.run}/audio/*/")):
        i = os.path.basename(d.rstrip("/"))
        if i.startswith("_"):
            continue
        mp = f"{a.run}/text/meta/{i}.json"
        if not os.path.exists(mp):
            continue
        m = json.load(open(mp))
        s, problems = m["seed"], []
        for fn in ("dialogue.wav", "dialogue_mono.wav", "timeline.json"):
            if not os.path.exists(f"{d}/{fn}"):
                problems.append(f"missing {fn}")
        if problems:
            bad.append({"id": i, "problems": problems}); reasons.update(problems); continue
        t = json.load(open(f"{d}/timeline.json"))
        tl = t["timeline"]
        voice = {sp: next((u.get("persona_ref") for u in tl if u["speaker"] == sp), None) for sp in ("S1", "S2")}
        if len(tl) != len(m["transcript"]):
            problems.append("utterance count differs from transcript")
        if voice["S1"] == voice["S2"]:
            problems.append("same voice for both speakers")
        for sp, who in (("S2", "agent"), ("S1", "customer")):
            v = REG.get(voice[sp] or "")
            if not v:
                problems.append(f"{who} voice unknown"); continue
            if v["gender"] != s[who]["gender"]:
                problems.append(f"{who} voice gender {v['gender']} != {s[who]['gender']}")
        flags = wps_flags(tl, a.min_wps, a.max_wps)
        if flags:
            problems.append("tts speed glitch")
        out = f"{a.run}/final/{s['track']}/{i}"
        os.makedirs(out, exist_ok=True)
        for fn in ("dialogue.wav", "dialogue_mono.wav", "timeline.json"):
            link(f"{d}/{fn}", f"{out}/{fn}")
        av = REG.get(voice["S2"] or "", {})
        if av.get("audio_path") and os.path.exists(av["audio_path"]):
            shutil.copy(av["audio_path"], f"{out}/voice_prompt.wav")
        else:
            problems.append("no voice prompt clip")
        json.dump({"role_prompt": m["system_prompt"], "voice_prompt": "voice_prompt.wav", "agent_voice_id": voice["S2"]},
                  open(f"{out}/system_prompt.json", "w"), ensure_ascii=False, indent=1)
        judge = next((x.get("judge") for x in reversed(m["attempts"]) if x.get("judge")), None)
        meta = {"id": i, "track": s["track"], "domain": (s.get("domain") or {}).get("name"), "scenario": (s.get("domain") or {}).get("scenario"),
                "arc": s.get("arc"), "robustness": (s.get("robustness") or {}).get("type"), "seed": s, "transcript": m["transcript"],
                "generator": m["generator"], "judge": judge, "attempts": len(m["attempts"]),
                "voices": {"agent": voice["S2"], "customer": voice["S1"]}, "duration_s": t["duration_s"],
                "qc": {"ok": not problems, "problems": problems, "wps_flags": flags},
                "reserved": {"thinking": None, "tool_calls": None}}
        json.dump(meta, open(f"{out}/meta.json", "w"), ensure_ascii=False, indent=1)
        hours[s["track"]] += t["duration_s"] / 3600
        rows.append(i)
        if problems:
            bad.append({"id": i, "track": s["track"], "problems": problems}); reasons.update(problems)
    rep = {"packaged": len(rows), "bad": len(bad), "bad_by_reason": dict(reasons),
           "hours_by_track": {k: round(v, 3) for k, v in sorted(hours.items())}, "hours_total": round(sum(hours.values()), 3)}
    os.makedirs(f"{a.run}/final", exist_ok=True)
    json.dump(rep, open(f"{a.run}/final/report.json", "w"), indent=1)
    json.dump(bad, open(f"{a.run}/final/bad.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
