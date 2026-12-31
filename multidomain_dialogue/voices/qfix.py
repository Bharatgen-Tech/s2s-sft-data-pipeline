# 31 Dec user: questions written with a full stop are read flat by the TTS. Turn question-shaped sentences that end in "." / "।" into "?".
import re
LEAD=r"(?:(?:sir|madam|ma'am|ji|haan ji|okay|ok|so|and|but|then|arre|arey|accha|achha|acha|yaar|beta|bhaiya|didi|uncle|aunty|bhai|dear|please|sorry|hello|hi)[,!]?\s+)*"
WH=re.compile(r"^"+LEAD+r"(what|which|who|whom|whose|where|when|why|how)\b(?!\s+(?:a|an|nice|lovely|sweet|great|wonderful|terrible|sad|kind|strange|funny)\b)(?!\s+(?:much|many)\s+i\s+(?:love|miss))",re.I)
DO=re.compile(r"^"+LEAD+r"(do|does|did)\s+(you|i|we|he|she|they|your|my|his|her|our|their)\b",re.I)
AUX=re.compile(r"^"+LEAD+r"(is|are|am|was|were|can|could|will|would|shall|should|have|has|had|may|might|won't|can't|don't|doesn't|didn't|isn't|aren't|wasn't|haven't|hasn't|shouldn't|wouldn't|couldn't)\s+(you|i|we|he|she|it|they|this|that|there|these|those|the|my|your|his|her|our|their|anyone|someone|somebody|everything|anything)\b",re.I)
TAG=re.compile(r"\w+(?:\s+\w+){2,},\s*(right|na|naa|isn\'t it|aren\'t you|don\'t you|haina|hai na)\s*\.$",re.I)
HQ=re.compile(r"^(?:[^,।?!]{1,20}[,!]\s+)?(क्या|कौन|कौनसा|कौनसी|कब|कहाँ|कहां|कैसे|क्यों|किसने|किसको|किसका|किसकी)(?=[\s,?।]|$)(?!\s+बात)(?!\s+भी)(?!\s+पता)")
def fix_sentence(s):
    t=s.rstrip()
    if t[:1].islower() or t.endswith(".."): return s   # a lowercase start is a fragment ("which worries me.")
    if t.endswith(".") and (WH.match(t) and not re.match(r"^(?:"+LEAD+r")(which|who|where|when)\b.*?,",t,re.I) or AUX.match(t) or DO.match(t) or TAG.search(t)):
        return t[:-1]+"?"+s[len(t):]
    if (t.endswith("।") or t.endswith(".")) and HQ.match(t): return t[:-1]+"?"+s[len(t):]
    return s
def fix(text):
    parts=re.split(r"(?<!\bMr\.)(?<!\bMrs\.)(?<!\bDr\.)(?<!\bMs\.)(?<!\bSt\.)(?<=[.?!।])(\s+)",text)
    return "".join(fix_sentence(p) if p.strip() else p for p in parts)
if __name__=="__main__":
    for t in ["Sir, which error message appears on the screen exactly.","Please tell me the ending of your application reference number.","Do not worry now.","Was thinking about that trip.","which worries me.","Can you send it today. I will wait.","What a lovely day.","It works, right.","Are you sure about this.","How much do I pay.","ठीक है, क्या तुम कल आओगे।","क्या बात है।","कैसे भी करके आ जाना।"]:
        print(f"{t!r:70} -> {fix(t)!r}")
