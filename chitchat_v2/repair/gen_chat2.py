"""Chit-chat writer, split the way Priti's BFSI split_turns.py works (23 Dec 2026).
  plan  : gpt-oss plans the situation, emotion arc and a fixed turn list (speaker, emotion, beat, length, cut / bc / laugh marks).
  turns : gpt-oss writes ONE turn's words at a time, seeing the conversation so far. The code adds all structure:
          - cut-off: the model also gives the sentence it was starting; the code keeps its first 3-6 words and adds "—".
            The next turn is told it is cutting in on those words and must react to them; the cut speaker's next turn is
            told not to restart the unfinished sentence.
          - backchannel: placed by the code after a complete sentence, nearest the middle, never first or last.
          - laugh: the code puts "[laughs]" at the start of a planned laugh turn.
          A turn that fails a check is rewritten alone with the reason (up to 3 times).
  judge : gpt-oss reads the whole chat; only the turns it names are rewritten (2 rounds).
Usage: python gen_chat2.py <in.json> <behavior_sd_source.json> <out_dir> --url URL[,URL]"""
import sys, os, re, json, random, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
inp, srcf, out = sys.argv[1:4]; URLS = sys.argv[sys.argv.index("--url") + 1].split(",")
SRCDIR = sys.argv[sys.argv.index("--src") + 1] if "--src" in sys.argv else f"{out}/../src"
S = json.load(open(inp)); O = json.load(open(srcf)); k = os.path.basename(inp)[:-5]; rng = random.Random(k + "v2")
names = list(S["speakers"]); desi = S["code_switch"] != "Pure English"
EMOS = ['amused', 'annoyed', 'anxious', 'calm', 'confused', 'curious', 'earnest', 'embarrassed', 'excited', 'frustrated', 'grateful',
        'happy', 'impressed', 'neutral', 'proud', 'relieved', 'sad', 'surprised', 'sympathetic', 'thoughtful', 'warm', 'worried']
INDIAN = {"achha", "acha", "accha", "arre", "arrey", "haan", "na", "yaar", "matlab", "ji", "bas", "chalo", "bilkul", "ekdum", "wah",
          "waah", "badhiya", "bhai", "nahi", "theek", "hai", "kya", "sahi", "pakka", "bindaas", "jugaad"}
FEEL = re.compile(r"\bI(?:'m| am| feel)\s+(?:so\s+|really\s+|very\s+)?(happy|sad|upset|angry|excited|frustrated|annoyed|worried|anxious|nervous|thrilled|disappointed|pumped|stoked|ecstatic|scared|devastated|furious|overjoyed|stressed)\b", re.I)
STOP = {"the", "a", "an", "and", "to", "of", "i", "it", "is", "was", "that", "my", "you", "in", "on", "so", "but", "then", "me", "we",
        "for", "at", "with", "this", "be", "just", "like", "um", "uh", "if", "are", "do", "your", "he", "she", "they", "what"}
AGREE = {"exactly", "right", "true", "yeah", "yes", "totally", "absolutely", "oh", "wow", "thanks", "okay", "so", "well", "haha"}
LOG = open(f"{out}/{k}.log", "w")
def log(*a): print(*a, file=LOG, flush=True)

def chat(content, effort="medium", tok=6000):
    for t in range(6):
        try:
            b = json.dumps(dict(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": content}], reasoning_effort=effort,
                                max_tokens=tok, temperature=0.8)).encode()
            r = json.load(urllib.request.urlopen(urllib.request.Request(rng.choice(URLS), b, {"Content-Type": "application/json"}), timeout=900))
            x = r["choices"][0]["message"]["content"] or ""
            return json.loads(x[x.index("{"):x.rindex("}") + 1])
        except Exception as e: log("  llm retry", t, repr(e)[:120]); __import__("time").sleep(5 * (t + 1))
    raise SystemExit(f"{k}: llm failed")

who = "\n".join(f"- {n}: {S['speakers'][n]['gender']}" for n in names)
orig = "\n".join(f"{u['speaker']}: {u['tts_text']}" for u in O["utterances"])
LANG = ("Natural Indian English. You may use one single Indian word in this turn ONLY if it truly fits (the whole chat has at most three): "
        "'achha' = oh I see, reacting to news the OTHER person just gave; 'arre' = surprise or mild protest at the start; 'yaar' = friendly "
        "'man' at the end of a sentence; 'na' = tag 'right?' at the end; 'haan' = yes, answering the other's question; 'bas' = 'that's it / "
        "enough', only as its own exclamation, never meaning 'exactly' or 'yes'. No other Hindi." if desi else
        "Pure Indian English: no Hindi or other Indian-language words at all (no haan, achha, yaar, arre, na, bas). 'Lakh', 'crore' are fine.")

