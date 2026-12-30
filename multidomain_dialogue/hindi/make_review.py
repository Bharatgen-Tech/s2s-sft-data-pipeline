"""Readable review pack from the selected pool: metrics on top, then 2 dialogues per situation (varied labels), with backchannels and cut-ins inline.
Usage: python make_review.py POOL_DIR METRICS_TXT OUT_MD"""
import json, sys, random, collections
pool, metrics, out = sys.argv[1:4]; R = random.Random(7)
D = [json.loads(l) for l in open(f"{pool}/telecom_dialogues.jsonl")]; sel = json.load(open(f"{pool}/selection.json"))
by = collections.defaultdict(list)
for d in D: by[d["card"]["situation"]].append(d)
L = ["# Telecom duplex dialogue pool: review pack", "", f"{sel['dialogues']:,} dialogues, {sel['hours']} audio-equivalent hours, mean quality score {sel['mean_score']} (cut-off {sel['score_cutoff']}), chosen from {sel['candidates']:,} passing dialogues.",
     "Written by gpt-oss-120b (director + turn-by-turn writer + reviewers), Indian English, situations from the duplex rubric page. Timing is planned; audio is not rendered yet.", "",
     "## Metrics of the selected pool", "```", open(metrics).read().strip(), "```", "", "How to read the dialogues: `[bc: Mm.]` is a listener backchannel at that point; `(cuts in)` marks a barge-in over the line before, which ends with —.", ""]
for s in sorted(by):
    pick = R.sample(by[s], min(2, len(by[s])))
    for d in pick:
        c = d["card"]
        L += [f"## {s}: {d['id']}", f"*{c['interaction_type']} | {c['length_band']} | caller {c['caller']['name']} ({c['caller']['gender']}, {c['caller']['age']}, {c['caller']['region']}): {c['caller_behaviour']} | agent {c['agent']['name']} ({c['agent']['gender']}): {c['agent_style']} | "
              f"emotion {c['emotion_arc']} ({c['intensity']}) | outcome: {c['outcome']} | {c['code_switch']} | abstention: {c['abstention']} | context switch: {c['context_switch']} | score {d['quality_score']} | {d['est_seconds'] / 60:.1f} min*",
              f"Cause: {c['cause']}", ""]
        for u in d["utterances"]:
            t = u["text"]; words = t.split()
            for b in sorted(u.get("backchannels", []), key=lambda b: -b["word_index"]): words.insert(b["word_index"], f"[bc: {b['text']}]")
            L.append(f"- **{u['speaker']}**{' (cuts in)' if u['interrupts'] else ''} [{u['emotion']}]: {' '.join(words)}")
        L.append("")
open(out, "w").write("\n".join(L)); print(out, len(L), "lines")
