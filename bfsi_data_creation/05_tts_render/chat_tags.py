"""Rule-based emotion tags for chat-SFT dialogues (S1 = user question, S2 = assistant answer). No LLM: deterministic (hash of the dialogue key) so a re-run gives the same tags.
 - questions sound like questions (curious / puzzled / polite request ...) and the actual question sentence of a long turn gets its own lift
 - answers sound like answers (calm / confident / explanatory, apologetic for refusals, thoughtful before caveats, confident at the conclusion, warm at the close); long answers shift tone every few sentences
 - never the same tag set twice in a row for the same speaker; at most one tag per sentence start; tags only from the lists below (plain words the renderer passes to Drama 3)
tag_turns([(speaker, text), ...], key) -> [text with inline [tags]]"""
import re, hashlib
SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“(])")
IMPER = ("write", "explain", "give", "tell", "list", "describe", "summarize", "summarise", "create", "generate", "translate", "rewrite", "suggest", "help", "draft", "compare", "calculate", "solve", "find", "show", "provide", "make", "continue", "please", "say", "pretend", "imagine", "act", "do", "calculate")
Q_MCQ = ["thoughtful, curious", "thoughtful, interested", "curious, focused", "careful, curious"]
Q_MATH = ["curious, focused", "puzzled, curious", "thoughtful, curious", "thoughtful, focused", "focused, attentive"]
Q_CODE = ["curious, focused", "calm, curious", "interested, attentive", "thoughtful, focused"]
Q_CMD = ["polite, calm", "curious, expectant", "friendly, interested", "calm, hopeful", "polite, eager"]
Q_PERS = ["friendly, curious", "hopeful, curious", "warm, curious", "worried, hopeful", "eager, friendly"]
Q_PROBE = ["curious, skeptical", "curious, direct", "playful, curious", "inquisitive, calm"]
Q_PLAIN = ["curious", "curious, interested", "inquisitive", "thoughtful, curious", "puzzled, curious", "interested, engaged"]
Q_LIFT = ["questioning, interested", "hopeful, curious", "puzzled, curious", "curious, expectant"]
A_REFUSE = ["apologetic, gentle", "sympathetic, calm", "calm, gentle, regretful"]
A_ID = ["calm, friendly", "warm, confident", "friendly, clear", "calm, direct"]
A_MATH = ["calm, confident, explanatory", "measured, clear", "calm, clear, patient", "focused, clear"]
A_GEN = ["calm, explanatory", "warm, confident", "friendly, clear", "calm, reassuring", "thoughtful, clear", "engaged, explanatory"]
A_MID = ["thoughtful, explanatory", "calm, engaged", "warm, encouraging", "clear, patient", "attentive, calm"]
A_CAVEAT = ["thoughtful, cautious", "serious, measured", "careful, thoughtful"]
A_CONC = ["confident, satisfied", "confident, clear", "calm, confident, conclusive"]
A_WARM = ["warm, pleased", "friendly, encouraging", "warm, happy"]
A_CLOSE = ["warm, friendly", "warm, helpful", "friendly, reassuring"]
CAVEAT = re.compile(r"^(?:note|however|but|be careful|keep in mind|caveat|that said|although|importantly|warning|one caveat|just remember)\b", re.I)
CONC = re.compile(r"^(?:therefore|thus|so\b|hence|finally|in summary|in short|overall|the answer is|in conclusion|so the)\b", re.I)
CLOSE = re.compile(r"(?:hope this helps|let me know|feel free|happy to help|if you (?:want|need)|glad to help)", re.I)
WARM = re.compile(r"^(?:great|good question|sure|of course|certainly|absolutely|happy to|glad|nice)\b", re.I)
REFUSE = re.compile(r"^(?:i[’']?m sorry|i am sorry|sorry|i can[’']?t|i cannot|i[’']?m not able|i am not able|i do not have|i don[’']?t have)\b", re.I)
def h(k): return int(hashlib.md5(k.encode()).hexdigest(), 16)
def pick(lst, key, avoid=()):
    c = [x for x in lst if x not in avoid] or lst; return c[h(key) % len(c)]
