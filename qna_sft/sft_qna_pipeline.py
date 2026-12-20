#!/usr/bin/env python3
"""SFT question-answer text (S3) -> filtered -> spoken-form + emotion tags (gpt-oss) -> Fish Audio Drama 3 audio (stereo + mono) -> output folder / S3.

  python3 sft_qna_pipeline.py --dataset 17B-general_reasoning-long --split train --limit 100 --out s3://bucket/prefix   (or a local folder)

What one finished dialogue folder  <out>/<dataset>/<split>/<id>/  contains
  1_source.json        the ORIGINAL first user message and first assistant message, untouched, including the <think> reasoning
  2_filtered.json      question, answer (cleaned: markdown removed) and the thinking text kept separately; filter result + reasons
  3_normalized.json    spoken question and spoken answer (digits/maths/symbols said in words), checks and status
  4_final_input.json   exactly what the TTS received: [{speaker S1 user / S2 assistant, text with [emotion tags], pause_ms}]
  dialogue.wav         stereo  (user left, assistant right)        dialogue_mono.wav   mono        timeline.json   per-turn text, tags, times, voices
Rows that are filtered out or fail normalisation get 1_source/2_filtered(/3_normalized) and no audio. <out>/<dataset>/<split>/index.jsonl lists EVERY row read with its status; summary.json has the counts and audio hours.
The thinking is never spoken: it is kept in 1_source.json and 2_filtered.json only.
--limit N = number of dialogues WITH AUDIO to produce (rows read are capped by --max-scan). Resumable (re-run the same command)."""
import argparse, json, os, re, sys, time, subprocess, hashlib, random, shutil, threading, csv, glob
import concurrent.futures as cf
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/pylib")
INS = os.environ.get("INS", "/fsx/speech_data/team_folders/dhruv.patil/insurance_gen")      # folder with leadin.py, reassemble.py, voice_registry.jsonl
RENDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "render")      # local copy of the Drama-3 renderer: TAGMODE=exact sends the documented tags as written plus one [accent] bracket per request
os.environ.setdefault("TAGMODE", "exact")      # TAGMODE=legacy gives the old behaviour (DIRECT expansion, accent inside every bracket)
try: import requests
except ImportError: sys.exit("needs the python 'requests' package")
try: from num2words import num2words
except ImportError: sys.exit("needs num2words: pip install --target %s/pylib num2words" % H)
sys.path.insert(0, INS)
from leadin import fix_turn
SRC_ROOT = "s3://bgen-posttraining-team/vijay/sft_scripts/sft_scripts/Data/exp_v1b_V1_ThinkDataNRL/per_dataset"
ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--dataset", default="17B-general_reasoning-long", help="17B-general_reasoning-long | 17B-ortho_tasks-long | 1b_bgen_reasoning-long | 1b_bgen_1b-long (or any folder under --src-root)")
ap.add_argument("--split", default="train"); ap.add_argument("--src-root", default=SRC_ROOT, help="S3 root (default) or a local folder with <dataset>/<split>/raw_clean.jsonl")
ap.add_argument("--out", required=True, help="output: local folder or s3://bucket/prefix"); ap.add_argument("--limit", type=int, default=20, help="dialogues with audio to produce")
ap.add_argument("--sample", choices=["first", "random"], default="random", help="first = read from the start of the file; random = random positions (ranged S3 reads, no full download)"); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--max-scan", type=int, default=0, help="stop after reading this many rows (default 6 x limit)"); ap.add_argument("--max-words", type=int, default=0, help="drop rows with a question or answer longer than this (0 = no limit)")
ap.add_argument("--question-style", choices=["rewrite", "normalize"], default="rewrite", help="rewrite = the question is turned into how a person would ask it aloud; normalize = same words, only spoken form")
ap.add_argument("--answer-style", choices=["rewrite", "normalize"], default="rewrite", help="rewrite = the answer is turned into how an assistant would say it aloud (lists become sentences, formulas read as a person reads them); normalize = only numbers/symbols turned into words"); ap.add_argument("--formula-pieces", action=argparse.BooleanOptionalAction, default=True, help="read each equation as its own piece with silence before and after and a spoken direction (default on)"); ap.add_argument("--gap-mode", choices=["spec", "varied"], default="spec", help="spec = team numbers: non-thinking 0.64 s, thinking 0.64-1.0 s growing with thinking tokens; varied = older wider distribution with long pauses"); ap.add_argument("--render-max-pause", default="1.0", help="renderer: silences inside one Drama-3 output longer than this (s) are shortened (was 0.18 for BFSI, which removed every natural pause)")
ap.add_argument("--render-keep-pause", default="0.7", help="renderer: length (s) such a long silence is shortened to")
ap.add_argument("--sentence-pauses", action=argparse.BooleanOptionalAction, default=True, help="split the answer into pieces of 1-3 sentences with natural pauses between them (0.3-0.9 s, longer before a new step)")
ap.add_argument("--gap-nonthink-ms", type=int, default=640); ap.add_argument("--gap-think-max-ms", type=int, default=1000); ap.add_argument("--short-cues", action=argparse.BooleanOptionalAction, default=True, help="very long thinking rows get a one to three word spoken cue (Hmm. / Let me think.)"); ap.add_argument("--think-fillers", action=argparse.BooleanOptionalAction, default=False, help="umm / so / well inserted inside long answers at step starts"); ap.add_argument("--min-answer-words", type=int, default=0, help="skip rows whose answer is shorter than this (default 0 = keep all)"); ap.add_argument("--formulas-only", action="store_true", help="keep only rows whose question or answer contains digits or math symbols")
ap.add_argument("--density", choices=["start", "change", "every"], default="change", help="emotion tags in the answer: first sentence only / at tone shifts (default) / every sentence")
ap.add_argument("--llm-url", default="http://localhost:8000/v1/chat/completions", help="one URL, or several separated by commas (requests are spread over them)"); ap.add_argument("--llm-url-file", default="", help="file with server URLs (one per line or comma separated, # comments); re-read every minute, so servers can be added or removed while the job runs"); ap.add_argument("--rows-per-server", type=int, default=350, help="with --llm-url-file and --no-audio: rows kept in flight per server (summed over all shards), so parallelism follows the number of servers"); ap.add_argument("--shard", default="0/1", help="K/N: this process handles source rows with row number %% N == K (run N processes K=0..N-1 into the same --out; each writes index.pKofN.jsonl)"); ap.add_argument("--llm-model", default="openai/gpt-oss-120b"); ap.add_argument("--llm-workers", type=int, default=32)
ap.add_argument("--servers", default="url:http://127.0.0.1:8023", help="Drama 3 servers for dialogues_to_audio.py, e.g. url:http://h:8191,http://h:8192"); ap.add_argument("--python", default="", help="python with numpy/soundfile/scipy/requests for the renderer")
ap.add_argument("--pools", default=H + "/voice_pools_persona.env", help="voice pools: AGENT_* = teacher voices (Svarah, age 30+), CUST_* = student voices (Svarah, age 18-30); voice_pools.env = the older pools without age"); ap.add_argument("--workers", type=int, default=16, help="renderer threads per server"); ap.add_argument("--batch", type=int, default=100, help="dialogues per text->audio->upload batch")
ap.add_argument("--work", default="/nvme/sft_qna_work"); ap.add_argument("--no-audio", action="store_true", help="text stages only"); ap.add_argument("--keep-local", action="store_true")
a = ap.parse_args()
PY = a.python or next((p for p in ("/nvme/dhruv.patil_text_data/venv/bin/python", sys.executable) if os.path.exists(p)), sys.executable)
OUT_S3 = a.out.startswith("s3://"); REL = f"{a.dataset}/{a.split}"; LOC = (f"{a.work}/{REL.replace('/', '_')}" if OUT_S3 else f"{a.out.rstrip('/')}/{REL}"); os.makedirs(LOC, exist_ok=True)
S3DST = f"{a.out.rstrip('/')}/{REL}" if OUT_S3 else ""
def sh(c, **k): return subprocess.run(c, shell=isinstance(c, str), capture_output=True, text=True, **k)
# ---------------------------------------------------------------- text cleaning (same rules as the Part1 pipeline, think removed)
def clean(t, assistant=False):
    if assistant:
        t = re.sub(r"<think>.*?</think>", "", t, flags=re.S)
        if "<think>" in t: return None
    t = re.sub(r"^[ \t]*([-*_=][ \t]*){3,}$|^[ \t]*\|?([ \t]*:?-{2,}:?[ \t]*\|)+[ \t]*(:?-{2,}:?)?[ \t]*$", "", t, flags=re.M)   # markdown rules (---, ***, ===) and table separator rows: never spoken
    t = re.sub(r"^\s*```[\w+-]*\s*$", "", t, flags=re.M); t = re.sub(r"\*\*|__(?=\w)|(?<=\w)__|^\s{0,3}#{1,6}\s+|^\s*>\s+", "", t, flags=re.M)
    t = re.sub(r"(?<![\w*])\*(?=\S)([^*\n]{1,80}?)(?<=\S)\*(?![\w*])", r"\1", t); t = re.sub(r"`([^`\n]*)`", r"\1", t).replace("`", "")
    t = re.sub(r"^\s*(\d+[.)]|[-•*])\s+", "", t, flags=re.M); return re.sub(r"\s+", " ", t).strip()
LABEL = re.compile(r"(?:(?<=^)|(?<=[.!?:]\s)|(?<=\n))\s*(?:\*\*)?(explanation|reasoning|rationale|solution|working|calculation|details?|analysis|breakdown|steps?)(?:\*\*)?\s*:\s*", re.I)
ANS_LABEL = re.compile(r"(?:(?<=^)|(?<=[.!?]\s))(?:\*\*)?(?:final answer|answer)(?:\*\*)?\s*:\s*", re.I)
NOTE_LABEL = re.compile(r"(?:(?<=^)|(?<=[.!?]\s))(?:\*\*)?notes?(?:\*\*)?\s*:\s*", re.I)
def drop_labels(t):
    """section labels such as 'Explanation:' are headings, not speech: remove them; 'Answer:' becomes 'The answer is', 'Note:' becomes 'Note that'"""
    t = ANS_LABEL.sub("The answer is ", t); t = NOTE_LABEL.sub("Note that ", t); t = LABEL.sub(lambda m: "", t)
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), t).strip()
def english(t):
    l = sum(c.isalpha() for c in t); n = sum(c.isascii() and c.isalpha() for c in t); return l >= 8 and n / max(l, 1) > 0.97
CODE = re.compile(r"\bdef \w+\(|\bimport \w+|#include|\bfunction\s*\w*\(|console\.log|\bpublic (static|class)|=>|\bSELECT\b.*\bFROM\b|<\/?\w+>|\w+\(\)\s*\{|\bfrom \w+ import\b|\bclass \w+[:(]")
# ---------------------------------------------------------------- gpt-oss
def _parse_urls(t): return [u.strip() for u in re.split(r"[,\s]+", re.sub(r"#[^\n]*", "", t)) if u.strip()]
LLM_URLS = _parse_urls(open(a.llm_url_file).read()) if a.llm_url_file else _parse_urls(a.llm_url)   # current server list
_URL_RNG = random.Random(); _URL_LOAD = {u: 0 for u in LLM_URLS}; _URL_DOWN = {}; _URL_LOCK = threading.Lock(); _URL_T = [time.time()]
def _refresh_urls():
    """with --llm-url-file: re-read the server list every 60 s (new servers start getting requests, removed ones stop)"""
    global LLM_URLS
    if not a.llm_url_file or time.time() - _URL_T[0] < 60: return
    _URL_T[0] = time.time()
    try: new = _parse_urls(open(a.llm_url_file).read())
    except Exception: return
    if new and new != LLM_URLS:
        print(f"[servers] {len(LLM_URLS)} -> {len(new)} URLs", flush=True)
        for u in new: _URL_LOAD.setdefault(u, 0)
        LLM_URLS = new
def _pick_url():
    """the server with the fewest requests in flight from this process (ties: random); a server that refused a connection is skipped for 60 s"""
    with _URL_LOCK:
        _refresh_urls(); now = time.time(); c = [u for u in LLM_URLS if _URL_DOWN.get(u, 0) < now] or LLM_URLS
        m = min(_URL_LOAD[u] for u in c); u = _URL_RNG.choice([k for k in c if _URL_LOAD[k] == m]); _URL_LOAD[u] += 1; return u
def llm(system, user, mt=2500):
    for t in range(4):
        try:
            u = _pick_url()
            try: r = requests.post(u, json=dict(model=a.llm_model, messages=[{"role": "system", "content": system}, {"role": "user", "content": user}], reasoning_effort="low", max_tokens=mt, temperature=0.0), timeout=180).json()
            finally:
                with _URL_LOCK: _URL_LOAD[u] -= 1
            c = r["choices"][0]["message"]["content"]
            if c: return c.strip()
        except requests.exceptions.ConnectionError:
            with _URL_LOCK: _URL_DOWN[u] = time.time() + 60
            time.sleep(2)
        except Exception: time.sleep(2)
    return None
