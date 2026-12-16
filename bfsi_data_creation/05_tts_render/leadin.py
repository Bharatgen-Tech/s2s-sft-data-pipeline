"""Spoken-form fixes for SFT chat text (used by s3_regen_leadins.py; can also go into s3_to_dialogues.py clean()).
 answers  (S2): drop a leading label  'Answer:'  'Final answer:'  'Solution:'  'Correct answer:'  'Correct choice:'   (the voice would say 'Answer colon ...')
 questions(S1): drop a leading 'Question:' 'Q:' 'Problem:' (also repeated 'Q: Q:'); turn inline options 'stem?A: x B: y C: z'  or  'A) x B) y'  into  'stem? Option A, x. Option B, y.'
Rows are never dropped here; if a fix would leave nothing, the original text is kept."""
import re
ANS = re.compile(r"^\s*(?:(?:final|correct)\s+answer|answer|solution|correct\s+choice)\s*[:：\-–—]\s*", re.I)
QLAB = re.compile(r"^\s*(?:(?:question|problem|query|q)\s*\d*\s*[:：.]\s*)+", re.I)
OPT = re.compile(r"(?<![A-Za-z0-9])\(?([A-E])\s?(?::|\))\s*(?=\S)")      # 'A:' 'A)' '(A)'  (not 'A.' : too close to initials)
def options(t):
    """'stem A: x B: y' -> 'stem Option A, x. Option B, y.'  (needs markers A, B (, C ...) in order, at least two; else unchanged)"""
    ms = list(OPT.finditer(t)); chain = []
    for m in ms:
        if not chain:
            if m.group(1) == "A": chain = [m]
        elif ord(m.group(1)) == ord(chain[-1].group(1)) + 1 and m.start() >= chain[-1].end(): chain.append(m)
    if len(chain) < 2: return t
    stem = t[:chain[0].start()].strip(); out = []
    for i, m in enumerate(chain):
        body = t[m.end(): chain[i + 1].start() if i + 1 < len(chain) else len(t)].strip().rstrip(".;,"); body = re.sub(r"[,;]?\s+(?:or|and)$", "", body, flags=re.I).strip().rstrip(".;,")
        if not body: return t
        out.append(f"option {m.group(1)}, {body}" + ("" if body[-1] in "?!" else "."))
    if stem and stem[-1] not in ".?!:": stem += ","                       # options start inside the sentence: 'Should I, option A, ...'
    else: out[0] = out[0][0].upper() + out[0][1:]
    if stem == "": out[0] = out[0][0].upper() + out[0][1:]
    return (stem + " " if stem else "") + " ".join(o_[0].upper() + o_[1:] if k_ else o_ for k_, o_ in enumerate(out)) if stem[-1:] != "," else stem + " " + out[0] + " " + " ".join(o_[0].upper() + o_[1:] for o_ in out[1:])
BR = re.compile(r"\[([^\[\]]*)\]")
def unbracket(t):
    """[your answer] / [i] / [ \\boxed{..} ] in the SOURCE text would be read by the renderer as an emotion tag: keep the words, drop the brackets"""
    for _ in range(3):
        n = BR.sub(lambda m: m.group(1).strip() if re.search(r"\w", m.group(1)) else "", t)
        if n == t: break
        t = n
    return re.sub(r"\s{2,}", " ", t).strip()
def fix_turn(speaker, t):
    """returns the fixed text (== t when nothing applies)"""
    n = unbracket(t)
    if speaker == "S2":
        while ANS.match(n): n = ANS.sub("", n, count=1)
    else:
        while QLAB.match(n): n = QLAB.sub("", n, count=1)
        n = options(n)
    n = n.strip()
    if n != t.strip() and n: return n[0].upper() + n[1:] if n[0].isalpha() else n
    return t
if __name__ == "__main__":
    for s, t in [("S2", "Answer: After the 18% increase the flow is 483.8."), ("S2", "Final Answer: 42"), ("S2", "Answer: Answer: x y"), ("S1", "Q: Q: Fungi may form what? A: algae B: plants C: both"),
                 ("S1", "What explains the effect?A: Cheerios effect B: Buoyancy force C: Surface tension D: Capillary action"), ("S1", "Pick one. A) 2E_0/h B) 4E_0/h"), ("S1", "Is A: the answer?"), ("S1", "Question: Where were the law schools?")]:
        print(s, "|", t, "->", fix_turn(s, t))