LAUGH = ("true only if the PREVIOUS turn's beat is a joke or something comic, and this turn laughs at it (exactly 1 in the chat; never turn 1 or 2)"
         if rng.random() < 0.33 else "always false: nobody laughs in this chat")
PLAN = f"""You are planning a natural, lively two-person chat in India between:
{who}
They live in or near {S['city']}. Choose a relationship (friends, siblings, cousins, neighbours, colleagues, spouse...) that fits the topic.

TOPIC: take only the topic from this old English dialogue; do not copy its lines or its flat style:
{O['narrative']}
---
{orig}
---
Make it a real conversation: a concrete situation with specific details (a place, a thing, a time, a person), one small problem or piece of
news, one twist or disagreement, and an ending. Both people have their own view and react to each other; no speeches, no generic praise.
Gentle humour where it fits. Facts must be correct.

Plan 14 to 20 turns. Speakers strictly alternate. Each turn:
- "speaker": one of {names}; "emotion": one of {EMOS}; "level": "low", "medium" or "high" (mostly medium; high only at a real peak)
- "beat": what this turn does and what in the PREVIOUS turn it reacts to
- "words": about how many words (4 to 40, mostly 8 to 25, varied)
- "cut": true if the next speaker cuts this turn off because they cannot wait (1 or 2 in the chat; never turn 1 or the last turn; only on a
  turn of 12+ words; the next turn's beat reacts to it)
- "bc": a short sound the OTHER person makes while this turn goes on ("mm", "hmm", "okay", "right", "oh"); only on turns of 18+ words that
  are not cut; 2 to 4 in the chat; null otherwise
- "laugh": {LAUGH}
Emotions change only for a reason in the conversation, one step at a time.
Return JSON only: {{"relationship": "...", "situation": "2-3 sentences", "arc": "per speaker: start, middle, end and why",
"turns": [{{"turn": 1, "speaker": "...", "emotion": "...", "level": "...", "beat": "...", "words": 12, "cut": false, "bc": null, "laugh": false}}, ...]}}"""

def plan_ok(P):
    e = []; T = P.get("turns") or []
    if not 14 <= len(T) <= 20: e.append(f"{len(T)} turns")
    for i, t in enumerate(T):
        if t.get("speaker") not in names or (i and t["speaker"] == T[i - 1].get("speaker")): e.append(f"turn {i+1} speaker")
        t["emotion"] = t.get("emotion") if t.get("emotion") in EMOS else "neutral"
        t["level"] = t.get("level") if t.get("level") in ("low", "medium", "high") else "medium"
        t["words"] = int(t.get("words") or 15)
        if t.get("cut") and t.get("bc"): t["bc"] = None
    if T and (T[0].get("cut") or T[-1].get("cut")): T[0]["cut"] = T[-1]["cut"] = False
    return e

W = lambda x: re.findall(r"[a-z']+", re.sub(r"\[[^\]]*\]", " ", x.lower().replace("’", "'")))
cap = lambda x: x[:1].upper() + x[1:]

