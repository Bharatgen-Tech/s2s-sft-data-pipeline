#!/usr/bin/env python3
"""Merge the per-row folders of a text-only (--no-audio) sft_qna_pipeline run into one JSONL per dataset/split.

  export_text_jsonl.py <run_out_dir> <export_dir>

Every row read is written, kept or not, with the ORIGINAL text next to the generated spoken text:
  original: messages (raw source messages), system_instruction, question, answer, thinking (as filtered)
  generated: question_spoken / answer_spoken (rewrite), question_final / answer_final (what is spoken, no tags),
             question_tagged / answer_tagged (with Drama-3 tags), utterances (text + pause_ms after each piece),
             fillers_plan, thinking_cue, gap_after_question_ms
  status: ok (text ready) | excluded (+ reason: code, non-English, normalization_failed ...) and the check errors
"""
import glob, json, os, re, sys
src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
def L(p):
    try: return json.load(open(p))
    except Exception: return None
def sp(t): return re.sub(r"\s+", " ", t or "").strip()
def clean(t): return sp(re.sub(r"\[[^\]]*\]", "", t or ""))
def lines(base):   # index.jsonl plus the per-shard index.pKofN.jsonl files; a source row counted once
    seen = set()
    for ix in sorted(glob.glob(f"{base}/index*.jsonl")):
        for line in open(ix):
            r = json.loads(line)
            if r.get("source_ref") in seen: continue
            seen.add(r.get("source_ref")); yield r
for base in sorted({os.path.dirname(p) for p in glob.glob(f"{src}/*/*/index*.jsonl")}):
    ds, split = base.split("/")[-2:]; n = {"ok": 0, "excluded": 0}
    with open(f"{dst}/{ds}__{split}.jsonl", "w") as f:
        for r in lines(base):
            d = f"{base}/{r['id']}"
            f1 = L(f"{d}/1_source.json") or {}; f2 = L(f"{d}/2_filtered.json") or {}; f3 = L(f"{d}/3_normalized.json") or {}; f4 = L(f"{d}/4_final_input.json")
            ok = r["status"] in ("no_audio", "ok") and f4 is not None
            o = dict(id=r["id"], dataset=ds, split=split, source_ref=r.get("source_ref"), source_file=f1.get("source_file"),
                     status="ok" if ok else "excluded", reason="" if ok else (r.get("reason") or r["status"]),
                     original=dict(messages=f1.get("messages"), system_instruction=f2.get("system_instruction"), question=f2.get("question"),
                                   answer=f2.get("answer"), thinking=f2.get("thinking"), thinking_words=f2.get("thinking_words")),
                     question_spoken=f3.get("question_spoken"), answer_spoken=f3.get("answer_spoken"),
                     question_status=f3.get("question_status"), answer_status=f3.get("answer_status"), errors=f3.get("errors"))
            if f4:
                U = f4["utterances"]; q = " ".join(u["text"] for u in U if u["speaker"] == "S1"); a = " ".join(u["text"] for u in U if u["speaker"] == "S2")
                i = next((k for k, u in enumerate(U) if u["speaker"] == "S2"), None)
                o.update(question_final=clean(q), answer_final=clean(a), question_tagged=sp(q), answer_tagged=sp(a),
                         utterances=[dict(speaker=u["speaker"], role=u.get("role"), text=u["text"], pause_ms=u.get("pause_ms")) for u in U],
                         fillers_plan=f4.get("fillers_plan"), thinking_cue=f4.get("thinking_cue"),
                         gap_after_question_ms=U[i - 1].get("pause_ms") if i else None)
            n[o["status"]] += 1; f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(f"{ds}/{split}: ok {n['ok']}, excluded {n['excluded']} -> {dst}/{ds}__{split}.jsonl")
