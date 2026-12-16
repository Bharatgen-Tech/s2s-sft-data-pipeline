"""Spoken forms for numbers, policy names and clause labels (Indian English).

Used by both scripts:
  ../scenario_generation/generate_scenarios.py  writes names, clause labels and clause figures in the script in spoken form, so the
                         dialogue model has nothing in digits to copy.
  generate_dialogues.py  converts any digits the model still writes into words before the checks.
"""
import re

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen").split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()


def words_99(n):
    if n < 20:
        return ONES[n]
    t, o = divmod(n, 10)
    return TENS[t - 2] + ("-" + ONES[o] if o else "")


def num_words(n):
    """Whole number in words, Indian system: 1250000 -> 'twelve lakh fifty thousand'."""
    n = int(n)
    if n < 100:
        return words_99(n)
    parts = []
    for size, name in ((10 ** 7, "crore"), (10 ** 5, "lakh"), (1000, "thousand"), (100, "hundred")):
        q, n = divmod(n, size)
        if q:
            parts.append((num_words(q) if size == 10 ** 7 else words_99(q)) + " " + name)
    if n:
        parts.append(words_99(n))
    return " ".join(parts)


def digits_words(s):
    return " ".join(ONES[int(c)] for c in s if c.isdigit())


def decimal_words(s):
    """'12.5' -> 'twelve point five'; '2.0' -> 'two point zero'; '4.21' -> 'four point two one'."""
    s = s.replace(",", "")
    if "." in s:
        a, b = s.split(".", 1)
        return (num_words(int(a)) if a else "zero") + " point " + digits_words(b)
    return num_words(int(s))


def section_words(s):
    """'6.17.7' -> 'six point one seven point seven'; '2.2.1' -> 'two point two point one'."""
    head, *rest = s.split(".")
    return " point ".join([num_words(int(head))] + [digits_words(r) for r in rest if r])


# ---------------------------------------------------------------- free text
AMT = r"\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?"
SCALE = r"(?:\s*\([a-z -]+\))?(?:\s*(lakhs?|crores?)\b)?"         # Rs. 7(seven) lakhs, Rs 2 crore
CUR = re.compile(r"(?:₹|\bRs\.?|\bINR)\s*(" + AMT + r")" + SCALE + r"(?:/-)?", re.I)
PCT = re.compile(r"(\d+(?:\.\d+)?)\s*%")
CODE = re.compile(r"\b([A-Za-z]+)\s?(0\d)\b")            # Excl01, Excl 03
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def normalize(text, ending=None):
    """Write every number in words. The policy number ending (if given) is read digit by digit."""
    t = text
    if ending:
        t = re.sub(r"\b" + re.escape(ending) + r"\b", digits_words(ending), t)
    t = CUR.sub(lambda m: decimal_words(m.group(1)) + (" " + m.group(2).lower().rstrip("s") if m.group(2) else "") + " rupees", t)
    t = PCT.sub(lambda m: decimal_words(m.group(1)) + " percent", t)
    t = CODE.sub(lambda m: ("exclusion" if m.group(1).lower() == "excl" else m.group(1)) + " " + digits_words(m.group(2)), t)
    t = re.sub(r"\b(\d+(?:\.\d+){2,})\b", lambda m: section_words(m.group(1)), t)          # 6.17.7
    t = re.sub(r"\b(19|20)(\d\d)\b(?![,.]\d)(?!\s*(?:rupees|days?|months?|hours?|years?|lakhs?|percent|%))", lambda m: words_99(int(m.group(1))) + " " +
               (words_99(int(m.group(2))) if m.group(2) != "00" else "hundred"), t)          # years: twenty twenty-four
    t = NUM.sub(lambda m: decimal_words(m.group(0).rstrip(".,")) + (m.group(0)[-1] if m.group(0)[-1] in ".," else ""), t)
    t = t.replace("₹", "rupees ").replace("%", " percent").replace("/-", "")
    t = re.sub(r"(?<=\w)/(?=\w)", " or ", t)
    t = t.replace("#", "").replace("@", " at ")
    return re.sub(r"[ \t]{2,}", " ", t)