def turn_prompt(P, T, i, texts, extra):
    t = T[i]; other = [n for n in names if n != t["speaker"]][0]
    conv = "\n".join(f"{T[j]['speaker']}: {texts[j]}" for j in range(i)) or "(this is the first turn)"
    X = []
    if i and T[i - 1].get("cut"): X.append(f"You are CUTTING IN: {other} was cut off mid-sentence. Start by reacting to their last words "
                                           f"(\"{texts[i-1].split('. ')[-1].rstrip('—')}\"), picking up a word from them, like a real interruption.")
    if i > 1 and T[i - 2].get("cut"): X.append(f"{other} has just cut in on you: answer what they said; do not restart your unfinished sentence.")
    if t.get("cut"): X.append("Your turn will be CUT OFF: also give \"unfinished\": the first 3 to 6 words of the next sentence you were starting "
                              "when the other person cut in (an unfinished sentence, for example \"and then the man at the\").")
    if t.get("laugh"): X.append(f"You are laughing at what {other} just said; the laugh is added for you, write only the words after it.")
    if i == 0: X.append("Open naturally: a greeting or a natural start, then the reason you are talking.")
    if i == len(T) - 1: X.append("This is the last turn: close the conversation naturally.")
    return f"""Write the next turn of a spoken chat in India.
PEOPLE:
{who}
CITY: {S['city']}. RELATIONSHIP: {P.get('relationship')}
SITUATION: {P.get('situation')}
EMOTION ARC: {P.get('arc')}

CONVERSATION SO FAR:
{conv}

NOW WRITE turn {i+1}: {t['speaker']}, feeling {t['emotion']} ({t['level']}), about {t['words']} words.
What it does: {t.get('beat', '')}
{chr(10).join(X)}
RULES: {LANG} Spoken words only: numbers in words, no digits or symbols, no brackets or stage directions, never write a laugh. The feeling
comes through the words; never name it. Short natural sentences, an occasional "um" or restart; no speeches, no lists of three. React to
what {other} just said. Sound like relaxed everyday speech between people who know each other: full, grammatical sentences with their
small words (articles, "I", "it"), contractions, plain everyday words. Never telegraphic, note-like or flowery; no strings of
comma-joined fragments. Say one clear thing; it must follow from the last line. Don't start with the same word as {t['speaker']}'s earlier turns. Use names rarely.
{extra}
Return JSON only: {{"text": "..."{', "unfinished": "..."' if t.get('cut') else ''}}}"""

def turn_check(T, i, d, texts):
    t = T[i]; s = (d.get("text") or "").strip().replace("’", "'"); w = W(s); e = []
    if not w: return ["empty"]
    if re.search(r"\d|[₹%]|\bRs\b", s): e.append("no digits or symbols; write numbers in words")
    if re.search(r"\[|\]|\(|\)|\*|\{|\}", s): e.append("no brackets or stage directions")
    if re.search(r"\b(ha|he|hah)(\s*(ha|he|hah))+\b|\bhaha\w*|\bhehe\w*|\blol\b", s, re.I): e.append("do not write a laugh")
    if FEEL.search(s): e.append("do not name the feeling")
    ind = [y for y in w if y in INDIAN]
    if ind and not desi: e.append(f"no Indian words ({ind}): this chat is Pure English")
    if desi and len(ind) > 1: e.append("at most one Indian word in a turn")
    if desi and ind and sum(1 for j in range(i) for y in W(texts[j]) if y in INDIAN) + len(ind) > 3: e.append("the chat already has three Indian words; use none")
    if re.search(r"\bbas\b[!,.]?\s+(exactly|yes|yeah|right|true|totally|absolutely)", s, re.I): e.append("'bas' never means 'exactly'")
    if len(w) > max(t["words"] * 1.7, t["words"] + 12) or len(w) > 55: e.append(f"too long: {len(w)} words, aim for about {t['words']}")
    if w[0] in AGREE and any(W(texts[j])[:1] == [w[0]] for j in range(i) if T[j]["speaker"] == t["speaker"]): e.append(f"do not start with '{w[0]}' again")
    if i and T[i - 1].get("cut"):
        tail = set(W(texts[i - 1].split(". ")[-1])) - STOP
        if tail and not tail & set(w[:12]): e.append(f"you are cutting in: pick up a word from the other's last words ({' '.join(sorted(tail))})")
    if not t.get("cut") and re.search(r"[—–-]\s*$", s): e.append("finish the sentence; this line must not end cut off")
    if t.get("cut"):
        u = W(d.get("unfinished") or "")
        if not 2 <= len(u) <= 8: e.append("give \"unfinished\": the first 3 to 6 words of the sentence you were starting")
    for nm in names:
        if sum(len(re.findall(rf"\b{nm}\b", x)) for x in texts[:i] + [s]) > 2: e.append(f"do not say the name {nm} again")
    allt = " ".join(texts[:i] + [s]).lower().replace("’", "'")
    for fw in ("actually", "honestly", "you know", "i mean", "basically", "literally", "yaar", "seriously"):
        if fw in s.lower() and len(re.findall(rf"\b{fw}\b", allt)) > 1: e.append(f"'{fw}' was already said in this chat; do not use it again")
    return e

