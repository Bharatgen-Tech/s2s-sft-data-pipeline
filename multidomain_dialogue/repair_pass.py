"""Code-only repairs on approved dialogues (29 Dec), looped every 20 min so such fixes need no generator restart. Safe to repeat. File times are kept.
1 question marks: undo "Have a nice day?" / "Will do?" (bug in fix_qmarks of 28 Dec 19:40, ~14% of talks), add missing ones with a stricter test.
2 emotion tags: sad news sounds sad, first reply concerned; a flat reply to a very sad line becomes concerned (service) or warm (friends).
Usage: repair_pass.py [loop]"""
import re, json, glob, os, sys, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import emotion_fix as E
AUX = r"(?:can|could|may|will|would|is|are|was|were|have|has|should|shall|does|do|did)"
SUBJ = r"(?:i|you|he|she|it|we|they|there|this|that|these|those|my|your|his|her|our|their|the|any\w*|every\w*|some(?:one|body)|all|both|sir|madam|ma'am|aunty|uncle|papa|mummy|bhaiya|didi)"
BARE = r"(?:do|check|try|see|call|come|tell|update|wait|let|send|be|been|get|go|not|have|keep|take|bring|make|ask|meet|pay|give|visit|look|work|help|love|like|also|still|already|never|always|definitely|surely|just|share|inform|remember|speak|talk|follow|note|submit|message|ping|text|start|carry|confirm|arrange|buy|book|reach|leave|handle|manage|suffice)"
STMT = re.compile(rf"^(?:have (?:a|an|some|patience|faith|fun|good|safe|happy|your)\b(?! (?:look|problem) at)|(?:will|can|could|would|should|has|is|are|was|were|does|did|may|shall) {BARE}\b|do (?:not|let|call|come|check|keep|take|try|tell|visit|send|bring|share|update|inform|remember|the|it|that|this|one|so|some)\b|may (?:god|allah|he|she|his soul|her soul|the almighty)\b|(?:was|were) (?:just )?\w+ing\b|(?:when|where) (?:i|we|he|she|they|my|the)\b)", re.I)
WASK = re.compile(rf"^(?!(?:do|did) (?:the|that|this|it|both|all|these|those|every\w*|some\w*|any\w*)\b)(?:{AUX} {SUBJ}\b|(?:what|which|where|why|who|when) (?:is|are|was|were|do|does|did|can|could|will|would|should|about|else|next|happened|time|number|kind|type)\b|how (?:much|many|long|far|old|is|are|was|do|does|did|can|could|will)\b)", re.I)
def qmarks(t):
    out = []
    for seg in re.findall(r"[^.!?—]+[.!?—]*\s*|[.!?—]+\s*", t):
        m = re.match(r"^(\s*)(.*?)([.!?—]*)(\s*)$", seg, re.S); a, s, p, z = m.groups()
        if p == "?" and STMT.match(s) and not re.search(r"(?:, (?:right|na|no|okay|ok|haan)|\bor)$", s, re.I): p = "."
        elif p == "." and WASK.match(s) and not STMT.match(s) and not re.search(r"^(?:what|which|where|when|how|who)\b.*\b(?:is|are|was) (?:that|what|because|why)\b", s, re.I) and len(s.split()) <= 25: p = "?"
        out.append(a + s + p + z)
    return "".join(out)
VSAD = {"sad", "crying", "heartbroken", "grieving", "panicked", "terrified", "desperate"}; FLAT = {"neutral", "informative", "professional", "curious", "matter-of-fact", "routine", "formal"}
def repair(d):
    U = d["utterances"]; C = collections.Counter()
    for u in U:
        q = qmarks(u["text"])
        if q != u["text"]: C["to ." if q.count("?") < u["text"].count("?") else "to ?"] += 1; u["text"] = q
    C["news tags"] += E.fix_emotions(U)
    for a, b in zip(U, U[1:]):
        if a["spk"] != b["spk"] and a.get("emotion") in VSAD and b.get("emotion") in FLAT: b["emotion"] = "warm" if d["card"].get("peer_known") else "concerned"; C["flat reply"] += 1
    return C
def run(since):
    T = collections.Counter(); n = 0
    for f in glob.glob(os.path.dirname(os.path.abspath(__file__)) + "/../out_judged/*/*.json"):
        try:
            st = os.stat(f)
            if st.st_mtime < since or st.st_mtime > time.time() - 20: continue
            d = json.load(open(f))
        except Exception: continue
        if d.get("status") != "pass": continue
        c = repair(d)
        if sum(c.values()): open(f + ".tmp", "w").write(json.dumps(d, ensure_ascii=False, indent=1)); os.replace(f + ".tmp", f); os.utime(f, (st.st_atime, st.st_mtime)); T += c; n += 1
    print(time.strftime("%d %b %H:%M"), "repaired", n, dict(T), flush=True)
if __name__ == "__main__":
    s = 0
    while True:
        t = time.time(); run(s); s = t - 600
        if len(sys.argv) < 2: break
        time.sleep(1200)
