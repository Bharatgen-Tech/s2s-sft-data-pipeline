"""dialogue.json for one rendered Q&A conversation (shared by render_full.py and remote_chunk.py)."""
import re, time
FIXES = ["vary_hold", "merge_stub_pieces", "fix_mid_checkins", "vary_checkin", "vary_opener", "dedupe_cue", "to_rupees"]
def B(t): return re.sub(r"\[[^\]]*\]\s*", "", t).strip()
def record(meta, mix, tts_tl):
    """meta: id, dataset, split, src (1_source.json), filt (2_filtered.json), norm (3_normalized.json), utts (TTS input after fixes), tw"""
    src_, f2, f3 = meta["src"], meta["filt"], meta.get("norm") or {}; refs = tts_tl.get("refs", {})
    turns = [dict(speaker=u["speaker"], role="student" if u["speaker"] == "S1" else "teacher", channel="left" if u["speaker"] == "S1" else "right",
                  start=u["start"], end=u["end"], text=B(u["text"]), text_tagged=u["text"], tts_input=u.get("text_sent"), voice=u.get("persona_ref"),
                  pause_after_ms=u.get("pause_ms")) for u in mix["timeline"]]
    bcs = [dict(b, voice=refs.get("S1", {}).get("ref_id"), channel="left", role="student") for b in mix["backchannels"]]
    ev = [dict(kind="turn", speaker=t["speaker"], start=t["start"], end=t["end"], text=t["text"]) for t in turns] + \
         [dict(kind="backchannel", speaker="S1", start=b["start"], end=b["end"], text=b["text"]) for b in bcs]
    return dict(id=meta["id"], dataset=meta["dataset"], split=meta["split"], source_ref=src_.get("source_ref"), source_file=src_.get("source_file"),
                original=dict(messages=src_.get("messages"), system_instruction=f2.get("system_instruction"), question=f2.get("question"), thinking=f2.get("thinking"),
                              answer=f2.get("answer"), thinking_words=meta["tw"]),
                spoken=dict(question=f3.get("question_spoken"), answer=f3.get("answer_spoken"), question_status=f3.get("question_status"), answer_status=f3.get("answer_status")),
                voices=dict(S1=dict(refs.get("S1", {}), role="student", channel="left"), S2=dict(refs.get("S2", {}), role="teacher", channel="right")),
                audio=dict(sample_rate=24000, duration_s=mix["duration_s"], stereo="dialogue.wav (left = student S1, right = teacher S2)", mono="dialogue_mono.wav", tts="fishaudio/drama-3"),
                turns=turns, backchannels=bcs, events=sorted(ev, key=lambda e: e["start"]),
                backchannel_settings=mix["backchannel_settings"], render_input=meta["utts"], render_fixes=FIXES, created=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