def finish(T, i, d):
    """model words -> turn text with the cut; laugh and backchannel kept separate"""
    t = T[i]; body = cap(re.sub(r"\s+", " ", d["text"]).strip())
    if t.get("cut"):
        body = body.rstrip(" ,;:—-")
        if body[-1] not in ".?!": body += "."
        unf = " ".join((d.get("unfinished") or "and then").strip(" .,!?;:—-").split()[:6])
        body = f"{body} {cap(unf)}—"
    return body

def place_bc(text, t):
    """after a complete sentence nearest the middle, never the first words or the end"""
    if not t.get("bc") or t.get("cut"): return []
    n = len(text.split()); spots = [m.end() for m in re.finditer(r"[.?!](?=\s+[A-Za-z])", text)]
    spots = [p for p in spots if 4 <= len(text[:p].split()) <= n - 4] or \
            [m.end() - 1 for m in re.finditer(r",(?=\s)", text) if 6 <= len(text[:m.end()].split()) <= n - 5]
    if not spots: return []
    p = min(spots, key=lambda q: abs(len(text[:q].split()) - n / 2))
    bc = str(t["bc"]).strip().strip(".!").capitalize() or "Mm"
    if not desi and bc.lower() in INDIAN: bc = "Mm"
    if bc.lower() not in {"mm", "mm-hmm", "hmm", "okay", "right", "oh", "achha", "haan", "ah", "yeah", "uh-huh", "accha"}: bc = "Mm"   # 24 Dec: a planned "Haha" would be read out as a word
    return [dict(text=bc + ".", emo="neutral", after=" ".join(text[:p].rstrip(".?!,").split()[-5:]))]

# ---- plan
P = None
for r in range(3):
    P = chat(PLAN, "medium", 9000); e = plan_ok(P); log("plan", r, e)
    if not e: break
else: raise SystemExit(f"{k}: plan failed")
json.dump(P, open(f"{out}/{k}.plan.json", "w"), ensure_ascii=False, indent=1)
T = P["turns"]; texts = [""] * len(T); raw = [None] * len(T)

def write_turn(i, extra=""):
    probs = []
    for r in range(4):
        d = chat(turn_prompt(P, T, i, texts, extra + ("\nYOUR LAST TRY HAD THESE PROBLEMS, fix them: " + "; ".join(probs) if probs else "")))
        probs = turn_check(T, i, d, texts)
        if not probs or r == 3: break
        log(f"  turn {i+1} retry {r}: {probs}")
    if probs: log(f"  turn {i+1} kept with {probs}")
    raw[i] = d; texts[i] = finish(T, i, d)

for i in range(len(T)): write_turn(i)

# ---- smoothing pass (24 Dec 2026): one call makes the words sound like real speech; structure stays as the code made it
def tail_of(x): return re.split(r"(?<=[.?!])\s+", x)[-1] if x.endswith("—") else ""
POLISH = """You are a dialogue editor. Below is a spoken chat in India between {who2}. Make every line sound like natural, relaxed,
grammatical spoken Indian English between people who know each other: fix broken grammar, odd or flowery phrases ("a reboot for the mind"),
comma-joined fragments, lines that do not follow from the line before, and words repeated across lines ("actually", "honestly", "you know",
"yaar": each at most once in the chat). Keep each line's speaker, meaning, feeling and about the same length (shorter is fine). Keep facts,
names and numbers consistent. {lang2}
Lines that end with "—" are cut off by the next speaker on purpose: keep their last words, from the last sentence start to the "—", exactly as
they are. A line marked (cuts in) must still react to those last words. Do not add laughs, stage directions, brackets or digits.
CHAT:
{conv}
Return JSON only: {{"turns": [{{"turn": 1, "text": "..."}}, ...]}} with exactly {n} turns."""
conv = "\n".join(f"{i+1}. {T[i]['speaker']}{' (cuts in)' if i and T[i-1].get('cut') else ''}{' (laughing)' if T[i].get('laugh') else ''}: {texts[i]}" for i in range(len(T)))
try:
    Pz = chat(POLISH.format(who2=" and ".join(f"{n} ({S['speakers'][n]['gender']})" for n in names), lang2=LANG, conv=conv, n=len(T)), "high", 14000)
    new = [x.get("text", "").strip() for x in Pz.get("turns", [])]
    lab = re.compile(r"^\s*(?:\d+\.\s*)?(?:(?:%s)\s*)?(?:\((?:cuts in|laughing)\)\s*)*:?\s*" % "|".join(map(re.escape, names)))
    new = [lab.sub("", x, count=1).strip() for x in new]
