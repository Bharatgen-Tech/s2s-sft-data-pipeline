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
INS = os.environ.get("INS", "/fsx/speech_data/team_folders/dhruv.patil/insurance_gen")      # folder with dialogues_to_audio.py, drama3_render.py, reassemble.py, leadin.py, voice_registry.jsonl
try: import requests
except ImportError: sys.exit("needs the python 'requests' package")
try: from num2words import num2words
except ImportError: sys.exit("needs num2words: pip install -r qna_sft/requirements.txt")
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
ap.add_argument("--density", choices=["start", "change", "every"], default="change", help="emotion tags in the answer: first sentence only / at tone shifts (default) / every sentence")
ap.add_argument("--llm-url", default="http://localhost:8000/v1/chat/completions"); ap.add_argument("--llm-model", default="openai/gpt-oss-120b"); ap.add_argument("--llm-workers", type=int, default=32)
ap.add_argument("--servers", default="url:http://127.0.0.1:8023", help="Drama 3 servers for dialogues_to_audio.py, e.g. url:http://h:8191,http://h:8192"); ap.add_argument("--python", default="", help="python with numpy/soundfile/scipy/requests for the renderer")
ap.add_argument("--pools", default=os.path.join(H, "..", "configs", "voice_pools.env")); ap.add_argument("--workers", type=int, default=16, help="renderer threads per server"); ap.add_argument("--batch", type=int, default=100, help="dialogues per text->audio->upload batch")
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
    t = re.sub(r"^\s*```[\w+-]*\s*$", "", t, flags=re.M); t = re.sub(r"\*\*|__(?=\w)|(?<=\w)__|^\s{0,3}#{1,6}\s+|^\s*>\s+", "", t, flags=re.M)
    t = re.sub(r"(?<![\w*])\*(?=\S)([^*\n]{1,80}?)(?<=\S)\*(?![\w*])", r"\1", t); t = re.sub(r"`([^`\n]*)`", r"\1", t).replace("`", "")
    t = re.sub(r"^\s*(\d+[.)]|[-•*])\s+", "", t, flags=re.M); return re.sub(r"\s+", " ", t).strip()
def english(t):
    l = sum(c.isalpha() for c in t); n = sum(c.isascii() and c.isalpha() for c in t); return l >= 8 and n / max(l, 1) > 0.97
CODE = re.compile(r"\bdef \w+\(|\bimport \w+|#include|\bfunction\s*\w*\(|console\.log|\bpublic (static|class)|=>|\bSELECT\b.*\bFROM\b|<\/?\w+>|\w+\(\)\s*\{|\bfrom \w+ import\b|\bclass \w+[:(]")
# ---------------------------------------------------------------- gpt-oss
def llm(system, user, mt=2500):
    for t in range(4):
        try:
            r = requests.post(a.llm_url, json=dict(model=a.llm_model, messages=[{"role": "system", "content": system}, {"role": "user", "content": user}], reasoning_effort="low", max_tokens=mt, temperature=0.0), timeout=180).json()
            c = r["choices"][0]["message"]["content"]
            if c: return c.strip()
        except Exception: time.sleep(2)
    return None