# ---------------------------------------------------------------- names and clause labels
def spoken_name(name):
    """'ReAssure 2.0 (Niva Bupa)' -> 'ReAssure two point zero by Niva Bupa'; 'my: Optima Secure' -> 'my Optima Secure'."""
    n = re.sub(r"\bmy:\s*", "my ", name)
    n = re.sub(r"\s*\(([^)]+)\)\s*$", r" by \1", n)
    return normalize(n)


REVIEW_NOTE = re.compile(r"\s*\([^)]*(?:PDF|page|garbled|taken separately)[^)]*\)", re.I)


def spoken_clause(clause):
    """Clause reference as the assistant would say it. Review notes are dropped.
    '6.1 (Excl01)' -> 'section six point one, exclusion zero one'; 'Def. 8' -> 'definition eight';
    '4.1 (i), (ii)' -> 'section four point one'; 'Moratorium Period' -> 'the Moratorium Period clause'."""
    c = REVIEW_NOTE.sub("", clause).strip()
    c = re.sub(r"\s+first thirty days$", "", c)
    out = []
    for part in [p.strip() for p in c.split(";") if p.strip()]:
        code = CODE.search(part)
        code_s = ("exclusion " + digits_words(code.group(2))) if code and code.group(1).lower() == "excl" else None
        part = CODE.sub("", part)
        part = re.sub(r"\(\s*\)", "", part)
        part = re.sub(r"(\s*\((?:[ivx]+|[a-d])\)\s*,?)+", "", part)          # (i), (ii) / (a), (b)
        if part[:1].isdigit():
            part = re.sub(r"\s+(?:[a-d]|[ivx]+)(?:,\s*(?:[a-d]|[ivx]+))*$", "", part)  # 1.1 a, b / 1.1 iii
        part = part.strip(" ,")
        m = re.match(r"^(\d+(?:\.\d+)*)\s*(.*)$", part)
        d = re.match(r"^Def\.\s*(\d+)$", part)
        if d:
            s = "definition " + num_words(int(d.group(1)))
        elif m:
            rest = m.group(2).strip()
            if rest.lower() == "(definitions)":
                s = "definition " + section_words(m.group(1))
            elif rest.startswith("(") and rest.endswith(")"):
                s = "section " + section_words(m.group(1)) + ", the " + rest[1:-1] + " clause"
            else:
                s = "section " + section_words(m.group(1)) + (", " + normalize(rest) if rest else "")
        elif part:
            low = part.lower()
            pm = re.match(r"^Claims, point ([a-z])$", part)
            if low in ("definitions", "note (definitions)"):
                s = "the definitions"
            elif pm:
                s = "point " + pm.group(1) + " of the Claims part"
            elif low.startswith("coverage table:"):
                s = "the coverage table for " + part.split(":", 1)[1].strip().lower()
            elif re.match(r"^[A-Z]-[A-Z]$", part):
                s = "parts " + part[0] + " to " + part[2]
            elif low.startswith(("claims", "what is covered", "coverage table")):
                s = "the " + normalize(part) + " part of the policy"
            else:
                s = "the " + normalize(part) + " clause"
        else:
            s = ""
        if code_s:
            s = (code_s + ", " + s) if s.startswith("parts") else ((s + ", " + code_s) if s else code_s)
        if s:
            out.append(s)
    return " and ".join(out) or "the clause"


FIG = re.compile(r"(?:₹|\bRs\.?)\s*[\d,]+(?:\.\d+)?" + SCALE.replace("(lakhs?|crores?)", "(?:lakhs?|crores?)") + r"(?:/-)?|\d+(?:\.\d+)?\s*%|\d[\d,]*(?:\.\d+)?\s*"
                 r"(?:consecutive\s+|continuous\s+)?(?:months?|days?|hours?|years?|lakhs?)\b", re.I)


def figures(text):
    """Figures in a clause with their spoken form, e.g. ['thirty-six months', 'ten thousand rupees', 'one percent']."""
    seen, out = set(), []
    for m in FIG.finditer(text):
        s = normalize(m.group(0)).strip()
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out