except SystemExit: new = []
kept = 0
if len(new) == len(T):
    for i in range(len(T)):
        d = {"text": new[i]}
        if T[i].get("cut"):
            tl = tail_of(texts[i])
            if not new[i].endswith(tl): log(f"  polish turn {i+1}: cut words changed: {new[i][-40:]!r} vs {tl!r}"); continue
            d["text"] = new[i][: len(new[i]) - len(tl)].strip()
            d["unfinished"] = tl.rstrip("—")
        old = texts[i]; texts[i] = ""
        probs = [q for q in turn_check(T, i, d, texts[:i] + [""] * (len(T) - i)) if not q.startswith("do not start with")]
        texts[i] = finish(T, i, d) if not probs else old
        if probs: log(f"  polish turn {i+1} rejected: {probs}")
        kept += not probs
log("polish kept", kept, "of", len(T))

JUDGE = """You are a strict editor of spoken Indian-English conversations used to train a voice assistant. Would a listener find this natural?
Check every turn: does it respond to what the other just said and make sense after it? Is the emotion believable, with no unexplained
jump? Is any Indian word in a wrong place or meaning? Does a [laughs] follow something actually funny? A turn marked "cut off here on purpose" is SUPPOSED to stop mid-sentence: never flag it as unfinished or hanging;
only check that the interruption comes at a natural point and that the interrupter reacts to the words just said? Any wrong fact or contradiction? Any gender wrong for the people
list? Does it sound like real people with specific details, not generic talk?
PEOPLE:
{who}
CONVERSATION:
{conv}
Return JSON only: {{"ok": true or false, "problems": [{{"turn": N, "problem": "what is wrong and how to fix it"}}, ...]}}. ok is false if any
problem would make a listener wince; small style notes alone do not make it false."""
status = "review"
for r in range(3):
    conv = "\n".join(f"{i+1}. {T[i]['speaker']}: {'[laughs] ' if T[i].get('laugh') else ''}{texts[i]}" + ("   <- cut off here on purpose: the next speaker interrupts" if T[i].get('cut') else "") for i in range(len(T)))
    J = chat(JUDGE.format(who=who, conv=conv), "high", 12000); log("judge", r, J)
    if J.get("ok"): status = "passed"; break
    if r == 2: break
    bad = {}
    for p in J.get("problems") or []:
        try: n = int(p.get("turn")) - 1
        except Exception: continue
        if 0 <= n < len(T): bad.setdefault(n, []).append(p.get("problem", ""))
    for n in sorted(bad):
        later = texts[n + 1:]; texts_save = texts[:]
        write_turn(n, "AN EDITOR FOUND THESE PROBLEMS in your earlier version of this turn, fix them: " + "; ".join(bad[n]) +
                   (f"\nThe conversation continues after your turn with: {T[n+1]['speaker']}: {later[0]}" if later else ""))

U = []
for i, t in enumerate(T):
    U.append(dict(sp=t["speaker"], emo=f"{t['emotion']}|{t['level']}", interrupt=bool(i and T[i - 1].get("cut")),
                  text=("[laughs] " if t.get("laugh") else "") + texts[i], bc=place_bc(texts[i], t)))
json.dump(dict(narrative=P.get("situation"), utterances=[dict(uttr_idx=i, speaker=u["sp"], tts_text=u["text"], backchannels=[], start_time=sum(len(x["text"].split()) / 2.6 + 0.4 for x in U[:i]), end_time=sum(len(x["text"].split()) / 2.6 + 0.4 for x in U[:i]) + len(u["text"].split()) / 2.6) for i, u in enumerate(U)]),
          open(f"{SRCDIR}/{k}.json", "w"), ensure_ascii=False, indent=1)
json.dump(dict(source=f"/w/src/{k}.json", narrative=P.get("situation"), code_switch=S["code_switch"], city=S["city"], speakers=S["speakers"],
               relationship=P.get("relationship"), arc=P.get("arc"), writer="gen_chat2 (turn by turn)", writer_status=status,
               based_on=S.get("source"), utterances=U), open(f"{out}/{k}.json", "w"), ensure_ascii=False, indent=1)
print(k, status, len(U))