NORM_SYS = ("You prepare text to be read aloud by a text-to-speech voice. Rewrite the given text exactly as a clear human would SAY it. "
"Rules: write every number, amount, date, percentage, unit, fraction, symbol and formula in plain spoken English words (no digits, no symbols). "
"Math: a fraction a/b or \\frac{a}{b} -> 'a over b' (or 'one half', 'three quarters' for simple ones); \\sqrt{x} -> 'the square root of x'; x^2 -> 'x squared'; x^3 -> 'x cubed'; x^n -> 'x to the power n'; degrees -> 'degrees' ('forty five degrees', 'degrees Celsius'); = -> 'equals'; x -> times; / between numbers in a division -> 'divided by'; <= -> 'less than or equal to'; Greek letters by name; integral, sum, limit etc spoken naturally; read subscripts like 'x sub one'. "
"Currency: $1,500 -> 'one thousand five hundred dollars'; 20% -> 'twenty percent'; units expanded (kg -> kilograms, m/s -> meters per second). "
"Identifiers and code: read names naturally, say punctuation only when it matters. Do not say 'open parenthesis' unless needed to be unambiguous. "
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
def check(orig, new):
    e = []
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
OPEN = ["start directly with the question or request (no greeting)", "start with 'Quick question,'", "start with 'So,'", "start with 'Okay so,'", "start with 'Hi,'", "start with 'I was wondering,'", "start with 'Um,'", "start with 'Hmm,'", "start with 'Hey there,'", "start with 'Excuse me,'", "start with 'I need some help,'", "start with 'Alright,'", "start directly with the question or request (no greeting)", "start with 'Hello,'"]
RW = ("You turn a written question or task into what a real person would SAY out loud when asking an AI assistant, as a natural spoken question. "
"Rules: 1) Keep EVERY fact, number, name, option, condition and constraint of the original; add no new facts and never answer it. "
"2) Sound like a person talking: first person, contractions, short sentences, a natural opening (vary it as the style note says), and it must end by actually asking (a question or a clear request like 'can you help me with this?'). "
"3) Write ALL numbers, amounts, symbols, units, percentages, math and formulas as spoken English words (no digits, no symbols, ASCII letters and basic punctuation only; say 'x squared', 'over', 'square root of', 'degrees', 'equals' etc). "
"4) For multiple-choice questions read the options out as 'option A, ...'. For code or data, describe it in words briefly without reading symbols. "
"5) Keep it about the same length as the original (at most 1.6 times longer). Output ONLY the spoken question.")
def words(t): return {w for w in re.findall(r"[a-z]{4,}", t.lower())}
def rewrite_q(q, k):
    hint = OPEN[k % len(OPEN)]; msg = q + "\n\n[Style note: " + hint + ".]"; best = None
    for t in range(3):
        o = llm(RW, msg, 2000)
        if not o: continue
        o = asc(re.sub(r"\s+", " ", o)); e = check(q, o); ow = words(q)
        if ow and len(ow & words(o)) / len(ow) < 0.6: e.append("too many original words are missing; keep all the content")
        if len(o.split()) > 1.8 * len(q.split()) + 12: e.append("too long; at most 1.6 times the original")
        if not e: return o, "ok", []
        best = (o, e); msg = q + "\n\n[Style note: " + hint + ".]\n[Previous attempt problems: " + "; ".join(e) + ". Fix them; output only the spoken question.]"
    return (best[0] if best else q), "failed", (best[1] if best else ["no output"])
ABANK = "calm warm friendly clear confident thoughtful curious interested focused patient explanatory encouraging reassuring serious careful cautious measured gentle attentive engaged satisfied pleased puzzled hopeful eager polite direct playful skeptical inquisitive expectant steady kind bright analytical precise helpful apologetic sympathetic conclusive enthusiastic relaxed amused determined".split()
QBANK = "curious puzzled hopeful eager worried anxious uncertain hesitant casual friendly excited impatient frustrated confused polite earnest interested thoughtful surprised amused determined tentative stressed relieved focused".split()
ATAG = ("You choose a delivery/emotion tag for every sentence of a spoken text so a speech model can act it naturally. You get the speaker role, and the sentences numbered from 0. "
"Return ONLY JSON: {\"tags\":[\"tag0\",\"tag1\",...]} with exactly one tag per sentence. Each tag is 1 to 3 words from this list, separated by commas: " + ", ".join(ABANK) + ". "
"Match the content: an answer's first sentence is calm/confident/warm; explanation steps are explanatory/clear/patient; caveats are careful/cautious; the final conclusion is confident/satisfied; a closing offer to help is warm/friendly. Change the tag when the content shifts and keep it the same when it does not. "
"Do not use the same tag as the sentence right before it unless the content truly continues the same way. Never repeat one tag more than a quarter of the time overall (for texts of 6 or more sentences, use at least 4 different tags). Do not quote or change the sentences.")
QTAG = ("You choose a vivid speaking-style tag for every sentence of what a PERSON says when asking an AI assistant for help, so a speech model can act it with real feeling. "
"Return ONLY JSON: {\"tags\":[\"tag0\",\"tag1\",...]} exactly one tag per sentence. Each tag is 1 to 3 words from this list, separated by commas: " + ", ".join(QBANK) + ". "
"Think about who is asking and why and show it; the last sentence should lift with curiosity, hope or urgency. Vary the tags, use 3+ different tags when there are 3+ sentences, avoid plain 'calm'. Never change the sentences.")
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
def insert(ss, tags, mode):
    out = []; prev = None; last = -9
    for i, (s, t) in enumerate(zip(ss, tags)):
        sp = (mode == "change" and (i == 0 or (t != prev and i - last >= 3)))
        if sp: last = i
        out.append(f"[{t}] {s}" if (mode == "every" or sp or (mode == "start" and i == 0)) else s); prev = t
    return " ".join(out)
# ---------------------------------------------------------------- one source row -> text stages
def process(item):
    ref, rid, line = item; rec = dict(id=rid, source_ref=ref, dataset=a.dataset, split=a.split)
    try: m = json.loads(line)["messages"]
    except Exception: rec.update(status="skipped", reason="bad_json"); return rec, None
    u = next((x for x in m if x.get("role") == "user"), None); asst = next((x for x in m if x.get("role") == "assistant"), None)
    if not u or not asst: rec.update(status="skipped", reason="no_user_or_assistant"); return rec, None
    raw_q, raw_a = str(u.get("content", "")), str(asst.get("content", "")); think = ""
    if "</think>" in raw_a: think, _, body = raw_a.partition("</think>"); think = think.replace("<think>", "").strip()
    else: body = raw_a
    src = dict(id=rid, source_ref=ref, dataset=a.dataset, split=a.split, source_file=f"{a.src_root.rstrip('/')}/{a.dataset}/{a.split}/raw_clean.jsonl", messages=[dict(role="user", content=raw_q), dict(role="assistant", content=raw_a)])
    q = clean(fix_turn("S1", clean(raw_q) or ""), False); ans = clean(fix_turn("S2", clean(body) or ""), False); why = []
    if "<think>" in raw_a and "</think>" not in raw_a: why.append("unterminated_think")
    if not q or not english(q) or len(q.split()) < 2: why.append("question_not_english_or_empty")
    if not ans or not english(ans): why.append("answer_not_english_or_empty")
    if CODE.search(raw_q) or CODE.search(body): why.append("code")
    if a.max_words and ((q and len(q.split()) > a.max_words) or (ans and len(ans.split()) > a.max_words)): why.append(f"longer_than_{a.max_words}_words")
    filt = dict(id=rid, question=q, answer=ans, thinking=think, thinking_words=len(think.split()), kept=not why, excluded_because=why)
    files = {"1_source.json": src, "2_filtered.json": filt}; rec.update(status="excluded" if why else "ok", reason=",".join(why), question_words=len((q or "").split()), answer_words=len((ans or "").split()))
    if why: return rec, files
    k = int(hashlib.md5(rid.encode()).hexdigest(), 16)
    qs, qst, qe = rewrite_q(q, k) if a.question_style == "rewrite" else normalize(fix_turn("S1", q))
    ass, ast, ae = normalize(ans); norm = dict(id=rid, question_style=a.question_style, question_spoken=qs, answer_spoken=ass, question_status=qst, answer_status=ast, errors=(qe + ae)[:8])
    files["3_normalized.json"] = norm
    if "failed" in (qst, ast): rec.update(status="excluded", reason="normalization_failed", question_status=qst, answer_status=ast); return rec, files
    qss, ass2 = sent2(qs), sent2(ass)
    if not qss or not ass2: rec.update(status="excluded", reason="empty_after_normalization"); return rec, files
    qt = tag_sents("user asking the assistant", qss, QTAG, QBANK); at = tag_sents("assistant answering", ass2, ATAG, ABANK)
    fin = dict(id=rid, density=a.density, utterances=[dict(speaker="S1", role="user", text=insert(qss, qt, "every"), emotion="neutral", kind="turn", pause_ms=300), dict(speaker="S2", role="assistant", text=insert(ass2, at, a.density), emotion="neutral", kind="turn", pause_ms=300)])
    files["4_final_input.json"] = fin; rec.update(question_status=qst, answer_status=ast, sentences=len(ass2), tags_used=len(set(at))); return rec, files
# ---------------------------------------------------------------- source reading
def src_path(): return f"{a.src_root.rstrip('/')}/{a.dataset}/{a.split}/raw_clean.jsonl"
def read_source(skip_refs):
    p = src_path()
    if a.sample == "first":
        if p.startswith("s3://"): pr = subprocess.Popen(["aws", "s3", "cp", "--only-show-errors", p, "-"], stdout=subprocess.PIPE, text=True, errors="replace", bufsize=1 << 20); f = pr.stdout
        else: pr = None; f = open(p, errors="replace")
        try:
            for i, line in enumerate(f):
                if f"row{i}" in skip_refs: continue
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
        cmd = [sys.executable, f"{INS}/dialogues_to_audio.py", sd, od, "--servers", a.servers, "--python", PY, "--workers", str(a.workers), "--agent-voice", POOLS["AGENT_" + ag], "--customer-voice", POOLS["CUST_" + cg]]
        r = sh(cmd)
        if r.returncode: print("render failed:", (r.stdout + r.stderr)[-400:], flush=True)
        for rid in ids:
            if os.path.exists(f"{od}/{rid}/dialogue.wav"): done[rid] = f"{od}/{rid}"
    return done
# ---------------------------------------------------------------- main loop
def jl(p): return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def s3sync(local, dst): return sh(["aws", "s3", "sync", "--only-show-errors", "--exclude", "_work/*", local, dst]).returncode == 0
index_p = f"{LOC}/index.jsonl"
if OUT_S3 and not os.path.exists(index_p): sh(["aws", "s3", "cp", "--only-show-errors", f"{S3DST}/index.jsonl", index_p])
idx = jl(index_p); skip = {r["source_ref"] for r in idx}; n_ok = sum(1 for r in idx if r["status"] == "ok" and r.get("audio")); next_id = len(idx) + 1
maxscan = a.max_scan or 6 * a.limit; t0 = time.time(); hours = sum(r.get("duration_s", 0) for r in idx) / 3600
print(f"{REL}: limit {a.limit}, already {n_ok} done, out {a.out}, llm {a.llm_url}, servers {a.servers}, python {PY}", flush=True)
src_iter = read_source(skip); scanned = len(idx)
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
            elif rec["status"] == "ok": rec.update(status="no_audio", reason="render_failed" if not a.no_audio else "audio_skipped")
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
