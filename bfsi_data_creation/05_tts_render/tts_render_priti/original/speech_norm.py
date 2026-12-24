"""Targeted spoken-form normaliser for TTS input (the stored text is never changed; only the string sent to the model).
Fixes cases Drama 3 got wrong in tests: rupee amounts + Indian digit grouping (lakh/crore), implicit multiplication 2(p+10), arrows, code indexing, identifier underscores.
Everything else is left as written (the model already reads + - = x^2, $80, dates, 1,000,000 correctly)."""
import re
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def _lt100(n): return ONES[n] if n < 20 else TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")
def _lt1000(n): return (ONES[n // 100] + " hundred" + (" " + _lt100(n % 100) if n % 100 else "")) if n >= 100 else _lt100(n)
def words_in(n):
    """integer -> English words, Indian system (thousand, lakh, crore)"""
    if n < 1000: return _lt1000(n)
    parts = []
    for div, name in ((10 ** 7, "crore"), (10 ** 5, "lakh"), (1000, "thousand")):
        q, n = divmod(n, div)
        if q: parts.append((words_in(q) if q >= 1000 and name == "crore" else _lt1000(q)) + " " + name)
    if n: parts.append(_lt1000(n))
    return " ".join(parts)
def _digits(s): return " ".join(ONES[int(c)] for c in s)
def _money(num, unit=None):
    """'2,50,000' -> 'two lakh fifty thousand rupees'; '2.50' -> 'two rupees fifty paise'; '2.5','lakh' -> 'two point five lakh rupees'"""
    num = num.replace(",", ""); ip, _, fp = num.partition(".")
    if unit: return (words_in(int(ip or 0)) + ((" point " + _digits(fp)) if fp else "")) + f" {unit} rupees"
    r = int(ip or 0); p = int(fp[:2].ljust(2, "0")) if fp else 0
    return (words_in(r) + (" rupee" if r == 1 and p else " rupees") if (r or not p) else "") + ((" " if r else "") + _lt100(p) + " paise" if p else "")
UNIT = {"lakh": "lakh", "lakhs": "lakh", "lac": "lakh", "lacs": "lakh", "crore": "crore", "crores": "crore", "cr": "crore", "k": "thousand", "thousand": "thousand"}
CUR = re.compile(r"(?:₹|Rs\.?|INR)\s*(\d(?:[\d,]*\d)?(?:\.\d+)?)(?:\s*(lakhs?|lacs?|crores?|cr|k|thousand)\b)?(?:\s*/-)?", re.I)
NOUNS = r"(?:policy|claim|account|a/c|order|reference|ref|invoice|receipt|vehicle|registration|reg|ticket|case|cheque|serial|membership|certificate|flat|house|plot|phone|mobile|contact|roll|file|member|customer|loan|card|pan|aadhaar|id)"
def abbreviations(t):
    t = re.sub(r"(?i)\b(%s)\.?\s+(nos?)\b\.?(?=\s*[:#-]*\s*(?:is|are|[A-Za-z0-9/\-]*\d|\.|,|$))" % NOUNS, lambda m: m.group(1) + (" numbers" if m.group(2).lower() == "nos" else " number"), t)   # "claim no is", "Policy No. 123"
    t = re.sub(r"(?<=[A-Za-z0-9])\s+(?:No|NO)\.(?=\s*[:#-]*\s*[A-Za-z0-9/\-]*\d)", " number", t)                                                                               # "... No. 4B"
    t = re.sub(r"\bNo\.\s+of\b", "Number of", t); t = re.sub(r"(?i)\ba/c\b", "account", t); t = re.sub(r"\bMob\.\s*", "mobile ", t); t = re.sub(r"\bPh\.\s*(?=[\d+])", "phone ", t)
    return t
GREEK = {"alpha": "alpha", "beta": "beta", "gamma": "gamma", "delta": "delta", "epsilon": "epsilon", "varepsilon": "epsilon", "theta": "theta", "lambda": "lambda", "mu": "mu", "nu": "nu", "pi": "pi", "rho": "rho", "sigma": "sigma", "tau": "tau", "phi": "phi", "varphi": "phi", "chi": "chi", "psi": "psi", "omega": "omega", "Delta": "capital delta", "Sigma": "capital sigma", "Omega": "capital omega", "Phi": "capital phi", "Psi": "capital psi", "Gamma": "capital gamma", "Lambda": "capital lambda", "Pi": "capital pi", "hbar": "h bar", "ell": "l", "infty": "infinity", "partial": "partial", "nabla": "nabla"}
SYM = {"times": "times", "cdot": "times", "pm": "plus or minus", "mp": "minus or plus", "leq": "less than or equal to", "le": "less than or equal to", "geq": "greater than or equal to", "ge": "greater than or equal to", "neq": "not equal to", "ne": "not equal to",
       "approx": "approximately", "sim": "similar to", "propto": "proportional to", "to": "to", "rightarrow": "goes to", "Rightarrow": "implies", "leftarrow": "from", "in": "in", "sum": "sum", "prod": "product", "int": "integral", "oint": "contour integral", "dots": "dot dot dot", "ldots": "dot dot dot", "cdots": "dot dot dot",
       "ln": "natural log", "log": "log", "sin": "sine", "cos": "cosine", "tan": "tangent", "exp": "exponential", "lim": "limit", "max": "max", "min": "min", "det": "determinant", "Tr": "trace", "tr": "trace", "dagger": "dagger", "otimes": "tensor", "oplus": "direct sum", "circ": "degrees", "degree": "degrees", "%": "percent", "quad": "", "boxed": "", "qquad": "", "left": "", "right": "", "displaystyle": "", "mathrm": "", "mathbf": "", "mathbb": "", "mathcal": "", "text": "", "operatorname": "", "boldsymbol": "", "bar": "bar", "hat": "hat", "vec": "vector", "tilde": "tilde"}
SUP = {"2": "squared", "3": "cubed", "T": "transpose", "\\dagger": "dagger", "-1": "inverse", "*": "star", "\\prime": "prime", "'": "prime"}
def _grp(t, i):
    """read one {...} group starting at t[i]=='{' -> (inner, index after)"""
    d = 0
    for j in range(i, len(t)):
        d += (t[j] == "{") - (t[j] == "}")
        if d == 0: return t[i + 1:j], j + 1
    return t[i + 1:], len(t)
def latex_to_speech(t):
    """LaTeX-ish math -> spoken English. Only runs when the text contains LaTeX commands or \\( \\) \\[ \\] delimiters."""
    if re.search(r"\\\\[A-Za-z(\[]", t): t = t.replace("\\\\", "\\")                 # doubly escaped JSON text: \\frac, \\( , row break \\\\
    if not re.search(r"\\[A-Za-z(\[)\]]|\$\$|[\^_]\{", t): return t
    t = re.sub(r"\\[()\[\]]|\$\$", " ", t)                                              # math delimiters
    def env(m):                                                                           # \begin{pmatrix} a & b \\ c & d \end{pmatrix}
        body = m.group(2); rows = [r for r in re.split(r"\\\\", body) if r.strip()]; spoken = []
        for k, r in enumerate(rows): spoken.append(f"row {k + 1}: " + ", ".join(c.strip() for c in r.split("&")))
        kind = {"pmatrix": "matrix", "bmatrix": "matrix", "matrix": "matrix", "vmatrix": "determinant", "cases": "cases", "array": "matrix"}.get(m.group(1), "matrix")
        return f" the {kind} with " + "; ".join(spoken) + ", end of {kind} ".replace("{kind}", kind)
    t = re.sub(r"\\begin\{(\w+)\}(?:\{[^}]*\})?(.*?)\\end\{\1\}", env, t, flags=re.S)
    for _ in range(4):                                                                    # nested fractions / roots / text boxes
        t = re.sub(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", lambda m: f" {m.group(1)} over {m.group(2)} ", t)
        t = re.sub(r"\\sqrt\s*\[([^\]]*)\]\s*\{([^{}]*)\}", lambda m: f" the {m.group(1)} root of {m.group(2)} ", t)
        t = re.sub(r"\\sqrt\s*\{([^{}]*)\}", lambda m: f" square root of {m.group(1)} ", t)
        t = re.sub(r"\\sqrt\s*(\w)", r" square root of \1 ", t)
        t = re.sub(r"\\(?:text|mathrm|mathbf|mathbb|mathcal|operatorname|boldsymbol)\s*\{([^{}]*)\}", r" \1 ", t)
    t = re.sub(r"\|([^|<>\n]{1,20}?)\\rangle", r" ket \1 ", t); t = re.sub(r"\\langle\s*([^|<>\n]{1,20}?)\s*\|", r" bra \1 ", t)   # |psi> , <phi|
    t = re.sub(r"\\langle|\\rangle", " ", t)
    t = re.sub(r"\^\s*\{([^{}]*)\}|\^\s*(\\?\w|[*'])", lambda m: " " + (SUP.get((m.group(1) or m.group(2)).strip()) or "to the power " + re.sub(r"(\w)\s*/\s*(\w)", r"\1 over \2", (m.group(1) or m.group(2)).strip())) + " ", t)
    t = re.sub(r"_\s*\{([^{}]*)\}|_\s*(\w)", lambda m: " sub " + (m.group(1) or m.group(2)) + " ", t)
    t = re.sub(r"\\([A-Za-z]+|%)", lambda m: " " + (GREEK[m.group(1)] if m.group(1) in GREEK else SYM[m.group(1)] if m.group(1) in SYM else m.group(1)) + " ", t)
    t = re.sub(r"\\[,;:! ]", " ", t); t = t.replace("\\", " "); t = re.sub(r"[{}]", " ", t)
    return re.sub(r"[ \t]{2,}", " ", t).strip()
SUBS = str.maketrans("₀₁₂₃₄₅₆₇₈₉₊₋", "0123456789+-"); SUPS = {"²": " squared ", "³": " cubed ", "¹": "", "⁰": " to the power 0 ", "⁴": " to the power 4 ", "⁵": " to the power 5 ", "⁶": " to the power 6 ", "⁷": " to the power 7 ", "⁸": " to the power 8 ", "⁹": " to the power 9 ", "⁻¹": " inverse ", "⁻²": " to the power minus 2 ", "⁻³": " to the power minus 3 ", "⁻": " to the power minus "}
UNI = {"≈": " approximately ", "≤": " less than or equal to ", "≥": " greater than or equal to ", "≠": " not equal to ", "±": " plus or minus ", "×": " times ", "÷": " divided by ", "·": " times ", "−": " minus ", "–": "-", "—": ", ", "√": " square root of ", "∞": " infinity ", "∑": " sum of ", "∫": " integral of ", "∮": " contour integral of ", "∂": " partial ", "∇": " nabla ", "Δ": " delta ", "α": " alpha ", "β": " beta ", "γ": " gamma ", "θ": " theta ", "λ": " lambda ", "μ": " mu ", "π": " pi ", "σ": " sigma ", "ω": " omega ", "Ω": " omega ", "φ": " phi ", "ψ": " psi ", "°C": " degrees Celsius", "°F": " degrees Fahrenheit", "°": " degrees ", "∈": " in ", "→": ", so ", "⇒": ", so ", "←": " from "}
TITLES = [(r"\bProf\.", "Professor"), (r"\bDr\.", "Doctor"), (r"\bMr\.", "Mister"), (r"\bMrs\.", "Missus"), (r"\bMs\.", "Miss"), (r"\be\.g\.", "for example"), (r"\bi\.e\.", "that is"), (r"\bvs\.?(?=\s)", "versus"), (r"\betc\.", "etcetera"), (r"\bcf\.", "compare"), (r"\bviz\.", "namely")]
def unicode_pass(t):
    t = re.sub(r"[\u200b\u200c\u200d\u2060\ufeff\u00ad\ufe0f]", "", t).replace("\u2011", "-").replace("\u2010", "-").replace("\u00a0", " ")
    t = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]", "", t)                    # emoji
    for k in ("⁻¹", "⁻²", "⁻³"): t = t.replace(k, SUPS[k])
    t = re.sub(r"(?<=[A-Za-z\)])([₀-₉]+)", lambda m: m.group(1).translate(SUBS), t)           # NH₃ -> NH3
    t = t.translate(SUBS)
    for k, v in SUPS.items(): t = t.replace(k, v)
    for k, v in UNI.items(): t = t.replace(k, v)
    for r, v in TITLES: t = re.sub(r, v, t)
    t = re.sub(r"(?<![\w\\])\$([^$\n]{1,60}?)\$(?!\d)", lambda m: " " + m.group(1) + " " if (re.fullmatch(r"[A-Za-z0-9]{1,3}", m.group(1)) or re.search(r"[\\^_=]", m.group(1))) and not re.search(r"[A-Za-z]{4,}\s+[A-Za-z]{3,}", m.group(1)) else m.group(0), t)   # $x$, $6$, $\\mathbf{S}$ but not money
    return t
ACRO = {"IIIT": "I I I T", "IIIT-H": "I I I T Hyderabad", "MeitY": "May-tee", "MEITY": "May-tee", "DST": "D S T", "NVIDIA": "Nvidia", "TIH": "T I H", "WCAG": "W C A G", "DESC": "descending", "NADH": "N A D H", "TREC": "T R E C", "ABAB": "A B A B", "PRON": "pronoun", "ARIA": "A R I A", "NumPy": "Num Pie", "OAuth": "O Auth", "OAuth2": "O Auth 2", "LLaMA": "Llama", "GHz": "gigahertz", "ShareGPT": "Share G P T", "YoY": "year over year", "SaaS": "Sass", "ReAssure": "Reassure", "iPhone": "iPhone", "iOS": "iOS", "eBay": "eBay", "macOS": "macOS", "iPad": "iPad", "PaaS": "Pass", "IaaS": "I A A S"}   # respellings; extend from the acronym test (acro_test.json)
UNITS = [(r"\bsq\.?[\s-]?ft\b\.?", "square feet"), (r"\bsq\.?[\s-]?m\b\.?", "square meters"), (r"\bsq\.?[\s-]?km\b\.?", "square kilometers"), (r"\bsq\.?[\s-]?yd\b\.?", "square yards")]
CAMEL = re.compile(r"\b(?=[A-Za-z0-9]*[a-z][A-Za-z0-9]*[A-Z])(?=[A-Z]?[a-z]+[A-Z])[A-Za-z][A-Za-z0-9]*\b")
def split_camel(w):
    if w in ACRO: return w
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", w)
def units_acro(t):
    t = CAMEL.sub(lambda m: split_camel(m.group(0)), t)             # ValueError -> Value Error, NullPointerException -> Null Pointer Exception (BharatGen, OpenAI, IndiaAI, GenAI handled below)
    for r, v in UNITS: t = re.sub(r, v, t, flags=re.I)
    for k, v in ACRO.items(): t = re.sub(r"\b%s\b" % re.escape(k), v, t)
    return t
def normalise(t):
    t = latex_to_speech(unicode_pass(t))
    t = units_acro(abbreviations(t))
    t = CUR.sub(lambda m: _money(m.group(1), UNIT.get((m.group(2) or "").lower())), t)
    t = re.sub(r"\b\d{1,2}(?:,\d{2})+,\d{3}\b", lambda m: words_in(int(m.group(0).replace(",", ""))), t)          # 10,00,000 (Indian grouping) without a currency sign
    t = re.sub(r"(?<![A-Za-z\d.])(\d+)\s*\(", r"\1 times (", t)                                                                        # 2(p + 10) -> 2 times (p + 10)
    t = re.sub(r"\s*(?:→|⟶|⇒|=>|->)\s*", ", so ", t)                                                                 # arrows
    t = re.sub(r"\b([A-Za-z_]\w*)\[(\w+)\]", r"\1 index \2", t)                                                       # arr[0] -> arr index 0
    t = re.sub(r"(?<=[A-Za-z0-9])_(?=[A-Za-z0-9])", " ", t)                                                           # my_page -> my page
    return t
if __name__ == "__main__":
    for s in ["The premium is ₹2,50,000 per year.", "Sum insured Rs. 5,00,000/- and cover of ₹1,00,00,000.", "A claim of ₹2.50 and ₹5 lakh, INR 12,345, Rs 2.5 crore.", "Pay 10,00,000 or 1,000,000 or 5,000.",
              "5p − 25 = 2(p + 10).", "I + $80 = 85 → 2I = 5", "print(arr[0]) and my_page", "x^2 + 3x - 4 = 0", "Premium ₹18,450 plus GST"]:
        print(f"{s}\n  -> {normalise(s)}")
