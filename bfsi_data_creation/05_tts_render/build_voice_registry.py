#!/usr/bin/env python3
"""One registry of every candidate voice (SIES, Svarah, IndicTTS, IndicTIMIT, bgstudio): voice_registry.jsonl + voice_refs/<voice_id>.wav (reference audio copy).
Used by drama3_render.py --agent-voice / --customer-voice and dialogues_to_audio.py --list-voices. Rebuilt from the Voice_Selection_Long folder (reference wavs) + the pools / ref banks (reference text).
python3 build_voice_registry.py <Voice_Selection_Long dir> <more_sies.jsonl> <newrefs/refs.jsonl>"""
import sys, os, json, shutil
H = os.path.dirname(os.path.abspath(__file__)); VS, MORE, NEW = sys.argv[1:4]; rows = []
def add(r, ds, **k):
    src = f"{VS}/original_recordings/{r['ref_id']}.wav"
    if not os.path.exists(src): return
    shutil.copy(src, f"{H}/voice_refs/{r['ref_id']}.wav"); rows.append(dict(voice_id=r["ref_id"], dataset=ds, gender=r["gender"], age_group=k.get("age_group", r.get("age_group", "unknown")), accent=r.get("accent", ""), state=r.get("state", ""), audio_path=f"{H}/voice_refs/{r['ref_id']}.wav", ref_text=k.get("ref_text", r.get("ref_text", ""))))
for l in open(f"{H}/voice_pool_new.jsonl"): r = json.loads(l); add(r, "SIES", age_group="unknown", ref_text=json.load(open(f"{H}/drama3_refs_tight/{r['ref_id']}.json"))["text"])
for l in open(MORE): add(json.loads(l), "SIES", age_group="unknown")
for r in json.load(open(f"{H}/ref_bank_spont.json")): add(r, "Svarah")
for l in open(NEW): r = json.loads(l); add(r, r["dataset"], age_group="unknown")
open(f"{H}/voice_registry.jsonl", "w").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)); print(len(rows), "voices ->", f"{H}/voice_registry.jsonl")
