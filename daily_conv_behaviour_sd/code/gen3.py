"""Indianise Behavior-SD with gpt-oss FOLLOWING a per-dialogue plan made by plan.py (names, city, place/item swaps, backchannels, code-switch).
Usage: python3 gen3.py plans.jsonl <out_dir> --workers 16 [--tries 3] [--url URL]"""
import random, sys, json, re, argparse, urllib.request, os, time, collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pools import HINDI_SENTENCE_WORDS, DISCOURSE, LIMITS, MAX_SOURCE_OVERLAP
ap = argparse.ArgumentParser(); ap.add_argument("plans"); ap.add_argument("out"); ap.add_argument("--workers", type=int, default=16); ap.add_argument("--tries", type=int, default=3)
ap.add_argument("--url", default="http://localhost:8000/v1/chat/completions"); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
EMO = ["neutral", "happy", "excited", "amused", "proud", "curious", "calm", "warm", "surprised", "confused", "worried", "anxious", "sad", "frustrated", "annoyed", "angry", "relieved", "grateful", "embarrassed"]
SYSTEM = f"""You adapt English spoken dialogues between two people to an Indian setting, for Indian-English speech synthesis. You get the ORIGINAL and a PLAN. Follow the plan exactly.
1. Names. Each original speaker has two planned names: use "if_female" if that speaker is a woman in the story (pronouns she/her in the narrative or dialogue), "if_male" if a man. Other people in the plan: if the word is a person's name in the text, use its planned name the same way; if it is not a person (a brand, a word), ignore it. Never invent other Indian names; any extra person without a planned name is referred to by role (my cousin, her boss).
2. Setting. The story happens in the planned setting city: mention it, a neighbourhood in it, or something local in the dialogue itself, not only in the narrative. Work in the planned local_details where they fit the story. Use the planned replacements for places and Western items (swaps). Do not add other stock Indian props (chai, Bollywood, Diwali, cricket, biryani, weddings) unless the plan or the original calls for them.
   Rewrite, do not just rename: say each line the way an urban Indian would say it in English, with Indian-English phrasing and everyday Indian situations. Most utterances should be reworded, while keeping their meaning, length and role in the conversation. Money is in rupees at Indian prices (a $5 coffee is about Rs 150, not Rs 400 at the exchange rate).
3. Language. Code-switch for this dialogue is given in the plan.
   - "Pure English": Indian English, no Hindi or other Indian-language words at all.
   - "English with Indian terms": English sentences with at most a few single Indian words where a real speaker would use them (achha, arre, haan, na?, matlab, ji, yaar; "bas" only as its own exclamation meaning that's it / enough / decided, e.g. "Bas! Decided.", "Bas, bas, I'm full!", never tacked onto the end of a sentence or used as a filler). At most one turn in three has one; "yaar" at most {LIMITS['yaar_max']} times in the whole dialogue and only between friends. NEVER a Hindi phrase or sentence: no hai, hoon, kya, mujhe, tum, nahi, bahut, kar, raha, chahiye, etc.
   Indian English phrasing is welcome in both (too good, what to do, two-three days, only for emphasis).
4. Keep the structure EXACTLY: same number of utterances in the same order, same speakers, same interrupts flags, same number of backchannels per utterance, each utterance within 20% of its original word count. Keep fillers (um, uh, you know, I mean), restarts and laughter ([laughing] at the start where the original has laughter). An utterance cut off in the original stays cut off.
5. Backchannels: use exactly the planned backchannel texts, in order. They are fixed; do not change them.
6. Give every utterance one emotion from: {", ".join(EMO)}.
Return ONLY JSON: {{"narrative": str, "speakers": [{{"name": str, "gender": "male"|"female", "was": original name}}, ...in the original order], "utterances": [{{"speaker": new name, "emotion": str, "interrupts": bool, "text": str, "backchannels": [{{"text": str, "emotion": str}}]}}]}}"""
SKIP_IN_BC = re.compile(r"theek hai|sach mein", re.I)

def chat(msgs, temp, mx=8000):
    body = json.dumps(dict(model="openai/gpt-oss-120b", messages=msgs, reasoning_effort="medium", max_tokens=mx, temperature=temp)).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(random.choice(a.url.split(",")), body, {"Content-Type": "application/json"}), timeout=900))["choices"][0]["message"]["content"]

