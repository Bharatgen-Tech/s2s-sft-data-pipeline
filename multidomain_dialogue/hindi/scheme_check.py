# 28 Dec: the writer invents scheme names ("National Mushroom Development Programme") and the Qwen judge rates them real.
# A scheme-like proper name is allowed only if a name from schemes_allow.json (Wikipedia list + our vetted facts + curated) is inside it.
import json, re, os
_A = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "schemes_allow.json")))
def _n(s):
    s = s.lower().replace("&", "and").replace("pradhan mantri", "pm").replace("prime minister", "pm").replace("sinchayee", "sinchai").replace("voter's", "voters").replace("voter s", "voters").replace("immunization", "immunisation").replace("employee provident", "employees provident").replace("program ", "programme ").replace("yojna", "yojana")
    s = re.sub(r"[^a-z0-9 ]", " ", s); s = re.sub(r"\b(the|of|for|scheme|yojana|programme|program|mission|portal)\b", " ", s)
    return " ".join(s.split())
ALLOW = sorted({_n(a) for a in _A if _n(a)}, key=len, reverse=True)
PAT = re.compile(r"\b((?:[A-Z][\w\-’'&]*\s+){1,7}(?:Scheme|Programme|Program|Yojana|Yojna|Mission|Abhiyan|Abhiyaan|Portal|Fund|Bima))\b")
LEAD = re.compile(r"^(?:(?:The|A|An|Under|And|For|Or|Can|Then|My|Your|Our|This|That|Hello|Hi|Okay|Ok|Sir|Madam|Yes|No|So|Also|Apply|Search|Pehle|Via|Through|On|In|At|Check|Open|Visit|Use|Try|Is|It|Its|With|From)\s+)+")
def bad_schemes(text):
    out = []
    for m in PAT.findall(text):
        m = LEAD.sub("", m.strip())
        if len(m.split()) < 2 or re.match(r"(State|District|Police|City|Municipal|Local)\b", m) or re.search(r"\bPolice\b", m): continue   # generic descriptions, not claims of a named scheme
        k = _n(m)
        if not k or any(a and (a in k or (len(k) > 6 and k in a)) for a in ALLOW): continue
        out.append(m)
    return out