NORM_SYS = ("You prepare text to be read aloud by a text-to-speech voice. Rewrite the given text exactly as a clear human would SAY it. "
"Rules: write every number, amount, date, percentage, unit, fraction, symbol and formula in plain spoken English words (no digits, no symbols). "
"Math: a fraction a/b or \\frac{a}{b} -> 'a over b' (or 'one half', 'three quarters' for simple ones); \\sqrt{x} -> 'the square root of x'; x^2 -> 'x squared'; x^3 -> 'x cubed'; x^n -> 'x to the power n'; degrees -> 'degrees' ('forty five degrees', 'degrees Celsius'); = -> 'equals'; x -> times; / between numbers in a division -> 'divided by'; <= -> 'less than or equal to'; Greek letters by name; integral, sum, limit etc spoken naturally; read subscripts like 'x sub one'. "
"Currency: $1,500 -> 'one thousand five hundred dollars'; 20% -> 'twenty percent'; units expanded (kg -> kilograms, m/s -> meters per second). "
"Identifiers and code: read names naturally, say punctuation only when it matters. "
"Never say 'open parenthesis', 'close parenthesis', 'open bracket', 'close bracket' or 'left/right parenthesis': a grouped expression is read the way people do, with 'the quantity' ('n times the quantity n plus one', 'fifty six divided by the quantity seven minus three, plus nine') or simply in natural order. Dots between terms ('1 + 2 + ... + n', '\\dots') are 'and so on up to' ('one plus two and so on up to n'); never say 'dot dot dot'. "
"Read times naturally (9:30 -> nine thirty, 9:00 -> nine o'clock), IP addresses digit by digit with the word dot, snake_case or camelCase names as separate plain words with no underscores. Remove all LaTeX and markdown markup. Use only plain ASCII letters and basic punctuation (no special dashes or quotes). Keep wording that needs no change EXACTLY as is. Never add, drop, explain or summarize anything. Output ONLY the rewritten text.")
BADC = re.compile(r"[\d%$₹&@#*_/\\<>=+^~|{}°²³×÷≈≤≥]|[^\x00-\x7f]"); NUM = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
def _plain(s): return re.sub(r"[^a-z ]", " ", s.lower().replace("-", " "))
def forms(tok):
    t = tok.replace(",", ""); out = set(); dig = "zero one two three four five six seven eight nine".split()
    try:
        if "." in t:
            x, y = t.split("."); out.add(num2words(int(x or 0)) + " point " + " ".join(dig[int(c)] for c in y)); out.add(num2words(int(x or 0)) + " point " + num2words(int(y)))
        else:
            v = int(t); out.add(num2words(v)); out.add(" ".join(dig[int(c)] for c in t)); out.add(num2words(v, to="ordinal"))
            if 1000 <= v <= 2999:
                out.add(num2words(v // 100) + " " + num2words(v % 100)); out.add(num2words(v, to="year")); out.add(num2words(v // 100) + " hundred " + num2words(v % 100))
                if v % 100 < 10: out.add(num2words(v // 100) + " oh " + num2words(v % 100))
            if v >= 100 and v % 100 == 0: out.add(num2words(v // 100) + " hundred")
            if v < 100 and len(t) == 2: out.add(num2words(int(t[0])) + " " + num2words(int(t[1])))
    except Exception: pass
    return {" ".join(_plain(x.replace(" and ", " ")).split()) for x in out}
SPOKEN_SYM = re.compile(r"(?i)\b(open|close|left|right) (parenthes[ie]s|brackets?|braces?)\b|\bdot dot\b|\bellipsis\b")
def scrub(t):
    """last resort after retries: brackets and dots are never read aloud"""
    t = re.sub(r"(?i)\b(open|left) (parenthes[ie]s|brackets?|braces?)\s*", "the quantity ", t); t = re.sub(r"(?i)\s*\b(close|right) (parenthes[ie]s|brackets?|braces?)\b", ",", t)
    t = re.sub(r"(?i)\bdot dot(?: dot)?\b", "and so on", t); return re.sub(r"\s+", " ", re.sub(r",\s*([,.?!])", r"\1", t)).strip()
def check(orig, new):
    e = []
    if SPOKEN_SYM.search(new): e.append("do not say parenthesis, bracket or 'dot dot dot': use 'the quantity' for groups and 'and so on up to' for dots")
    if BADC.search(new): e.append("output still contains digits, symbols or non-ASCII characters: " + repr(BADC.findall(new)[:6]))
    n = " " + " ".join(_plain(new.replace(" and ", " ")).split()) + " "
    o2 = re.sub(r"\b\d{1,2}:\d{2}(?::\d{2})?\b|\b\d+(?:\.\d+){2,}\b|\b0\d+\b", "", orig)
    for tok in NUM.findall(o2):
        if re.fullmatch(r"0+", tok) or tok in ("0.5", "0.25", "0.75"): continue
        if not any(" " + f + " " in n for f in forms(tok)): e.append(f"number {tok} is not spoken as words")
    if len(new.split()) < 0.5 * len(orig.split()): e.append("output is much shorter than the input; do not drop content")
    return e[:6]
def sentences(t): return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"(])", t.strip()) if s]
ABBR = re.compile(r"(?:\b(?:Dr|Mr|Mrs|Ms|Prof|St|vs|etc|e\.g|i\.e|No)\.)$")
def sent2(t):
    out = []
    for s in sentences(t):
        if out and ABBR.search(out[-1]): out[-1] += " " + s
        else: out.append(s)
    return out
def segs(t, mx=110):
    out = []; cur = []; n = 0
    for s in sent2(t):
        w = len(s.split())
        if cur and n + w > mx: out.append(" ".join(cur)); cur = []; n = 0
        cur.append(s); n += w
    if cur: out.append(" ".join(cur))
    return out
SIMPLE = {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": ", ", "‑": "-", "‐": "-", " ": " "}
def asc(t):
    for x, y in SIMPLE.items(): t = t.replace(x, y)
    return t
def norm_seg(seg):
    seg = asc(seg)
    if not BADC.search(seg): return seg, "clean", []
    msg = seg; best = None
    for t in range(3):
        o = llm(NORM_SYS, msg)
        if not o: continue
        o = asc(o); e = check(seg, o)
        if not e: return o, "llm", []
        best = (o, e); msg = seg + "\n\n[Previous attempt had problems: " + "; ".join(e) + ". Fix them and output only the corrected text.]"
    return (best[0] if best else seg), "failed", (best[1] if best else ["no output"])
def normalize(text):
    outs = []; st = "clean"; errs = []
    for s in segs(text):
        o, k, e = norm_seg(s); outs.append(o); errs += e
        if k == "failed": st = "failed"
        elif k == "llm" and st == "clean": st = "llm"
    return re.sub(r"\s+", " ", " ".join(outs)).strip(), st, errs
_ADDR = {"M": "Sir", "F": "Ma'am"}
OPEN_DIRECT = ["start directly with the question itself (no greeting, no filler)"] * 9
OPEN_FILLER = ["start with 'So,'", "start with 'Okay so,'", "start with 'Hmm,'", "start with 'Um,'", "start with 'Okay,'", "start with 'Uh,'", "start with 'Well,'"]
OPEN_ASK = ["start with 'Quick question,'", "start with 'I was wondering,'", "start with 'Just wondering,'", "start with 'Sorry,'"]
OPEN_ADDR = ["start with '{A},' as a short respectful address, then the question", "start with 'Excuse me {A},'", "start with 'Sorry {A},'", "start with '{A}, quick question,'"]
FORMS_CONCEPT = ["ask it as a 'why' or 'how come' question", "ask it as 'is it true that ...?' or 'does that mean ...?'", "ask it as 'what happens if ...?' or 'how would ...?'", "ask it as 'could you explain why ...?'", "ask it as 'but why ...?'", "ask it as 'can you walk me through ...?'"]
FORMS_TASK = ["ask it as 'could you ...?' or 'can you help me ...?'", "ask it as 'how do I ...?' or 'how would I ...?'", "ask it as 'can you walk me through ...?'", "ask it as 'could you maybe ...?'"]
FORMS_NUM = ["ask it directly, 'how many ...?' or 'what is ...?'", "ask it as 'can you help me find ...?'", "ask it as 'could you work out ...?'", "ask it as 'how do I find ...?'"]
TASKV = re.compile(r"(?i)^\s*(\[task instruction\]|rewrite|calculate|compute|find|determine|solve|write|translate|summar|convert|evaluate|show|prove|draft|compose|list|generate|create|simplify|factor|expand|compare|describe|explain|derive|plot|sketch)")
NUMQ = re.compile(r"(?i)\bhow (many|much)\b|\bwhat is the (value|sum|product|total|area|volume|speed|number)\b|\bcalculate\b|\bsolve\b|\bfind\b|\bcompute\b|\bdetermine\b")
def pick_open(rid, teacher_gender="F", qtext=""):
    """opening style for the spoken question: weights spread over ~55 options; 'Sir' / 'Ma'am' follows the teacher voice; about 1 in 4 starts with no filler at all"""
    r = random.Random(int(hashlib.md5(("op" + rid).encode()).hexdigest(), 16)); grp = r.choices([OPEN_DIRECT, OPEN_FILLER, OPEN_ASK, OPEN_ADDR], [40, 28, 20, 12])[0]
    op = r.choice(grp).replace("{A}", _ADDR.get(teacher_gender, "Sir")); fam = FORMS_NUM if NUMQ.search(qtext) else FORMS_TASK if TASKV.search(qtext) or "[Task instruction]" in qtext else FORMS_CONCEPT; keepw = re.match(r"(?i)\s*(\[task instruction\]\s*)?(what|which|who|when|where|how|is|are|does|do|can)\b", qtext or "")      # the original already asks with its own question word: keep it, only make it spoken
    return op + ("; " + r.choice(fam) if r.random() < 0.85 and not keepw else "; keep the original question word and meaning")
RW = ("You turn a written question or task into what an inquisitive STUDENT would SAY out loud when asking their teacher, as a natural spoken question: curious, a little unsure, wanting to really understand, polite. Never use stock phrases such as 'I have a doubt' or 'one question' unless the style note asks for them. "
"Rules: 1) Keep EVERY fact, number, name, option, condition and constraint of the original; add no new facts and never answer it. "
"2) Sound like a person talking: first person, contractions, short sentences, a natural opening (vary it as the style note says), and it must end by actually asking (a question or a clear request like 'can you help me with this?'). "
"3) Write ALL numbers, amounts, symbols, units, percentages, math and formulas as spoken English words (no digits, no symbols, ASCII letters and basic punctuation only; say 'x squared', 'over', 'square root of', 'degrees', 'equals' etc). "
"Never say 'open parenthesis', 'close parenthesis', 'open bracket', 'close bracket' or 'left/right parenthesis': a grouped expression is read the way people do, with 'the quantity' ('n times the quantity n plus one', 'fifty six divided by the quantity seven minus three, plus nine') or simply in natural order. Dots between terms ('1 + 2 + ... + n', '\\dots') are 'and so on up to' ('one plus two and so on up to n'); never say 'dot dot dot'. "
"4) For multiple-choice questions read the options out as 'option A, ...'. For code or data, describe it in words briefly without reading symbols. "
"5) If the input starts with [Task instruction], that is what the person wants done with the text that follows it ([Text]); say the request first in your own spoken words (keep every constraint of it) and then give the text, so the spoken question is complete. 6) It must sound INQUIRING: real curiosity or confusion, in question form (why, how, what, is, does, can) so the voice rises at the end; never a flat statement, never a bare command such as 'Calculate ...', and never begin with 'Actually' or 'Wait'. The style note says how to open and how to phrase the ask, but NEVER change what is being asked: an instruction (rewrite, calculate, find, show) must still ask for exactly that action, and a 'how many' stays a 'how many'; do not turn a task into a 'why' question. 6b) For a short plain question, make it ONE direct question: after the short opener, the question itself starts straight away (what, how, why, could you, is it, does ...). No setup or statement sentence before the question, no 'I'll read you ...', no 'can I ask something?' followed by a second question; put the given facts inside the question ('how many flowers does a bee visit in a day if it visits twenty a minute?'). For multiple choice, ask the question and then read the options as 'the options are: option A, ..., option B, ...' keeping every option and its letter. 7) Keep it about the same length as the original (at most 1.6 times longer). Output ONLY the spoken question.")
SIGN = re.compile(r"(?s)(?:(?<=[.!?\n])|^)\s*(?i:best regards|kind regards|warm regards|regards|sincerely(?: yours)?|yours (?:sincerely|truly|faithfully)|best wishes|warm wishes|cheers|respectfully|thanks(?: a lot| so much)?|thank you|best)\s*[,.!\n]\s*(?:[-\u2013\u2014]\s*)?(?:(?:Dr|Mr|Mrs|Ms|Prof)\.?\s+)?[A-Z][\w.'-]*(?:\s+[A-Z][\w.'-]*){0,3}\s*[.!]?\s*$")
def strip_signoff(t): return SIGN.sub("", t or "").rstrip()
PASTE_MODES = ["the student does NOT read the pasted text out; they put the content and the request together as ONE direct question in their own words (for example 'how would I rewrite a message telling a colleague that ... so it sounds friendlier?'), keeping every fact and constraint; never say 'I'll read you' or 'here is the message'"]
PASTE_RULE = " For this pasted-text task: {m}. Never speak a sign-off line (best regards, thanks, sincerely) or the writer's name or title, and do not mention any person's name from the text as if it were the student's own. "
# ---- fillers sampled per row from the rubric (rubric_gaps_fillers.md); the LLM only fills the slots, the checker stops over-generation
FILL_COUNT = re.compile(r"(?i)\b(uh|u+m+|you know|you see|i mean|basically|actually|kind of|sort of|i think|let me see)\b")
def nfill(t): return len(FILL_COUNT.findall(t or ""))
T_TYPES = [("fp", 40), ("conn", 25), ("inter", 10), ("indian", 5), ("hedge", 10), ("check", 7), ("rep", 3)]
S_TYPES = [("fp", 45), ("hedge", 20), ("reform", 15), ("tag", 10), ("like", 5)]
def _slot(r, typ, teacher):
    if typ == "fp":
        w = r.choices(["uh", "um"], [70, 30] if teacher else [45, 55])[0]; pos = r.choices(["at the start of a sentence", "right before a number, result or technical word", "after a connector word like 'so,'"], [60, 25, 15])[0]
        return f"'{w}' {pos}", True
    if typ == "conn": return f"'{r.choice(['so', 'okay so', 'now', 'well'])}' at the start of a sentence", False
    if typ == "inter": return f"'{r.choices(['you know', 'you see', 'I mean'], [60, 15, 25])[0]}' in the middle of an explanation", True
    if typ == "indian": return f"'{r.choices(['basically', 'actually'], [70, 30])[0]}' at the start of an explaining sentence (not the first sentence)", True
    if typ == "hedge": return (f"'{r.choice(['I think', 'kind of', 'sort of'])}' on an explanation (never on a number, a result or the final answer)" if teacher else f"'{r.choice(['I think', 'kind of'])}' about the student's own understanding (for example 'I'm kind of confused about') without adding any new idea"), True
    if typ == "check": return "'let me see' just before a calculation", True
    if typ == "rep": return "one natural repeated word before a hard word, like 'the, the' or 'it's, it's'", False
    if typ == "reform": return "'I mean' to restate the ask a little differently", True
    if typ == "tag": return "', right?' at the very end, as a check", False
    if typ == "like": return "'like' once in the middle as a casual filler word, without adding any new idea", False
def plan_fillers(rid, nwords, tok, teacher):
    r = random.Random(int(hashlib.md5(("fl2" + ("T" if teacher else "S") + rid).encode()).hexdigest(), 16))
    if teacher:
        lo, hi, cap = (0.5, 1.0, 2) if tok < 40 else (1.0, 2.0, 3) if tok < 350 else (2.0, 3.0, 4) if tok < 1000 else (3.0, 4.0, 6)
        n = min(cap, int(round(r.uniform(lo, hi) * nwords / 100.0)))
        if n == 0 and nwords >= 40 and r.random() < 0.6: n = 1
        types = [t for t in r.choices([x for x, _ in T_TYPES], [w for _, w in T_TYPES], k=n * 2) if t != "rep" or tok >= 1000][:n]
    else:
        n = (1 if r.random() < 0.4 else 0) if nwords < 12 else (1 if r.random() < 0.7 else 0) if nwords < 30 else r.choice([1, 2]) if nwords < 60 else r.choice([1, 2, 3])
        types = r.choices([x for x, _ in S_TYPES], [w for _, w in S_TYPES], k=n)
    return [_slot(r, t, teacher) for t in types]
def fill_note(slots): return ("Insert exactly these spoken fillers, naturally, each once, and no other fillers or hesitations; a filler goes between words and never replaces one (keep every a, an, the); a filler never adds a new idea, fact or guess: " + "; ".join(x for x, _ in slots) + ". Never put a filler inside a formula, between a number and its unit, or as the last word; never put a filler right before a number or before 'please', and never two hesitations in a row.") if slots else "Do not add any fillers (uh, um, you know)."
FILLNUM = r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|half|a hundred|a thousand)"
FPW = r"(?:uh+|u+m+|er+)"
def filler_pos_err(t):
    """filler placement rules: one hesitation at most at the start, none right before 'please' or a number"""
    e = []
    if re.search(r"(?i)^\W*(?:\w+\W+){0,3}?" + FPW + r"\W+(?:(?:so|well|okay)\W+)?" + FPW + r"\b", t): e.append("only one hesitation (uh or um) at the start, not two")
    if re.search(r"(?i)\b" + FPW + r"\W+please\b", t): e.append("no filler right before 'please'")
    if re.search(r"(?i)\b" + FPW + r"\W+" + FILLNUM + r"\b", t): e.append("never put a filler right before a number; put it at the start of a clause instead")
    return e
def fix_filler_pos(t):
    """last-resort cleanup in code when the model still breaks the placement rules"""
    t = re.sub(r"(?i)^(\W*(?:\w+\W+){0,3}?" + FPW + r"\W+(?:(?:so|well|okay)\W+)?)" + FPW + r"\W+", r"\1", t)
    t = re.sub(r"(?i),?\s*\b" + FPW + r",?\s+(please\b)", r" \1", t)
    t = re.sub(r"(?i)(\w),?\s+\b" + FPW + r",?\s+(" + FILLNUM + r"\b)", r"\1 \2", t)
    t = re.sub(r"\s+([,?.!])", r"\1", re.sub(r"\s+", " ", t)).strip()
    t = re.sub(r"(?i)\?\s*please\?$", ", please?", t)
    return re.sub(r"(?i)^(uh+|um+|so|okay|well|okay so),?\s+(is|are|what|why|how|which|who|when|where|can|could|do|does|did|in|the|if|for|would|should|will)\b", lambda m: m.group(1).capitalize() + ", " + m.group(2).lower(), t)
ORD = {"1": "first", "2": "second", "3": "third"}
def idspeak(t):
    """names that mix letters and digits (TP53, CASP9, CO2, 3D, 5th) are spoken before the LLM sees them, so the number check does not drop the row"""
    def w(d): return num2words(int(d)).replace("-", " ") if len(d) <= 4 and not (len(d) > 1 and d[0] == "0") else " ".join(num2words(int(c)) for c in d)
    def one(m):
        x = m.group(0)
        if re.fullmatch(r"\d+(st|nd|rd|th)", x, re.I): return num2words(int(re.match(r"\d+", x).group(0)), to="ordinal")
        if re.fullmatch(r"\d+(?:[a-z]{1,3})", x) : return x            # 5kg, 10mg, 3s: units, left to the LLM
        return " ".join(w(p) if p.isdigit() else p for p in re.findall(r"\d+|[A-Za-z]+", x))
    return re.sub(r"\b(?=[A-Za-z0-9]*[A-Za-z])(?=[A-Za-z0-9]*\d)[A-Za-z0-9]+\b", one, t)
def looping(t):
    w = re.findall(r"[a-z']+", t.lower()); g = [" ".join(w[i:i + 4]) for i in range(len(w) - 3)]
    return any(g.count(x) >= 3 for x in set(g))
def top_up(text, slots, rid):
    """the answer came back with fewer fillers than planned (often a fallback part): add the missing ones as 'uh,' / 'um,' at sentence starts that begin a step, spread out"""
    miss = sum(1 for _, c in slots if c) - nfill(text)
    if miss <= 0: return text
    r = random.Random(int(hashlib.md5(("tu" + rid).encode()).hexdigest(), 16)); ss = re.split(r"(?<=[.!?])\s+", text)
    cand = [i for i, x in enumerate(ss) if i > 0 and len(x.split()) >= 6 and not FILL_COUNT.match(x) and not x.startswith("[")]; r.shuffle(cand); pick = []
    for i in cand:
        if all(abs(i - j) >= 2 for j in pick): pick.append(i)
        if len(pick) == miss: break
    for i in pick:
        x = ss[i]; f = r.choices(["Uh,", "Um,"], [70, 30])[0]; ss[i] = f + " " + ((x[0].lower() + x[1:]) if x[:2] != "I " and not x[:2].isupper() else x)
    return " ".join(ss)
def fill_err(orig, out, slots):
    want = sum(1 for _, c in slots if c); got = nfill(out) - nfill(orig)
    if got < (want + 1) // 2: return ["the requested fillers are missing: " + "; ".join(x for x, _ in slots)]
    if got > want + 1: return [f"too many fillers ({got}); use only the requested ones"]
    return []
# ---- multiple choice: the stem and each option are rephrased in separate calls and joined in code, so no option can be dropped, repeated or mixed up
OPT_START = re.compile(r"(?:(?<=\n)|(?<=[?.:!)]))[ \t]*\(?A[):.]\s+")
OPT_CLEAN = re.compile(r"(?:^|(?<=[.?!:;]))\s*Option ([A-J]),\s+")
def split_mcq(q):
    m = OPT_START.search(q or "")
    if not m:                                                         # options already cleaned into 'Option A, text. Option B, text.'
        ms = list(OPT_CLEAN.finditer(q or ""))
        if len(ms) < 2 or ms[0].group(1) != "A": return None
        letters = [x.group(1) for x in ms]
        if letters != [chr(65 + i) for i in range(len(ms))]: return None
        stem = q[:ms[0].start()].strip(); opts = [(x.group(1), q[x.end():(ms[k + 1].start() if k + 1 < len(ms) else len(q))].strip().rstrip(".")) for k, x in enumerate(ms)]
        return (stem, opts) if stem and all(t for _, t in opts) else None
    stem, rest = q[:m.start()].strip(), q[m.start():]
    parts = re.split(r"(?:^|\n|(?<=[.;]))[ \t]*\(?([A-J])[):.]\s+", rest)
    opts = [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]
    if len(opts) < 2 or [l for l, _ in opts] != [chr(65 + i) for i in range(len(opts))] or not stem or any(not t for _, t in opts): return None
    return stem, opts
OPTSYS = ("You turn one option of a multiple-choice question into how a student would read it out loud. Keep its exact meaning and every fact, name and number; do not add, explain or judge it. "
"Write ALL numbers, symbols, units and formulas as spoken English words (no digits, no symbols, ASCII letters and basic punctuation only); say acronyms as people do. Output ONLY the spoken option, no letter, no quotes.")
def rewrite_opt(t):
    t = idspeak(asc(t)); msg = t
    for _ in range(3):
        o = llm(OPTSYS, msg, 600)
        if not o: continue
        o = asc(re.sub(r"\s+", " ", o)).strip().rstrip(".;"); e = check(t, o)
        if len(o.split()) > 2 * len(t.split()) + 8: e.append("too long; just read the option")
        if not e: return o, True
        msg = t + "\n\n[Previous attempt problems: " + "; ".join(e) + ". Fix them; output only the spoken option.]"
    o, k, _ = norm_seg(t); return o.rstrip(".;"), k != "failed"
def join_options(stem_spoken, opts_spoken, rid):
    r = random.Random(int(hashlib.md5(("oj" + rid).encode()).hexdigest(), 16)); items = [f"option {l}, {t}" for l, t in opts_spoken]
    if r.random() < 0.5: tail = "The options are: " + "; ".join(items) + "."
    else: tail = "Is it " + "; ".join(items[:-1]) + "; or " + items[-1] + "?"
    return stem_spoken.rstrip() + " " + tail
ANS_LETTER = re.compile(r"(?i)(?:answer|choice|option)\W{0,8}(?:is\W{0,6})?\(?([A-J])(?![A-Za-z])|\\boxed\{\s*([A-J])\s*\}")
def answer_letter(ans):
    m = ANS_LETTER.findall(ans or "")
    return (m[-1][0] or m[-1][1]).upper() if m else None
def words(t): return {w for w in re.findall(r"[a-z]{4,}", t.lower())}
# ---- quality fixes (2026-12-19)
HAS_OPTS = re.compile(r"(?i)\boptions?\b|\bchoices?\b|(?:^|[\s(])[A-E][).:]\s")
def invented_options(orig, out):
    """the rewrite turned a plain request into a multiple-choice question ('the options are: option A ...')"""
    return bool(re.search(r"(?i)\boption [A-E]\b", out)) and not HAS_OPTS.search(orig)
def packed_examples(raw_q):
    """several solved examples packed into one prompt (few-shot dumps): no single real question to speak"""
    return len(re.findall(r"(?i)\boptions\s*:", raw_q)) >= 2 or (len(re.findall(r"(?i)(?:^|\n|\s)(?:question|q)\s*:", raw_q)) >= 2 and len(re.findall(r"(?i)(?:^|\n|\s)(?:answer|a)\s*:", raw_q)) >= 1)
CHECKIN = r"(?:does (?:that|this|it) (?:all )?make sense|(?:that )?makes? sense|is (?:that|this) clear|got it|are you with me|does (?:that|this) help|you with me)\?"
def drop_mid_checkins(t):
    """'Does that make sense?' only as the very last sentence: in the middle the teacher would wait for an answer that never comes"""
    return re.sub(r"(?i)(^|(?<=[.!?]))\s*" + CHECKIN + r"\s+(?=\S)", lambda m: m.group(1) + " ", t).strip()
FPAT = r"(?:uh+|u+m+|er+)"
def fix_dropped_article(orig, out):
    """a filler must sit between words, not replace one: 'are you um official' -> 'are you, um, an official' when the original says 'an official'"""
    def f(m):
        w = m.group(3); am = re.search(r"(?i)\b(a|an|the)\s+" + re.escape(w) + r"\b", orig)
        if not am or re.search(r"(?i)\b(a|an|the),?\s+(?:" + FPAT + r",?\s+)?" + re.escape(w) + r"\b", out): return m.group(0)
        return f"{m.group(1)}, {m.group(2)}, {am.group(1).lower()} {w}"
    return re.sub(r"(?i)\b(are you|is it|is this|is that|was it|is there|it's|it is|that's|this is|there's|you are|was|is)\s+(" + FPAT + r"),?\s+([a-z]+)\b", f, out)
def rewrite_q(q, k, slots=()):
    q = idspeak(q)
    simple = len(q.split()) <= 40 and not re.search(r"(?i)\boption|\[task instruction\]|\bA\)|\bB\)|\n", q)      # only short plain questions must be a single direct question
    pasted = "[Task instruction]" in q
    if pasted: simple = False
    if not simple and not pasted: k = re.sub(r";\s*ask it as[^;]*$", "", k)
    hint = k + ". " + fill_note(slots) + ("" if simple else " Ask it as ONE direct question that names the request and briefly says what the message is about in your own words (its main points, not read out word for word, no quotes, no greeting or names from it), for example 'could you help me make a message to a colleague friendlier, one that says the coordinates are off by up to fifteen meters instead of five and asks them to re-run the analysis?'; no fillers inside the message content" if pasted else " This question needs its setup: give the facts, definitions, options or text first in clear sentences, then ask the question; keep every option with its letter and never repeat or mix up parts"); msg = q + "\n\n[Style note: " + hint + ".]"; best = None
    for t in range(3):
        o = llm(RW, msg, 2000)
        if not o: continue
        o = asc(re.sub(r"\s+", " ", o)); e = check(q, o); ow = words(q)
        if ow and len(ow & words(o)) / len(ow) < (0.25 if "[Task instruction]" in q or len(q.split()) > 110 else 0.6): e.append("too many original words are missing; keep all the content")
        if "[Task instruction]" in q and re.search(r"(?i)\b(message|email|text) (that )?says\b|\bhere'?s what it says|:\s*(hi|dear|hello)\b", o): e.append("do not read the message out; describe it briefly inside one direct question")
        if len(o.split()) > 1.8 * len(q.split()) + 12: e.append("too long; at most 1.6 times the original")
        if invented_options(q, o): e.append("this is NOT a multiple-choice question: do not add options or say 'option A', 'option B'; ask exactly what the original asks")
        LONGQ = "too long to say aloud as one question: keep the request and the key facts it needs in at most about 100 words; do not read every line out"
        if len(q.split()) > 110: e = [x for x in e if "much shorter" not in x and "original words are missing" not in x]   # long inputs are meant to be shortened
        if len(o.split()) > 120: e.append(LONGQ)
        if looping(o): e.append("some words repeat in a loop; write the question once, cleanly")
        if re.search(r"(?i)\b(uh|u+m+|so|like)\W*\?\s*$", o): e.append("do not end the question with a filler; put it at the start or middle")
        pre = o.split("?")[0]
        if simple and "?" in o and re.search(r"[.!]\s+\S", pre): e.append("there is a statement before the question; make it one direct question")
        if re.search(r"(?i)i'?ll read (you|it)|here is (the|what)|can i ask (you )?something\?", o): e.append("do not announce or read out the text; ask one direct question")
        soft = fill_err(q, o, slots) + filler_pos_err(o) + [x for x in e if x == LONGQ]; e += [x for x in soft if x != LONGQ]      # placement is repaired in code; a still-long question is kept
        if not e: return fix_dropped_article(q, o), "ok", []
        if t == 2 and len(e) == len(soft): return fix_dropped_article(q, o), "ok", []
        best = (o, e); msg = q + "\n\n[Style note: " + hint + ".]\n[Previous attempt problems: " + "; ".join(e) + ". Fix them; output only the spoken question.]"
    return (best[0] if best else q), "failed", (best[1] if best else ["no output"])
RWA = ("You turn a written answer into what a warm, patient TEACHER would SAY out loud to a student who asked the question: explaining clearly, step by step, encouraging, in the teacher's own words (for example 'good question', 'let\'s see', 'so what happens is', 'notice that', 'remember'). Keep it spoken and natural, never a read-out of a document. "
"Rules: 0) The original answer is what the assistant (the speaker) itself says. Keep its point of view exactly: every 'I', 'me', 'my', 'we' stays first person ('I am Param' stays 'I am Param', never 'You are Param'), and every 'you' stays 'you'. Never treat the original as something the student said or shared, and never reply to it ('you're saying', 'you've shared', 'you're describing' are wrong). "
"1) Keep EVERY fact, number, name, step, option, formula and conclusion of the original; add no new facts and do not drop anything. "
"2) REPHRASE it in your own words as a person talking, not a read-out of text: contractions, short sentences, spoken connectors ('so', 'first', 'next', 'now', 'which means', 'in other words'), start with the answer itself. Turn bullet lists, numbered steps, headings and tables into flowing spoken sentences. If the original is very short (under 15 words), say it as one or two complete natural sentences (restate what is being answered, e.g. 'The value of x is seven.') without adding any new fact. "
"3) Write ALL numbers, amounts, symbols, units, percentages, math and formulas as spoken English words (no digits, no symbols, ASCII letters and basic punctuation only), the way a teacher reads them aloud: x^2 -> 'x squared', x^3 -> 'x cubed', x^n -> 'x to the power n', a/b -> 'a over b' (or 'three quarters'), sqrt(x) -> 'the square root of x', 30 degrees -> 'thirty degrees', dy/dx -> 'd y by d x', integral -> 'the integral from zero to one of ... d x', = -> 'equals', 5z^2+2z+7=0 -> 'five z squared plus two z plus seven equals zero', 10^-3 -> 'ten to the minus three'. Read a long formula in natural chunks. "
"Never say 'open parenthesis', 'close parenthesis', 'open bracket', 'close bracket' or 'left/right parenthesis': a grouped expression is read the way people do, with 'the quantity' ('n times the quantity n plus one', 'fifty six divided by the quantity seven minus three, plus nine') or simply in natural order. Dots between terms ('1 + 2 + ... + n', '\\dots') are 'and so on up to' ('one plus two and so on up to n'); never say 'dot dot dot'. "
"4) Say acronyms as people do (I I T, D S T, A I, or a word like NASA); remove markdown. For code or data, describe what it does in words without reading symbols. "
"4b) Never say section labels such as 'Explanation:', 'Answer:', 'Solution:', 'Step 1:' as headings; turn them into natural spoken transitions ('so', 'let me explain', 'first') or leave them out. "
"5) This is part {i} of {n} of one answer: {pos} Keep it close to the original length (at most 1.4 times longer). Output ONLY the spoken text.")
NAME_A = " Never address the student by a name taken from the text (no 'Good question, Olivia'); the student is a student, address them by no name. Never speak a sign-off line or a signature (best regards, thanks, the writer's name)."
TASK_A = " This answer is itself the finished piece of work the student asked for (a rewritten, translated, summarised or drafted text). Begin with one short natural lead-in such as 'Sure, here you go.' or 'Okay, here is a friendlier version.', then give that text itself in spoken form with all its content, without commenting on it or explaining what it says."
FP1 = re.compile(r"(?i)\b(I|I'm|I am|I've|I was|me|my|mine|myself)\b"); YOU = re.compile(r"(?i)\b(you|you're|you are|you've|your|yours|yourself)\b")
ECHO = re.compile(r"(?i)\byou(?:'re| are) (?:saying|telling me|describing|asking me to describe)|\byou'?ve (?:just )?(?:shared|said|described|written)|\bwhat you(?:'ve| have)? (?:just )?(?:shared|said|described|wrote)")
def pov_err(orig, new):
    """the assistant's own first-person statements must stay first person (identity rows: 'I am Param' was turned into 'You are Param')"""
    e = []; o1, n1 = len(FP1.findall(orig)), len(FP1.findall(new)); oy, ny = len(YOU.findall(orig)), len(YOU.findall(new))
    if o1 >= 1 and n1 < max(1, o1 // 2) and ny > oy: e.append("keep the speaker's own first person: the original says 'I'/'my' about the speaker itself; do not change it to 'you'/'your'")
    if ECHO.search(new) and not ECHO.search(orig): e.append("do not reply to the text as if the student said it ('you're saying', 'you've shared'); just say the answer yourself")
    return e
def _pos(i, n): return ("it is the only part, so open and close naturally (a short check such as 'does that make sense?' may end it)." if n == 1 else "open naturally and do not wrap up yet." if i == 0 else "continue from the earlier part with no greeting, and close naturally (a short check such as 'does that make sense?' may end it)." if i == n - 1 else "start naturally with no greeting or recap and do not wrap up.")
def rewrite_a(ans, task=False, slots=(), rid="", letter=None, opts=None):
    S = segs(ans, 110); outs = []; st = "ok"; errs = []
    r = random.Random(int(hashlib.md5(("fp" + rid).encode()).hexdigest(), 16)); per = [[] for _ in S]
    for sl in slots: per[r.choices(range(len(S)), [max(1, len(x.split())) for x in S])[0]].append(sl)
    lnote = (f" This is a multiple-choice answer: the correct choice is option {letter} ('{asc(opts.get(letter, ''))[:200]}'); whenever the original names the choice, say it as 'option {letter}' and never name a different letter." if letter and opts else "")
    for i, sg in enumerate(S):
        sysm = RWA.format(i=i + 1, n=len(S), pos=_pos(i, len(S))) + (TASK_A if task else "") + NAME_A + lnote + " " + fill_note(per[i]); sg = idspeak(asc(sg)); msg = sg; got = None; last = []
        for t in range(3):
            o = llm(sysm, msg, 2500)
            if not o: continue
            o = asc(re.sub(r"\s+", " ", o)); e = check(sg, o); ow = words(sg)
            if len(o.split()) > 1.7 * len(sg.split()) + 25: e.append("too long; at most 1.4 times the original, do not add commentary")
            if ow and len(ow & words(o)) / len(ow) < 0.55: e.append("too many original words are missing; keep all the content")
            e += pov_err(sg, o)
            if letter and answer_letter(sg) == letter and not re.search(r"\boption " + letter + r"\b", o): e.append(f"name the correct choice as 'option {letter}'")
            if letter and re.findall(r"\boption ([A-J])\b", o) and any(x != letter for x in re.findall(r"(?:answer|choice|correct)[^.]{0,30}\boption ([A-J])\b", o)): e.append(f"the correct choice is option {letter}, not another letter")
            soft = fill_err(sg, o, per[i]) + [x for x in filler_pos_err(o) if "start" not in x]; e += soft
            if not e or (t == 2 and len(e) == len(soft)): got = o; break
            last = e; msg = sg + "\n\n[Previous attempt problems: " + "; ".join(e) + ". Fix them; output only the spoken text.]"
        if got is None:                                  # fall back to plain normalization for this part
            got, k, e2 = norm_seg(sg); st = "fallback" if k != "failed" and st == "ok" else ("failed" if k == "failed" else st); errs += last if k != "failed" else e2
        outs.append(fix_dropped_article(sg, got))
    return drop_mid_checkins(re.sub(r"\s+", " ", " ".join(outs)).strip()), st, errs[:6]
# tag words: only the emotions listed in the Fish Audio Emotion Control docs (basic + advanced), plus the tone marker "soft tone"
ABANK = "calm confident relaxed satisfied empathetic sympathetic compassionate hopeful optimistic delighted happy proud curious determined".split() + ["soft tone"]
QBANK = "curious confused uncertain doubtful worried anxious nervous hopeful excited surprised frustrated embarrassed determined upset angry disappointed calm relaxed".split() + ["soft tone"]
ATAG = ("You choose a delivery/emotion tag for every sentence of what a warm, patient TEACHER says while explaining to a student, so a speech model can act it naturally. You get the speaker role, and the sentences numbered from 0. "
"Return ONLY JSON: {\"tags\":[\"tag0\",\"tag1\",...]} with exactly one tag per sentence. Each tag is 1 or 2 entries from this list, separated by commas: " + ", ".join(ABANK) + ". "
"Match the content: an answer's first sentence is calm or confident; explanation steps are calm, relaxed or curious; a tricky point is soft tone or empathetic; the final conclusion is confident or satisfied; a closing offer to help is happy or compassionate. Change the tag when the content shifts and keep it the same when it does not. "
"Do not use the same tag as the sentence right before it unless the content truly continues the same way. Never repeat one tag more than a quarter of the time overall (for texts of 6 or more sentences, use at least 4 different tags). Do not quote or change the sentences.")
QTAG = ("You choose a vivid speaking-style tag for every sentence of what an inquisitive STUDENT says when asking their teacher a question, so a speech model can act it with real feeling. "
"Return ONLY JSON: {\"tags\":[\"tag0\",\"tag1\",...]} exactly one tag per sentence. Each tag is 1 or 2 entries from this list, separated by commas: " + ", ".join(QBANK) + ". "
"The clause that actually asks (the question itself) must get a questioning feeling such as curious, confused, doubtful or uncertain. Be expressive and let the mood shift from one part to the next (for example hesitant, then puzzled, then eager); think about who is asking and why and show it with real feeling; the last part should lift with curiosity, hope or urgency. Vary the tags, use 3+ different tags when there are 3+ sentences, use 'calm' rarely. When the student reads out a piece of writing (an email, message or passage), tag each of those sentences with the feeling the WRITER puts into that sentence, as the student would voice it: a polite opening is calm or relaxed, a worry is worried, a complaint or 'this is unacceptable' is frustrated, angry or disappointed, a blunt demand is determined, a request at the end is hopeful; the feeling should change with the content but GRADUALLY: move only one step at a time between neighbouring sentences (for example calm, then confused, then upset, then frustrated, then angry, then disappointed, then hopeful), never jump from angry straight to polite, and never one tag throughout. The student's own asking sentences get questioning or curious tags. Never change the sentences.")
def tag_sents(role, ss, system, bank):
    bs = set(bank); tags = []
    for i in range(0, len(ss), 60):
        part = ss[i:i + 60]; msg = f"Speaker: {role}\n" + "\n".join(f"{j}: {s}" for j, s in enumerate(part)); err = ""
        for t in range(3):
            o = llm(system, msg + err, 1500)
            try:
                tg = json.loads(re.search(r"\{.*\}", o, re.S).group(0))["tags"]
                if len(tg) != len(part): err = f"\n[Wrong count: need exactly {len(part)} tags]"; continue
                tg = [re.sub(r"\s*,\s*", ", ", str(x).strip().lower()) for x in tg]
                if all(1 <= len(x.split(", ")) <= 3 and all(w in bs for w in x.split(", ")) for x in tg): break
                err = "\n[Use only words from the list]"
            except Exception: err = "\n[Return valid JSON only]"
        else: tg = ["calm" if bank is ABANK else "curious"] * len(part)
        tags += tg
    return tags
# ---- smooth the mood from one clause to the next: tags sit on a ladder of intensity and neighbouring clauses may move at most one rung (a sudden jump such as stern -> polite sounds like a different person)
LADDER = {0: ["calm", "relaxed", "soft tone", "satisfied", "happy", "delighted", "hopeful", "optimistic", "confident", "proud", "empathetic", "sympathetic", "compassionate"],
          1: ["curious", "uncertain", "doubtful", "excited", "surprised", "determined", "embarrassed", "nervous"],
          2: ["confused", "worried", "anxious", "disappointed", "upset"],
          3: ["frustrated", "angry"]}
_LV = {w: k for k, ws in LADDER.items() for w in ws}
def _level(tag):
    l = [_LV[w] for w in tag.split(", ") if w in _LV]; return max(l) if l else None
def smooth_tags(tags, bank):
    out = list(tags); bs = set(bank)
    for i in range(1, len(out)):
        a_, b_ = _level(out[i - 1]), _level(out[i])
        if a_ is None or b_ is None or abs(a_ - b_) <= 1: continue
        want = a_ + (1 if b_ > a_ else -1); cand = [w for w in LADDER[want] if w in bs]
        if cand: out[i] = cand[int(hashlib.md5((out[i - 1] + out[i] + str(i)).encode()).hexdigest(), 16) % len(cand)]
    return out
def _br(t): return "".join("[" + x.strip() + "]" for x in t.split(",") if x.strip())          # stacked brackets as in the docs: [calm][soft tone]
def insert(ss, tags, mode):
    out = []; prev = None; last = -9
    for i, (s, t) in enumerate(zip(ss, tags)):
        sp = (mode == "change" and (i == 0 or (t != prev and i - last >= 3)))
        if sp: last = i
        out.append(f"{_br(t)} {s}" if (mode == "every" or sp or (mode == "start" and i == 0)) else s); prev = t
    return " ".join(out)
# ---------------------------------------------------------------- one source row -> text stages
import random as _rnd
import math
# ---- spoken "let me think" cues: composed from parts (thousands of distinct lines) and drawn from distributions that depend on the length of the unspoken thinking
C_OPEN = ["", "", "", "Hmm, ", "Okay, ", "Right, ", "Well, ", "So, ", "Alright, ", "Ah, ", "Uh, ", "Okay so, ", "Hmm, okay, ", "Good one, ", "Interesting, ", "Let's see, ", "Mm, "]
C_CORE = ["let me think", "let me think about that", "let me think this through", "give me a second", "give me a moment", "one second", "let me work through this", "let me work this out", "let me check", "let me figure this out", "let me go through it", "let me see how this works", "I need to think about this", "I want to be careful here", "let me make sure I get this right", "let me think it over", "let me consider this", "bear with me for a second", "hold on, let me think", "just a moment while I work it out", "let me look at this properly", "let me reason through it", "I'll need a moment for this one", "let me do the working first", "let me sort this out in my head"]
C_TAIL = ["", "", "", "", ".", " for a moment.", " carefully.", " step by step.", " properly.", " first.", " for a second.", " before I answer.", " quietly for a moment.", " so I don't get it wrong."]
C_BACK = ["Okay, I think I've got it.", "Alright, so.", "Okay, here's what I think.", "Right, I have it now.", "Okay, got it.", "Alright, here we go.", "Okay, that makes sense now.", "Yes, okay.", "Right, so.", "Okay, let me explain.", "Alright, I see it.", "Okay, so here's the idea.", "Mm, okay."]
CUE_TAGS = ["calm", "relaxed", "curious", "uncertain", "calm, soft tone", "confident", "doubtful"]
def _lognorm(r, med, sig, lo, hi): return int(min(hi, max(lo, med * math.exp(r.gauss(0, sig)))))
def _cue_text(r):
    t = r.choice(C_OPEN) + r.choice(C_CORE) + r.choice(C_TAIL)
    if not t.endswith((".", "?", "!")): t += "."
    return t[0].upper() + t[1:]
def build_utts_varied(rid, qtext, atext, tw):
    """Q->A gap and the spoken 'let me think' cue depend on the (unspoken) thinking length, drawn per dialogue from smooth distributions so no two runs look alike:
    p(cue) rises smoothly with thinking words (about 5% at 50 words, 50% at 200, 90% at 800); pauses are log-normal with a median that grows with thinking length;
    a second 'okay, got it' beat becomes likely only for very long thinking."""
    r = _rnd.Random(int(hashlib.md5(("gap" + rid).encode()).hexdigest(), 16)); u = [dict(speaker="S1", role="user", text=qtext, emotion="neutral", kind="turn")]
    p_cue = 1 / (1 + math.exp(-1.6 * (math.log(max(tw, 1) / 200.0)))); has_cue = tw >= 30 and r.random() < p_cue; two = False
    if not has_cue: u[0]["pause_ms"] = _lognorm(r, 650, 0.55, 150, 3500); cue = "none"
    else:
        u[0]["pause_ms"] = _lognorm(r, 700, 0.45, 250, 2500)
        p_two = 1 / (1 + math.exp(-2.0 * (math.log(max(tw, 1) / 900.0)))); two = r.random() < p_two
        med = 450 + 420 * math.log(1 + tw / 60.0)                 # about 1.1 s at 200 words, 1.9 s at 1000, 2.5 s at 3000
        txt = _cue_text(r)
        if tw >= 250 and r.random() < 0.3: txt = _cue_text(r) + " " + _cue_text(r)   # sometimes two short sentences
        u.append(dict(speaker="S2", role="assistant", text=f"{_br(r.choice(CUE_TAGS))} {txt}", emotion="neutral", kind="turn", pause_ms=_lognorm(r, med, 0.35, 350, 6000)))
        if two: u.append(dict(speaker="S2", role="assistant", text=f"{_br(r.choice(CUE_TAGS))} {r.choice(C_BACK)}", emotion="neutral", kind="turn", pause_ms=_lognorm(r, 450, 0.4, 150, 1500)))
        cue = "two_part" if two else "single"
    u.append(dict(speaker="S2", role="assistant", text=atext, emotion="neutral", kind="turn", pause_ms=300)); return u, cue
TASKW = re.compile(r"(?i)\b(summar|translat|answer|write|explain|respond|reply|rewrite|classif|extract|list|convert|generate|provide|follow|format|only|must|should|do not|don't|never|always|limit|at most|no more|step|json|tone|style|words|sentences|paragraph)\w*")
def system_task(t):
    """keep a system message only if it is a task instruction; drop identity/persona lines like 'You are Param built by BharatGen.'"""
    t = (t or "").strip()
    return t if t and (TASKW.search(t) or len(t.split()) > 25) and not re.fullmatch(r"(?i)(you are|you're)\b[^.!?]{0,120}[.!?]?", t) else ""
# ---- team spec for the silence between question and answer: non-thinking 0.64 s; thinking sampled 0.64-1.0 s, growing with the number of thinking tokens (may be raised in a later phase)
SHORT_CUES = ["Umm.", "Uh.", "Let me see.", "Let me think.", "Okay, so.", "So.", "Well.", "Right, so.", "Umm, let me see.", "Let's see.", "Uh, let me think.", "Let me check.", "Umm, so.", "Uh, so.", "Well, let me think."]
def spec_gap_ms(r, tok):
    if tok < 40: return int(a.gap_nonthink_ms + r.randint(-15, 15))
    f = min(1.0, math.log1p(tok / 60.0) / math.log1p(2500 / 60.0)); return int(min(a.gap_think_max_ms, max(a.gap_nonthink_ms, a.gap_nonthink_ms + (a.gap_think_max_ms - a.gap_nonthink_ms) * f + r.randint(-20, 20))))
def build_utts(rid, qtext, atext, tw):
    if a.gap_mode == "varied": return build_utts_varied(rid, qtext, atext, tw)
    r = _rnd.Random(int(hashlib.md5(("gap" + rid).encode()).hexdigest(), 16)); tok = tw * 1.33; gap = spec_gap_ms(r, tok)
    u = [dict(speaker="S1", role="user", text=qtext, emotion="neutral", kind="turn", pause_ms=gap)]; cue = "none"
    if a.short_cues and tok >= 350 and r.random() < min(0.9, 0.3 + 0.6 * min(1.0, tok / 1500.0)):
        u.append(dict(speaker="S2", role="assistant", text=f"{_br(r.choice(CUE_TAGS))} {r.choice(SHORT_CUES)}", emotion="neutral", kind="turn", pause_ms=r.choice([250, 300, 350, 400, 450]))); cue = "short"
    if a.sentence_pauses:
        for piece, pm in sentence_pieces(atext, rid): u.append(dict(speaker="S2", role="assistant", text=piece, emotion="neutral", kind="turn", pause_ms=pm))
        u[-1]["pause_ms"] = 300; return u, cue
    u.append(dict(speaker="S2", role="assistant", text=atext, emotion="neutral", kind="turn", pause_ms=300)); return u, cue
STEPW = re.compile(r"(?i)^(?:\[[^\]]*\]\s*)*(so|now|next|then|first|second|third|finally|therefore|in other words|that means|which means|okay|let's|remember|notice|to sum up|overall)\b")
def sentence_pieces(atext, rid):
    """answer -> [(text, pause after ms)]: groups of 1-2 sentences; between groups 300-650 ms (human median within a turn ~0.45 s), or 500-900 ms before a new step; the active emotion tags are repeated on each piece"""
    r = _rnd.Random(int(hashlib.md5(("sp" + rid).encode()).hexdigest(), 16))
    ss = [x for x in re.split(r"(?<=[.!?])\s+(?=(?:\[[^\]]*\]\s*)*[A-Z])", atext.strip()) if x]
    if len(ss) < 2: return [(atext, 300)]
    out = []; cur = []; tag = ""
    for i, x in enumerate(ss):
        m = re.match(r"^((?:\[[^\]]*\])+)\s*", x)
        if m: tag = m.group(1)
        if not cur and not m and tag: x = tag + " " + x
        cur.append(x); nxt = ss[i + 1] if i + 1 < len(ss) else None
        if nxt is None: out.append((" ".join(cur), 300)); break
        words = sum(len(y.split()) for y in cur); step = bool(STEPW.match(nxt))
        if (step and words >= 6) or len(cur) >= 2 or words >= 30 or (words >= 8 and r.random() < 0.7):
            out.append((" ".join(cur), r.randint(500, 900) if step else r.randint(300, 650))); cur = []
    return out
# ---- thinking fillers inside a long answer, at the places where a person would pause to work something out
FILL = ["Uh,", "Uh,", "Umm,", "Umm,", "So,", "So,", "Well,", "Right,", "Now,"]          # no "Hmm": at the start of a sentence it sounds like the listener answering (a backchannel), not the speaker thinking
STEP = re.compile(r"(?i)^(so|now|next|then|first|second|third|finally|therefore|thus|let|we|if|since|because|here|this|that|to|which|using|plugging|notice|note|remember|hence|and|but|okay|well)\b|\bequals\b|\bplus\b|\btimes\b|\bsquared\b|\bdivided\b")
def thinking_fillers(sents, tok, rid):
    if not a.think_fillers or tok < 400 or len(sents) < 3: return sents
    r = _rnd.Random(int(hashlib.md5(("fl" + rid).encode()).hexdigest(), 16)); n = 1 if tok < 700 else 2 if tok < 1200 else 3; n = min(n, max(1, len(sents) // 3))
    cand = [i for i, x in enumerate(sents) if i > 0 and STEP.search(x) and len(x.split()) >= 5]; r.shuffle(cand); pick = []
    for i in cand:
        if all(abs(i - j) >= 3 for j in pick): pick.append(i)
        if len(pick) == n: break
    out = list(sents)
    for i in pick:
        x = out[i]; w = x.split(" ", 1); f = r.choice(FILL)
        if w[0].lower().rstrip(",") in ("so", "now", "well", "okay", "right", "hmm", "umm", "uh"): f = r.choice(["Umm,", "Uh,"]); rest = x[0].lower() + x[1:]
        else: rest = (x[0].lower() + x[1:]) if (len(w[0]) > 1 and w[0][1:].islower() and w[0] not in ("I",)) else x
        out[i] = f"{f} {rest}"
    return out
def clauses(ss):
    """split long question sentences at commas into clauses (>=5 words each, at most 3) so the voice can shift mood inside the sentence"""
    out = []
    for x in ss:
        w = x.split()
        if len(w) < 14: out.append(x); continue
        parts = re.split(r"(?<=,)\s+", x); cur = []; res = []
        for pt in parts:
            cur.append(pt)
            if len(" ".join(cur).split()) >= 5: res.append(" ".join(cur)); cur = []
        if cur:
            if res and len(" ".join(cur).split()) < 5: res[-1] += " " + " ".join(cur)
            else: res.append(" ".join(cur))
        while len(res) > 3: last = res.pop(); res[-1] += " " + last          # (was res[-2] += res.pop(): Python reads res[-2] before the pop, so a clause was lost and another duplicated)
        out += res
    return out
# ---- formulas get their own spoken piece: silence before and after, and a spoken direction, so they are stressed the way a person reads an equation aloud
NUMW = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion half third thirds quarter quarters fourth fifth tenth point negative".split())
STRONG = set("plus minus times equals squared cubed over divided quantity root power sub".split())
CONN = set("the of to by and square all".split())
GREEK = set("alpha beta gamma delta epsilon theta lambda mu pi sigma omega phi psi rho tau".split())
def _tok(w): return re.sub(r"^[^\w]+|[^\w]+$", "", w).lower()
MATHF = set("sin cos tan log ln exp sqrt".split())
UNITS = set("meters meter per second seconds minute minutes hour hours day days week weeks year years percent degrees degree dollars dollar rupees rupee kilometers kilograms kilogram grams gram liters liter units unit cents cent celsius fahrenheit newtons joules watts volts amps hertz".split())
def _flags(w):
    t = [_tok(x) for x in w]; f = []
    for k, x in enumerate(t):
        raw = re.sub(r"^[^\w]+|[^\w]+$", "", w[k])
        f.append(x in STRONG or (("-" in x) and all(q in NUMW for q in x.split("-"))) or x in NUMW or x in CONN or x in GREEK or x in MATHF or (len(x) == 1 and x.isalpha() and x != "a" and not (raw == "I")))
    for k in range(len(t)):                                           # 'and so on up to' / 'and so on' inside an expression
        for ph in (["and", "so", "on", "up", "to"], ["and", "so", "on"]):
            if t[k:k + len(ph)] == ph:
                for q in range(k, k + len(ph)): f[q] = True
    return t, f
def _end_p(x): return bool(re.search(r"[.!?;:]$", x))
def formula_span(sent):
    """(start, end) word indexes of the longest equation-like stretch of a spoken sentence (units and 'and so on up to' kept inside), or None"""
    w = sent.split(); n = len(w)
    if n < 5: return None
    t, f = _flags(w); best = None; i = 0
    solid = lambda k: f[k] and t[k] not in CONN
    while i < n:
        if not solid(i): i += 1; continue
        e = i; j = i + 1
        while j < n:
            if _end_p(w[j - 1]): break
            if f[j]: e = j if solid(j) else e; j += 1; continue
            if w[j - 1].endswith(","): break
            k = j; found = None
            while k < n and k - j < 4:                                 # up to 4 plain words (units, 'sin') inside the equation
                if _end_p(w[k - 1]) or w[k - 1].endswith(","): break
                if solid(k): found = k; break
                k += 1
            if found is None: break
            e = found; j = found + 1
        end = e + 1
        if not _end_p(w[e]):                                            # absorb a trailing unit/noun that finishes the clause ('... eight hundred flowers.')
            m = end
            while m < n and m - end < 3 and not w[m - 1].endswith(","):
                if _end_p(w[m]): end = m + 1; break
                m += 1
            while end < n and t[end] in UNITS and end - (e + 1) < 4 and not w[end - 1].endswith(","):        # '... equals three point five meters per second that ...'
                end += 1
        a, b = i, end
        while a < b and t[a] in CONN: a += 1
        seg = t[a:e + 1]; ops = sum(x in STRONG for x in seg)
        if b - a >= 5 and ("equals" in seg or ops >= 2) and any(x in NUMW or len(x) == 1 for x in seg):
            if best is None or b - a > best[1] - best[0]: best = (a, b)
        i = max(j, i + 1)
    return best
DIR_T = ["[confident][emphasis]", "[calm][emphasis]", "[emphasis]", "[determined][emphasis]", "[relaxed][emphasis]"]     # documented tags only; the silence around the equation stays
DIR_S = ["[uncertain][emphasis]", "[curious][emphasis]", "[emphasis]", "[doubtful][emphasis]", "[calm][emphasis]"]
def split_formulas(u, r, maxn=6):
    """one utterance -> several: text before / the formula / text after, each its own piece with silence around the formula"""
    text = u["text"]; parts = re.split(r"(\[[^\]]+\])\s*", text); segs_ = []; cur = ""
    for x in parts:
        if re.fullmatch(r"\[[^\]]+\]", x or ""): cur = x
        elif x and x.strip(): segs_.append((cur, x.strip()))
    out = []; n = 0; bank = DIR_T if u["speaker"] == "S2" else DIR_S; pend = ""
    def emit(tag, txt, pause):
        t = (tag + " " + txt).strip() if tag else txt
        out.append(dict(u, text=t, pause_ms=pause))
    for tag, sent in segs_:
        sps = sent_split(sent)
        for sx in sps:
            sp = formula_span(sx) if n < maxn else None
            if not sp: pend = (pend + " " + sx).strip(); continue
            w = sx.split(); a, b = sp; lead = " ".join(w[:a]); fm = " ".join(w[a:b]); tail = " ".join(w[b:])
            if len(lead.split()) <= 3 and not re.search(r"[.!?;,]$", lead): fm = (lead + " " + fm).strip(); lead = ""      # 'Handbag equals ...' / 'Total: x plus ...' stay one piece (the subject is never cut off)
            if (pend + " " + lead).strip(): emit(tag, (pend + " " + lead).strip(), r.choice([350, 450, 550])); pend = ""
            out.append(dict(u, text=f"{r.choice(bank)} {fm}", pause_ms=r.choice([500, 650, 800]))); n += 1
            pend = tail; 
            if tail and re.search(r"[.!?]$", tail) is None: pass
    if pend: emit(segs_[-1][0] if segs_ else "", pend, u.get("pause_ms", 300))
    elif out: out[-1]["pause_ms"] = u.get("pause_ms", 300)
    return out if n else [u]
# ---- end-of-answer check-in: ~60% of answers ended with the same "Does that make sense?"; vary it, drop it in some, and let the student answer it
CHECK_VARIANTS = ["Does that make sense?", "Does that help?", "Is that clear?", "Make sense?", "Does that answer it?", "Is that okay?", "Clear so far?", "Does that work for you?"]
CHECK_REPLIES = [("relaxed", "Yes."), ("relaxed", "Yeah."), ("happy", "Yes, thank you."), ("satisfied", "Yeah, that makes sense."), ("happy", "Got it, thanks."),
                 ("relaxed", "Yes, it does."), ("calm", "Mm-hmm, yes."), ("happy", "Yeah, thanks a lot."), ("satisfied", "Okay, yes, clear now."), ("relaxed", "Yeah, I get it."),
                 ("happy", "Yes, that helps."), ("hopeful", "I think so, yes."), ("relaxed", "Okay, got it."), ("satisfied", "Right, makes sense.")]
_CKRX = re.compile(r"\s*(?:\[[^\]]+\]\s*)*(?:so,?\s*|and\s*)?(?:" + CHECKIN + r"|does (?:that|this) (?:work for you|capture what you (?:were|are) (?:aiming|looking) for|answer (?:it|your question)|cover it)\?|(?:is that|that) okay\?|(?:you know|right)\?)\s*$", re.I)
def vary_checkin(utts, rid, p_keep=0.55, p_reply=1.0):
    """last teacher piece ending in a check-in question: drop it (45%) or reword it, and always add a short student reply after a 0.3-0.8 s gap"""
    if not utts or utts[-1]["speaker"] != "S2": return utts
    m = _CKRX.search(utts[-1]["text"])
    if not m: return utts
    r = _rnd.Random(int(hashlib.md5(("ck" + rid).encode()).hexdigest(), 16)); last = utts[-1]; head = last["text"][:m.start()].rstrip()
    bare_head = re.sub(r"\[[^\]]*\]\s*", "", head).strip()
    if r.random() >= p_keep:                                                             # no check-in
        return utts[:-1] + ([dict(last, text=head)] if bare_head else [])
    tag = re.findall(r"\[[^\]]+\]", last["text"]); q = r.choice(CHECK_VARIANTS)
    new_last = dict(last, text=(head + " " + q).strip() if bare_head else ((tag[-1] + " ") if tag else "") + q, pause_ms=r.randint(300, 800))
    out = utts[:-1] + [new_last]
    if r.random() < p_reply:
        t, rep = r.choice(CHECK_REPLIES); out.append(dict(speaker="S1", role="user", text=f"[{t}] {rep}", emotion="neutral", kind="turn", pause_ms=300))
    return out
# ---- "Good question." opened ~22% of answers: keep it in some, drop it in some, swap it in others (assistant openers never use Hmm / Actually / Alright)
OPENERS = ["Okay.", "Sure.", "Right, okay.", "Interesting question.", "That's a nice one.", "Ah, I see.", "Okay, so.", "Nice question.", "Sure, let's see."]
_GQ = re.compile(r"^((?:\[[^\]]+\]\s*)*)((?:uh|um|umm),?\s+)?good question[.,!]?\s*", re.I)
def vary_opener(utts, rid, p_keep=0.25, p_drop=0.4):
    for k, u in enumerate(utts):
        if u["speaker"] != "S2": continue
        m = _GQ.match(u["text"])
        if not m: return utts
        r = _rnd.Random(int(hashlib.md5(("op" + rid).encode()).hexdigest(), 16)); x = r.random()
        if x < p_keep: return utts
        rest = u["text"][m.end():].strip(); rest = rest[:1].upper() + rest[1:]
        new = rest if x < p_keep + p_drop else (r.choice(OPENERS) + " " + rest).strip()
        if not re.sub(r"\[[^\]]*\]\s*", "", new).strip(): return utts[:k] + utts[k + 1:]          # the piece was only "Good question."
        return utts[:k] + [dict(u, text=(m.group(1) + new).strip())] + utts[k + 1:]
    return utts
def dedupe_cue(utts):
    """'Well.' then 'Well, the tripod ...': the word of a short cue is not repeated at the start of the next teacher piece"""
    B = lambda t: re.sub(r"\[[^\]]*\]\s*", "", t).strip()
    for k in range(len(utts) - 1):
        a_, b_ = utts[k], utts[k + 1]
        if a_["speaker"] == b_["speaker"] == "S2" and 0 < len(B(a_["text"]).split()) <= 3:
            last = re.sub(r"[^\w]", "", B(a_["text"]).split()[-1]).lower()
            m = re.match(r"^((?:\[[^\]]+\]\s*)*)(\w+)[,.]?\s+(.*)$", b_["text"], re.S)
            if m and last and m.group(2).lower() == last:
                rest = m.group(3); utts = utts[:k + 1] + [dict(b_, text=(m.group(1) + rest[:1].upper() + rest[1:]).strip())] + utts[k + 2:]
    return utts
# ---- dollars -> rupees (Indian setting), the same in the question and the answer; left alone when the row is about another currency or a conversion
_OTHER_CUR = re.compile(r"(?i)\b(euros?|pounds? sterling|yen|yuan|pesos?|francs?|rupees?|paise|exchange rate|convert\w*|currenc\w+|canadian|australian|hong kong|singapore|u ?s dollars?|american dollars?|dollar sign|dollar store)\b")
def to_rupees(utts):
    if not any(re.search(r"(?i)\b(dollars?|cents?)\b", u["text"]) for u in utts): return utts
    if any(_OTHER_CUR.search(u["text"]) for u in utts): return utts
    def f(t):
        for a_, b_ in ((r"\bdollars\b", "rupees"), (r"\bdollar\b", "rupee"), (r"(?<!per )\bcents\b", "paise"), (r"(?<!per )\bcent\b", "paisa")):
            t = re.sub(a_, lambda m, b_=b_: b_.capitalize() if m.group(0)[0].isupper() else b_, t, flags=re.I)
        return t
    return [dict(u, text=f(u["text"])) for u in utts]
# ---- long thinking: besides the 1-3 word cue, some answers open with a longer holding phrase, and the silence after it grows with the thinking length
HOLD = ["Give me a second.", "Give me a moment.", "One moment, let me think this through.", "Let me work this out.", "Okay, let me think about this for a second.",
        "Just a second, let me check.", "Let me think this through.", "Okay, give me a moment.", "That's a big one, let me think.", "Let me work through this."]
def vary_hold(utts, rid, thinking_words):
    """thinking >= 500 words: 40-70% of rows get a holding phrase (replacing the short cue if there was one); silence after it 0.6-1.6 s, longer for longer thinking"""
    if thinking_words < 500 or len(utts) < 2 or utts[0]["speaker"] != "S1": return utts
    r = _rnd.Random(int(hashlib.md5(("hold" + rid).encode()).hexdigest(), 16)); p = 0.4 + 0.3 * min(1.0, (thinking_words - 500) / 1500)
    if r.random() >= p: return utts
    f = min(1.0, (thinking_words - 500) / 2000); tag = r.choice(["calm", "relaxed", "soft tone", "curious"])
    hold = dict(speaker="S2", role="assistant", text=f"[{tag}] {r.choice(HOLD)}", emotion="neutral", kind="turn", pause_ms=int(r.uniform(600, 900) + 700 * f))
    rest = utts[1:]
    if rest and rest[0]["speaker"] == "S2" and re.sub(r"\[[^\]]*\]\s*", "", rest[0]["text"]).strip() in SHORT_CUES: rest = rest[1:]     # the hold phrase replaces the short cue
    return [utts[0], hold] + rest
# ---- check-ins and 'Good question.' in the MIDDLE of an answer (older rows): a check-in is removed (55%) or answered by the student
#      (the piece is split there: teacher asks, student replies, teacher goes on); a mid-answer 'Good question.' is removed
_CKSENT = re.compile(r"(?i)^(?:(?:so|and|okay|uh|um|umm),?\s*)?(?:" + CHECKIN + r"|does (?:that|this) help\?|is (?:that|this) clear\?|(?:does that )?make sense\?)$")
_GQSENT = re.compile(r"(?i)^(?:(?:uh|um|umm),?\s+)?good question[.!]?$")
def _sents(t):
    """'[calm] A. [soft tone] B?' -> [(active tags, sentence)], tags carried forward"""
    out = []; cur = ""
    for tg, body in re.findall(r"((?:\[[^\]]+\]\s*)*)([^\[]*)", t):
        if tg.strip(): cur = "".join(re.findall(r"\[[^\]]+\]", tg))
        body = re.sub(r"(?i),?\s+(?:(?:uh|um|umm|so|and),?\s+)?((?:does (?:that|this) (?:all )?make sense|does (?:that|this) help|is (?:that|this) clear)\?)", lambda m: ". " + m.group(1)[:1].upper() + m.group(1)[1:], body)   # '..., um does that make sense?' -> own sentence
        for x in re.split(r"(?<=[.!?])\s+", body.strip()):
            if x.strip(): out.append((cur, x.strip()))
    return out
def _join(ss):
    out = ""; cur = None
    for tg, x in ss: out += ((" " + tg + " ") if tg != cur and tg else " ") + x; cur = tg
    return re.sub(r"\s+", " ", out).strip()
def fix_mid_checkins(utts, rid):
    r = _rnd.Random(int(hashlib.md5(("mid" + rid).encode()).hexdigest(), 16)); out = []; first_s2 = next((k for k, u in enumerate(utts) if u["speaker"] == "S2"), -1); last = len(utts) - 1
    for k, u in enumerate(utts):
        if u["speaker"] != "S2": out.append(u); continue
        ss = _sents(u["text"]); keep = []; changed = False
        for j, (tg, x) in enumerate(ss):
            final = k == last and j == len(ss) - 1                                   # the very last sentence: vary_checkin handles it
            if k != first_s2 and _GQSENT.match(x): changed = True; continue
            if k != first_s2 and re.match(r"(?i)^(?:(?:uh|um|umm),?\s+)?good question,\s+\S", x): x = re.sub(r"(?i)^(?:(?:uh|um|umm),?\s+)?good question,\s+", "", x); x = x[:1].upper() + x[1:]; changed = True
            if _CKSENT.match(x) and not final:
                changed = True
                if r.random() < 0.55: continue                                       # dropped
                keep.append((tg, x)); out.append(dict(u, text=_join(keep), pause_ms=r.randint(300, 700))); keep = []
                t_, rep = r.choice(CHECK_REPLIES); out.append(dict(speaker="S1", role="user", text=f"[{t_}] {rep}", emotion="neutral", kind="turn", pause_ms=r.randint(350, 700)))
                continue
            if changed and keep == [] and x[:1].islower(): x = x[:1].upper() + x[1:]
            keep.append((tg, x))
        if not changed: out.append(u)
        elif keep: out.append(dict(u, text=_join(keep)))
        elif out and out[-1]["speaker"] == "S2": out[-1] = dict(out[-1], pause_ms=u.get("pause_ms", 300))
    return out
def merge_stub_pieces(utts):
    """a 1-3 word piece of the same speaker that does not end a sentence ('Handbag', 'Total:') is joined to the next piece; used for rows made before the formula fix too"""
    out = []; i = 0
    while i < len(utts):
        u = utts[i]; bare = re.sub(r"\[[^\]]*\]\s*", "", u["text"]).strip()
        if (i + 1 < len(utts) and utts[i + 1]["speaker"] == u["speaker"] and u.get("kind", "turn") == "turn" and utts[i + 1].get("kind", "turn") == "turn"
                and 0 < len(bare.split()) <= 3 and not re.search(r"[.!?,]$", bare)):
            nx = utts[i + 1]; m = re.match(r"\s*((?:\[[^\]]+\])*)\s*(.*)", nx["text"], re.S)
            utts = utts[:i + 1] + [dict(nx, text=(m.group(1) + " " + (bare[:-1] + "," if bare.endswith(":") else bare) + " " + m.group(2)).strip())] + utts[i + 2:]; i += 1; continue
        out.append(u); i += 1
    return out
def sent_split(t): return [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"(])", t.strip()) if x]
def add_formula_pieces(utts, rid):
    r = _rnd.Random(int(hashlib.md5(("fm" + rid).encode()).hexdigest(), 16)); out = []
    for u in utts: out += split_formulas(u, r) if len(u["text"].split()) >= 6 else [u]
    return out
def process(item):
    ref, rid, line = item; rec = dict(id=rid, source_ref=ref, dataset=a.dataset, split=a.split)
    try: m = json.loads(line)["messages"]
    except Exception: rec.update(status="skipped", reason="bad_json"); return rec, None
    u = next((x for x in m if x.get("role") == "user"), None); asst = next((x for x in m if x.get("role") == "assistant"), None)
    if not u or not asst: rec.update(status="skipped", reason="no_user_or_assistant"); return rec, None
    raw_q, raw_a = str(u.get("content", "")), str(asst.get("content", "")); think = ""
    sysm = next((str(x.get("content", "")).strip() for x in m if x.get("role") == "system"), "")
    if "</think>" in raw_a: think, _, body = raw_a.partition("</think>"); think = think.replace("<think>", "").strip()
    else: body = raw_a
    src = dict(id=rid, source_ref=ref, dataset=a.dataset, split=a.split, source_file=f"{a.src_root.rstrip('/')}/{a.dataset}/{a.split}/raw_clean.jsonl", messages=([dict(role="system", content=sysm)] if sysm else []) + [dict(role="user", content=raw_q), dict(role="assistant", content=raw_a)])
    q = clean(fix_turn("S1", clean(raw_q) or ""), False); ans = drop_labels(clean(fix_turn("S2", clean(body) or ""), False)); why = []
    if "<think>" in raw_a and "</think>" not in raw_a: why.append("unterminated_think")
    if not q or not english(q) or len(q.split()) < 2: why.append("question_not_english_or_empty")
    if not ans or not english(ans): why.append("answer_not_english_or_empty")
    if CODE.search(raw_q) or CODE.search(body): why.append("code")
    if packed_examples(raw_q): why.append("packed_examples")
    if a.min_answer_words and len((ans or "").split()) < a.min_answer_words: why.append(f"answer_shorter_than_{a.min_answer_words}_words")
    if a.formulas_only and not (BADC.search(q or "") or BADC.search(ans or "")): why.append("no_formulas_or_numbers")
    if a.max_words and ((q and len(q.split()) > a.max_words) or (ans and len(ans.split()) > a.max_words)): why.append(f"longer_than_{a.max_words}_words")
    filt = dict(id=rid, system_instruction=system_task(clean(sysm, False)) if sysm else "", system_raw=sysm, question=q, answer=ans, thinking=think, thinking_words=len(think.split()), kept=not why, excluded_because=why)
    files = {"1_source.json": src, "2_filtered.json": filt}; rec.update(status="excluded" if why else "ok", reason=",".join(why), question_words=len((q or "").split()), answer_words=len((ans or "").split()))
    if why: return rec, files
    k = int(hashlib.md5(rid.encode()).hexdigest(), 16)
    task = bool(filt["system_instruction"]); q_sp = strip_signoff(q) if task else q; ans_sp = strip_signoff(ans) if task else ans
    qin = ("[Task instruction] " + filt["system_instruction"] + "\n[Text] " + q_sp) if task else q
    hint = pick_open(rid, genders(rid)[0], qin) + (PASTE_RULE.format(m=PASTE_MODES[k % len(PASTE_MODES)]) if task else "")
    tok = len(think.split()) * 1.33; q_slots = [x for x in plan_fillers(rid, len(q_sp.split()), tok, False) if not (x[0].startswith("', right?'") and (task or NUMQ.search(qin) or re.search(r"(?i)\boption\b", qin)))]; a_slots = plan_fillers(rid, len(ans_sp.split()), tok, True)
    mc = None if task else split_mcq(q_sp)
    if mc:
        stem, opts = mc; mhint = re.sub(r";\s*ask it as[^;]*$", "", pick_open(rid, genders(rid)[0], stem)) + "; keep it the same question as written (same question word, which/what/why as in the original), only make it sound spoken"
        ss_, qst, qe = rewrite_q(stem, mhint, [x for x in q_slots if x[0].startswith(("'uh'", "'um'"))]); outs = [(l, rewrite_opt(t)) for l, t in opts]
        if not all(ok for _, (_, ok) in outs): qst = "failed"; qe = (qe or []) + ["an option could not be normalised"]
        qs = join_options(ss_, [(l, o) for l, (o, _) in outs], rid)
    else: qs, qst, qe = rewrite_q(qin, hint, q_slots) if a.question_style == "rewrite" else normalize(fix_turn("S1", qin))
    qs = fix_filler_pos(scrub(qs)); qs = re.sub(r"^((?:\[[^\]]*\]\s*)?)(?:Alright|All right|Actually|Right|Wait|Hold on)[,.]\s+(\S)", lambda m: m.group(1) + m.group(2).upper(), qs); qs = (qs[:1].upper() + qs[1:]) if qs else qs; ass, ast, ae = (lambda r3: (top_up(r3[0], a_slots, rid), r3[1], r3[2]))(rewrite_a(ans_sp, task, a_slots, rid, letter=answer_letter(ans_sp) if mc else None, opts=dict(mc[1]) if mc else None)) if a.answer_style == "rewrite" else normalize(ans); ass = re.sub(r"(?:(?<=[.!?] )|^)(h?)[Hh]mm?[,.]?\s+([a-z])", lambda m: m.group(2).upper(), scrub(ass)); ass = fix_filler_pos(ass); norm = dict(id=rid, question_style=a.question_style, question_spoken=qs, answer_spoken=ass, question_status=qst, answer_status=ast, errors=(qe + ae)[:8])
    files["3_normalized.json"] = norm
    if "failed" in (qst, ast): rec.update(status="excluded", reason="normalization_failed", question_status=qst, answer_status=ast); return rec, files
    qss, ass2 = clauses(sent2(qs)), thinking_fillers(sent2(ass), len(think.split()) * 1.33, rid)
    if not qss or not ass2: rec.update(status="excluded", reason="empty_after_normalization"); return rec, files
    qt = smooth_tags(tag_sents("user asking the assistant", qss, QTAG, QBANK), QBANK); at = smooth_tags(tag_sents("assistant answering", ass2, ATAG, ABANK), ABANK)
    utts, cue = build_utts(rid, insert(qss, qt, "every"), insert(ass2, at, a.density), len(think.split()))
    if a.formula_pieces: utts = merge_stub_pieces(add_formula_pieces(utts, rid))
    utts = to_rupees(dedupe_cue(vary_opener(vary_checkin(fix_mid_checkins(utts, rid), rid), rid)))
    fin = dict(id=rid, density=a.density, thinking_words=len(think.split()), thinking_cue=cue, fillers_plan=dict(question=[x for x, _ in q_slots], answer=[x for x, _ in a_slots]), utterances=utts)
    files["4_final_input.json"] = fin; rec.update(question_status=qst, answer_status=ast, sentences=len(ass2), tags_used=len(set(at))); return rec, files
# ---------------------------------------------------------------- source reading
SHK, SHN = map(int, a.shard.split("/")); assert 0 <= SHK < SHN and (SHN == 1 or a.sample == "first"), "--shard needs --sample first"
def src_path(): return f"{a.src_root.rstrip('/')}/{a.dataset}/{a.split}/raw_clean.jsonl"
def read_source(skip_refs):
    p = src_path()
    if a.sample == "first":
        if p.startswith("s3://"): pr = subprocess.Popen(["aws", "s3", "cp", "--only-show-errors", p, "-"], stdout=subprocess.PIPE, text=True, errors="replace", bufsize=1 << 20); f = pr.stdout
        else: pr = None; f = open(p, errors="replace")
        try:
            for i, line in enumerate(f):
                if i % SHN != SHK or f"row{i}" in skip_refs: continue
                yield f"row{i}", line
        finally:
            if pr: pr.kill()
        return
    rng = random.Random(a.seed); W = 8 << 20
    if p.startswith("s3://"):
        b, _, key = p[5:].partition("/"); size = json.loads(sh(["aws", "s3api", "head-object", "--bucket", b, "--key", key]).stdout)["ContentLength"]
    else: size = os.path.getsize(p)
    seen = set(skip_refs)
    while True:
        off = rng.randrange(size)
        if p.startswith("s3://"):
            tmp = f"{LOC}/_rng_{os.getpid()}.bin"; r = sh(["aws", "s3api", "get-object", "--bucket", b, "--key", key, "--range", f"bytes={off}-{min(size - 1, off + W)}", tmp])
            if r.returncode: continue
            data = open(tmp, "rb").read(); os.remove(tmp)
        else:
            with open(p, "rb") as f: f.seek(off); data = f.read(W)
        parts = data.split(b"\n")
        if len(parts) < 3: continue
        start = off + len(parts[0]) + 1; line = parts[1]; ref = f"off{start}"
        if ref in seen: continue
        seen.add(ref); yield ref, line.decode("utf-8", errors="replace")
# ---------------------------------------------------------------- voices / audio
def pools():
    d = {}
    for l in open(a.pools):
        if "=" in l: k, _, v = l.strip().partition("="); d[k] = v
    return d
POOLS = pools()
def genders(rid):
    h = int(hashlib.md5(rid.encode()).hexdigest(), 16); return ("M" if h % 2 else "F"), ("M" if (h >> 1) % 2 else "F")        # (assistant S2, user S1)
def render(batch, bdir):
    """batch: [(rid, files)] with 4_final_input.json. Renders by gender group so voices match the speaker gender. Returns {rid: audio folder}"""
    done = {}; grp = {}
    for rid, f in batch: grp.setdefault(genders(rid), []).append(rid)
    for (ag, cg), ids in grp.items():
        sd = f"{bdir}/src_{ag}{cg}"; od = f"{bdir}/aud_{ag}{cg}"; os.makedirs(sd, exist_ok=True)
        for rid in ids: json.dump(dict(ok=True, id=int(hashlib.md5(rid.encode()).hexdigest()[:6], 16), arc="chat", utterances=[{k: v for k, v in u.items() if k != "role"} for u in dict(batch)[rid]["4_final_input.json"]["utterances"]]), open(f"{sd}/{rid}.json", "w"), ensure_ascii=False)
        cmd = [sys.executable, f"{RENDER}/dialogues_to_audio.py", sd, od, "--servers", a.servers, "--python", PY, "--workers", str(a.workers), "--agent-voice", POOLS["AGENT_" + ag], "--customer-voice", POOLS["CUST_" + cg], "--out-pause", a.render_max_pause, "--out-keep", a.render_keep_pause]
        r = sh(cmd)
        if r.returncode: print("render failed:", (r.stdout + r.stderr)[-400:], flush=True)
        for rid in ids:
            if os.path.exists(f"{od}/{rid}/dialogue.wav"): done[rid] = f"{od}/{rid}"
    return done
# ---------------------------------------------------------------- main loop
def jl(p): return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def s3sync(local, dst): return sh(["aws", "s3", "sync", "--only-show-errors", "--exclude", "_work/*", local, dst]).returncode == 0
index_p = f"{LOC}/index.jsonl" if SHN == 1 else f"{LOC}/index.p{SHK}of{SHN}.jsonl"
if OUT_S3 and not os.path.exists(index_p): sh(["aws", "s3", "cp", "--only-show-errors", f"{S3DST}/index.jsonl", index_p])
idx = jl(index_p); skip = {r["source_ref"] for p in glob.glob(f"{LOC}/index*.jsonl") for r in jl(p)}; n_ok = sum(1 for r in idx if r["status"] == "ok" and r.get("audio")); next_id = max([len(idx)] + [int(m.group(1)) for r in idx for m in [re.search(r"_(\d+)$", r.get("id", ""))] if m]) + 1   # after the highest id used (streaming leaves gaps)
maxscan = a.max_scan or 6 * a.limit; t0 = time.time(); hours = sum(r.get("duration_s", 0) for r in idx) / 3600
print(f"{REL}: limit {a.limit}, already {n_ok} done, out {a.out}, llm {a.llm_url}, servers {a.servers}, python {PY}", flush=True)
src_iter = read_source(skip); scanned = len(idx)
def save_text_row(rec, files, fidx):
    """text-only: write one finished row (its files + one index line) as soon as it is done"""
    global n_ok
    if files:
        d = f"{LOC}/{rec['id']}"; os.makedirs(d, exist_ok=True)
        for fn, obj in files.items(): json.dump(obj, open(f"{d}/{fn}", "w"), ensure_ascii=False, indent=1)
        if rec["status"] == "ok": rec.update(status="no_audio", reason="audio_skipped"); n_ok += 1
    fidx.write(json.dumps(rec, ensure_ascii=False) + "\n"); fidx.flush()
STREAM = a.no_audio and not OUT_S3   # text-only to a local folder: no batches, keep llm_workers rows in flight all the time
if STREAM:
    def target(): return a.llm_workers if not a.llm_url_file else max(8, -(-a.rows_per_server * len(LLM_URLS) // SHN))
    with cf.ThreadPoolExecutor(max(a.llm_workers, 40000 if a.llm_url_file else 0)) as ex, open(index_p, "a") as fidx:
        import queue; doneq = queue.Queue(); inflight = 0; done_n = 0; last = time.time(); src_done = False   # finished rows arrive on a queue (cf.wait over thousands of futures is O(n) per call)
        while True:
            with _URL_LOCK: _refresh_urls()
            while not src_done and inflight < target() and n_ok < a.limit and scanned < maxscan:
                try: ref, line = next(src_iter)
                except StopIteration: src_done = True; break
                rid = f"{a.dataset.replace('_', '').replace('-', '')[:10]}_{a.split}_" + (f"r{int(ref[3:]):07d}" if SHN > 1 else f"{next_id:06d}")   # shards: id from the source row number (unique across processes)
                ex.submit(process, (ref, rid, line)).add_done_callback(doneq.put); inflight += 1; next_id += 1; scanned += 1
            if not inflight: break
            try: fu = doneq.get(timeout=30)
            except queue.Empty: continue
            while True:
                rec, files = fu.result(); save_text_row(rec, files, fidx); done_n += 1; inflight -= 1
                try: fu = doneq.get_nowait()
                except queue.Empty: break
            if time.time() - last > 120:
                last = time.time(); print(f"[{time.time() - t0:.0f}s] read {scanned}, finished {done_n} this run, in flight {inflight}/{target()}, servers {len(LLM_URLS)}, text rows ok {n_ok}", flush=True)
        print(f"[{time.time() - t0:.0f}s] read {scanned}, finished {done_n} this run, text rows ok {n_ok}", flush=True)
else:
  with cf.ThreadPoolExecutor(a.llm_workers) as ex:
      while n_ok < a.limit and scanned < maxscan:
          items = []
          for _ in range(a.batch):
              try: ref, line = next(src_iter)
              except StopIteration: break
              items.append((ref, f"{a.dataset.replace('_', '').replace('-', '')[:10]}_{a.split}_{next_id:06d}", line)); next_id += 1; scanned += 1
          if not items: break
          res = list(ex.map(process, items)); batch = [(r["id"], f) for r, f in res if r["status"] == "ok" and f and "4_final_input.json" in f]
          room = a.limit - n_ok; keep = {rid for rid, _ in batch[:max(room, 0)]}; batch = [(rid, f) for rid, f in batch if rid in keep]
          bdir = f"{a.work}/batch_{os.getpid()}"; shutil.rmtree(bdir, ignore_errors=True); os.makedirs(bdir)
          auds = render(batch, bdir) if (batch and not a.no_audio) else {}
          for rec, files in res:
              if not files: continue
              d = f"{LOC}/{rec['id']}"
              if rec["status"] == "ok" and rec["id"] not in keep: rec.update(status="not_rendered", reason="over_limit"); continue
              os.makedirs(d, exist_ok=True)
              for fn, obj in files.items(): json.dump(obj, open(f"{d}/{fn}", "w"), ensure_ascii=False, indent=1)
              if rec["id"] in auds:
                  for fn in ("dialogue.wav", "dialogue_mono.wav", "timeline.json"): shutil.copy(f"{auds[rec['id']]}/{fn}", f"{d}/{fn}")
                  tl = json.load(open(f"{d}/timeline.json")); rec.update(audio=True, duration_s=tl.get("duration_s"), voices=[tl["timeline"][0].get("persona_ref"), tl["timeline"][1].get("persona_ref")]); n_ok += 1; hours += tl.get("duration_s", 0) / 3600
              elif rec["status"] == "ok":
                  rec.update(status="no_audio", reason="render_failed" if not a.no_audio else "audio_skipped")
                  if a.no_audio: n_ok += 1                     # text-only runs count finished text rows toward --limit
          with open(index_p, "a") as f:
              for rec, _ in res: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
          shutil.rmtree(bdir, ignore_errors=True)
          if OUT_S3 and s3sync(LOC, S3DST) and not a.keep_local:
              for rec, _ in res: shutil.rmtree(f"{LOC}/{rec['id']}", ignore_errors=True)
          print(f"[{time.time() - t0:.0f}s] scanned {scanned}, with audio {n_ok}/{a.limit}, {hours:.2f} h", flush=True)
rows = jl(index_p); from collections import Counter
summ = dict(dataset=a.dataset, split=a.split, rows_read=len(rows), status=dict(Counter(r["status"] for r in rows)), reasons=dict(Counter(r["reason"] for r in rows if r.get("reason"))), dialogues_with_audio=sum(1 for r in rows if r.get("audio")), audio_hours=round(sum(r.get("duration_s", 0) for r in rows) / 3600, 3), question_style=a.question_style, density=a.density, max_words=a.max_words, sample=a.sample, seed=a.seed)
json.dump(summ, open(f"{LOC}/summary.json", "w"), indent=1)
with open(f"{LOC}/manifest.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["id", "source_ref", "status", "reason", "duration_s", "voice_user", "voice_assistant", "question_words", "answer_words"])
    for r in rows: w.writerow([r["id"], r["source_ref"], r["status"], r.get("reason", ""), r.get("duration_s", ""), *(r.get("voices") or ["", ""])[::-1][::-1], r.get("question_words", ""), r.get("answer_words", "")])
if OUT_S3: s3sync(LOC, S3DST)
print(json.dumps(summ), flush=True); print("PIPELINE_DONE", flush=True)