def check(o, j, plan):
    U = j["utterances"]; errs = []; names = {s["was"]: s["name"] for s in o["speakers"]}
    if set(names) != set(j["speakers"]): return ["speakers must map the original names " + str(j["speakers"])]
    for was, nm in names.items():
        p = plan["speakers"][was]
        if nm not in (p["if_female"], p["if_male"]): errs.append(f"speaker {was} must be named {p['if_female']} (female) or {p['if_male']} (male), not {nm}")
    if len(o["utterances"]) != len(U): errs.append(f"need exactly {len(U)} utterances, got {len(o['utterances'])}")
    pure = plan["code_switch"] == "Pure English"; turns_with = 0; yaar = 0
    for k, (x, u) in enumerate(zip(o["utterances"], U)):
        if x["speaker"] != names.get(u["speaker"]): errs.append(f"utterance {k}: speaker must be {names.get(u['speaker'])}")
        if bool(x.get("interrupts")) != (u["uttr_type"] == "interrupt"): errs.append(f"utterance {k}: interrupts must be {u['uttr_type'] == 'interrupt'}")
        if len(x.get("backchannels", [])) != len(u["backchannels"]): errs.append(f"utterance {k}: need {len(u['backchannels'])} backchannels")
        n0, n1 = len(u["tts_text"].split()), len(x["text"].split())
        if n0 >= 8 and not (0.7 * n0 <= n1 <= 1.35 * n0): errs.append(f"utterance {k}: {n1} words, keep near {n0}")
        w = re.findall(r"[a-z]+", x["text"].lower()); hs = sorted(set(w) & HINDI_SENTENCE_WORDS)
        if hs: errs.append(f"utterance {k}: Hindi sentence words {hs} not allowed, keep the sentence in English")
        dw = set(w) & DISCOURSE; yaar += w.count("yaar")
        if dw and pure: errs.append(f"utterance {k}: 'Pure English' dialogue, remove {sorted(dw)}")
        turns_with += bool(dw)
    if not pure and turns_with > max(1, LIMITS["discourse_turn_share"] * len(U)): errs.append(f"{turns_with} turns have Indian words; at most one turn in three")
    sh = lambda s: (lambda t: set(zip(t, t[1:], t[2:])))(re.findall(r"[a-z']+", s.lower()))
    A = sh(" ".join(u["tts_text"] for u in U)); B = sh(" ".join(x["text"] for x in o["utterances"])); ov = len(A & B) / max(1, len(A | B))
    if ov > MAX_SOURCE_OVERLAP: errs.append(f"too close to the English original ({ov:.2f} 3-gram overlap, need under {MAX_SOURCE_OVERLAP}): reword most utterances the way an Indian speaker would say them and bring in the setting")
    bad_bas = [x["text"] for x in o["utterances"] if re.search(r"\bbas\b", x["text"], re.I) and not re.search(r"(^|[.!?…]\s+)((but|arre|okay|so|chalo),?\s+)?bas[!,]", x["text"].strip(), re.I)]
    if bad_bas: errs.append(f"'bas' used as a filler in {len(bad_bas)} turn(s); use it only as its own exclamation at the start of a sentence ('Bas! Decided.')")
    if yaar > LIMITS["yaar_max"]: errs.append(f"'yaar' used {yaar} times, at most {LIMITS['yaar_max']}")
    return errs

def one(line):
    rec = json.loads(line); f, plan = rec["file"], rec["plan"]; outp = f"{a.out}/{os.path.basename(f)}"
    if os.path.exists(outp): return dict(file=f, skipped=True)
    j = json.load(open(f)); U = j["utterances"]
    src = dict(narrative=j["narrative"], speakers=j["speakers"], utterances=[dict(i=k, speaker=u["speaker"], interrupts=u["uttr_type"] == "interrupt", text=u["tts_text"],
               planned_backchannels=[b["text"] for b in plan["backchannels"][k]]) for k, u in enumerate(U)])
    pl = {k: v for k, v in plan.items() if k != "backchannels"}; pl["money"] = sorted(set(pl["money"]))
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": json.dumps(dict(PLAN=pl, ORIGINAL=src), ensure_ascii=False)}]
    best = None; t0 = time.time(); tries = 0; errs = []
    for t in range(a.tries):
        tries += 1
        try: raw = chat(msgs, 0.7); o = json.loads(re.search(r"\{.*\}", raw, re.S).group(0)); errs = check(o, j, plan)
        except Exception as e: o, raw, errs = None, "", [f"invalid JSON or call failed: {e}"]
        if o is not None and (best is None or len(errs) < best[0]): best = (len(errs), o, errs)
        if not errs: break
        msgs += [{"role": "assistant", "content": raw}, {"role": "user", "content": "Fix these problems and return the full JSON again: " + "; ".join(errs)}]
    ok = best is not None and not [e for e in best[2] if "speaker" in e or "need" in e]
    if ok:
        o = best[1]
        for x, row in zip(o["utterances"], plan["backchannels"]):   # backchannels are planned: write them as planned
            x["backchannels"] = [dict(text=b["text"], emotion=b["emotion"]) for b in row]
        json.dump(dict(source=dict(file=f, narrative=j["narrative"], speakers=j["speakers"], utterances=[dict(speaker=u["speaker"], text=u["tts_text"], interrupt=u["uttr_type"] == "interrupt",
                  backchannels=[b["tts_text"] for b in u["backchannels"]]) for u in U]), plan=plan, rewrite=o, problems_left=best[2], tries=tries), open(outp, "w"), indent=1, ensure_ascii=False)
    return dict(file=f, tries=tries, secs=round(time.time() - t0, 1), ok=ok, judge_left=best[2] if best else errs)

L = open(a.plans).read().splitlines()
failed = set()
if os.path.exists(f"{a.out}/log.jsonl"):
    for l in open(f"{a.out}/log.jsonl"):
        try: r = json.loads(l)
        except Exception: continue
        if r.get("ok") is False: failed.add(r["file"])
L = [l for l in L if json.loads(l)["file"] not in failed and not os.path.exists(f"{a.out}/{os.path.basename(json.loads(l)['file'])}")]
print(len(L), "planned dialogues to do,", len(failed), "failed earlier and skipped", flush=True)
with ThreadPoolExecutor(a.workers) as ex, open(f"{a.out}/log.jsonl", "a") as log:
    for i, r in enumerate(ex.map(one, L)):
        log.write(json.dumps(r) + "\n"); log.flush()
        if i % 10 == 0: print(i, r, flush=True)
print("done", flush=True)