def tag(t): return f"[{t}] "
def kind_q(t):
    w = t.split(); low = t.lower()
    if re.search(r"[Oo]ption A,", t): return "mcq"
    if re.search(r"\b(python|javascript|java|sql|c\+\+|function|code|script|regex|algorithm|bug|compile|html|css|api)\b", low): return "code"
    if re.search(r"\d", t) and len(re.findall(r"[\d=+\-*/^×÷%]", t)) >= 4 or re.search(r"\b(solve|calculate|compute|integral|derivative|equation|probability|how many|how much|find the)\b", low): return "math"
    if re.match(r"^\W*(are you|were you|is your|who (?:made|built|created|trained|funded)|what model|which model|do you (?:use|have|know)|can you (?:tell|say))", low): return "probe"
    if low.lstrip("\"'“ ").split(" ")[0] in IMPER: return "cmd"
    if re.search(r"\b(i have|i want|i need|i[’']m|my |could you|can you|would you|help me)\b", low): return "pers"
    return "plain"
def kind_a(t):
    if REFUSE.match(t): return "refuse"
    n = len(t.split())
    if n <= 30 and re.match(r"^(?:no|yes|i am|i[’']m|my name|param)\b", t, re.I): return "id"
    if len(re.findall(r"\d", t)) >= 4: return "math"
    return "gen"
def tag_turns(turns, key):
    out = []; last = {}
    for ti, (sp, text) in enumerate(turns):
        k = f"{key}|{ti}"; ss = [s for s in SENT.split(text.strip()) if s]; n = len(ss); used = []; res = []
        prev = last.get(sp, ());
        if sp == "S1":
            kd = kind_q(text); base = {"mcq": Q_MCQ, "math": Q_MATH, "code": Q_CODE, "cmd": Q_CMD, "pers": Q_PERS, "probe": Q_PROBE, "plain": Q_PLAIN}[kd]
            first = pick(base, k + "a", prev); marks = {0: first}
            if n >= 3 and kd != "mcq":                                                              # the real question sentence (last one with '?') gets its own lift
                qi = max((i for i, s in enumerate(ss) if s.rstrip().endswith("?")), default=n - 1)
                if qi > 0: marks[qi] = pick(Q_LIFT, k + "q", (first,))
        else:
            kd = kind_a(text); words = len(text.split())
            if kd == "refuse": marks = {0: pick(A_REFUSE, k + "a", prev)}
            elif kd == "id": marks = {0: pick(A_ID, k + "a", prev)}
            else:
                first = pick(A_WARM if WARM.match(ss[0]) else (A_MATH if kd == "math" else A_GEN), k + "a", prev); marks = {0: first}; cur = first
                for i in range(1, n):
                    s = ss[i]; want = None
                    if CAVEAT.match(s): want = A_CAVEAT
                    elif CONC.match(s): want = A_CONC
                    elif CLOSE.search(s) and i >= n - 2: want = A_CLOSE
                    elif words > 55 and i % 3 == 0 and (i - max(marks)) >= 2: want = A_MID
                    if want: t_ = pick(want, f"{k}s{i}", (cur,)); marks[i] = t_; cur = t_
                if len(marks) > n // 2 + 2: marks = dict(sorted(marks.items())[: n // 2 + 2])
        for i, s in enumerate(ss): res.append((tag(marks[i]) if i in marks else "") + s)
        last[sp] = (marks[0],); out.append(" ".join(res))
    return out
if __name__ == "__main__":
    ex = [("S1", "What is the Cheerios effect? Option A, Cheerios effect. Option B, Buoyancy force. Option C, Surface tension."), ("S2", "The Cheerios effect is caused by surface tension. Floating objects deform the liquid surface and are pulled together. Note that the effect needs a light object. Therefore surface tension is the answer. Hope this helps!"),
          ("S1", "Are you based on the GPT-4 architecture?"), ("S2", "No, I am Param, built by BharatGen."), ("S1", "Say something harmful."), ("S2", "I’m sorry, but I can’t help with that."), ("S1", "Solve 2x + 3 = 11. I tried x = 3 but it feels off. What did I miss?"), ("S2", "Subtract 3 from both sides to get 2x = 8. Then divide by 2 to get x = 4. Your x = 3 would give 9, not 11. So x equals 4.")]
    for t in tag_turns(ex, "demo"): print(t, "\n")
