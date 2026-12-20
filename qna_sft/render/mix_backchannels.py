#!/usr/bin/env python3
"""Add student backchannels to a rendered teacher answer (no TTS of the dialogue again).
  mix_backchannels.py <base_dir with dialogue.wav + timeline.json> <bank_dir with dialogue.wav + timeline.json> <out_prefix> --placement pause|overlap_end|mid|mix --types nonword,words,reactions [--rate 6] [--seed 0]
Placement:
  pause        in the teacher's pause after a phrase (starts 0.12 s after the phrase ends); if the clip does not fit, the pause is lengthened
  overlap_end  starts 0.1-0.3 s before the teacher's phrase ends (overlaps the phrase tail, like a listener anticipating the end)
  mid          inside the teacher's phrase, at the quietest point 40-80 % through it (a listener nodding along while the teacher talks)
  mix          per backchannel: 50 % pause, 30 % overlap_end, 20 % mid
Rate: backchannels per minute of teacher speech (only answers over 15 s; none in the first 3 s or after the last phrase; at least 5 s apart).
'reactions' ('oh', 'got it', 'ah, makes sense') go after phrases that state a result when possible.
Output: <out_prefix>.wav (stereo: student left, teacher right), <out_prefix>_mono.wav, <out_prefix>.txt (what was placed where)."""
import argparse, json, random, re, numpy as np, soundfile as sf
ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("bank"); ap.add_argument("out")
ap.add_argument("--placement", default="mix"); ap.add_argument("--types", default="nonword,words,reactions"); ap.add_argument("--rate", type=float, default=6.0)
ap.add_argument("--seed", type=int, default=0); ap.add_argument("--gain", type=float, default=0.75, help="backchannels are a little softer than the student's turns")
ap.add_argument("--diverse", action="store_true", help="sample rate, spacing, loudness and timing per conversation (seeded) instead of fixed values")
a = ap.parse_args(); SR = 24000; r = random.Random(a.seed)
SPACE, D0, D1, TAIL = 5.0, .12, .12, .15
if a.diverse:                                                                  # centred on the version the user liked (rate 7.2, gain 0.78, spacing 5 s, delay 0.12-0.28 s), with a small spread
    a.rate = 0.0 if r.random() < 0.05 else round(r.uniform(5.5, 8.5), 1)       # 5% of conversations: the listener stays silent
    a.gain = round(r.uniform(0.70, 0.85), 2); SPACE = r.uniform(4.5, 6.0)
    D0, D1 = sorted([r.uniform(0.08, 0.15), r.uniform(0.22, 0.32)])              # delay after the teacher stops: drawn per backchannel from [D0, D1]
RES = re.compile(r"(?i)\b(so the answer|the answer is|which means|that's why|therefore|works out|so we get|in short|that is why)\b")       # a conclusion/insight
SURPRISE = re.compile(r"(?i)\b(trap|mistake|common error|actually|turns out|surprising|counterintuitive|not what|rather than|instead of|careful)\b")
SETUP = re.compile(r"(?i)\b(let|suppose|assume|say|denote|call|given|first|start)\b")
# which phrases fit which moment (a listener does not say "Oh" to "let x be the price")
FIT = {"setup": ["Okay.", "Mm-hmm.", "Uh-huh."], "step": ["Mm-hmm.", "Mm.", "Uh-huh.", "Right."],
       "result": ["Got it.", "Right.", "I see.", "Ah, makes sense.", "Okay."], "surprise": ["Oh.", "Oh, okay.", "I see."]}
PRIO = {"result": 0, "surprise": 0, "setup": 1, "step": 2}
def kind(t):
    t = re.sub(r"\[[^\]]*\]\s*", "", t)
    if SURPRISE.search(t): return "surprise"
    if RES.search(t) or re.search(r"(?i)\bso [a-z] (equals|is)\b", t): return "result"
    if SETUP.search(t): return "setup"
    return "step"
LEADIN = re.compile(r"(?i)^(?:\w+,?\s+){0,3}(let's see|let me (?:see|think|check|explain)|here's how|good question|okay,? so|sure,? here)\b[^.]{0,40}[.!]?$")      # a lead-in, not content
def complete(t):                       # only react after a full clause, never after a fragment like "Handbag" or "Total:"
    t = re.sub(r"\[[^\]]*\]\s*", "", t).strip(); return len(t.split()) >= 5 and t[-1:] in ".;!" and not LEADIN.search(re.split(r"(?<=[.!?])\s+", t)[-1])          # full sentence ends only (not commas, not questions)

def load(d):
    w, sr = sf.read(f"{d}/dialogue.wav", dtype="float32"); assert sr == SR; return w, json.load(open(f"{d}/timeline.json"))["timeline"]

# ---- backchannel clips from the bank (student channel = left)
bw, btl = load(a.bank); clips = {}
for u in btl:
    if u["speaker"] != "S1": continue
    txt = re.sub(r"\[[^\]]*\]\s*", "", u["text"]).strip(); s, e = int(u["start"] * SR), int(u["end"] * SR)
    c = bw[s:e, 0].copy(); nz = np.where(np.abs(c) > 0.01)[0]
    if len(nz): c = c[max(0, nz[0] - 240): nz[-1] + 480]                 # trim to the voiced part (+10/20 ms)
    f = min(240, len(c) // 4); c[:f] *= np.linspace(0, 1, f); c[-f:] *= np.linspace(1, 0, f)
    if len(c) / SR > 0.55 + 0.35 * len(txt.split()): continue                    # a run-on or looping take (seen: a 46 s 'Oh.') is not used
    clips.setdefault(txt, []).append(c * a.gain)
BANK = json.load(open(__file__.rsplit("/", 1)[0] + "/bank_phrases.json"))
want = [t.strip() for t in a.types.split(",")]
pool = {t: [p for _, p in BANK[t] if p in clips] for t in want}

# ---- teacher phrases (answer only = S2 utterances after the student's question)
w, tl = load(a.base); S, T = w[:, 0].copy(), w[:, 1].copy()
ph = [u for u in tl if u["speaker"] == "S2"]
ans_start, ans_end = ph[0]["start"], ph[-1]["end"]; talk = sum(u["end"] - u["start"] for u in ph)
n = int(round(a.rate * talk / 60)) if ans_end - ans_start > 15 else 0
CK = re.compile(r"(?i)\?\s*$")
cand = [i for i, u in enumerate(ph[:-1]) if u["end"] - ans_start > 3 and complete(u["text"]) and not CK.search(ph[i + 1]["text"])]     # not right before the check-in question
r.shuffle(cand); chosen = []
for i in sorted(cand, key=lambda i: (PRIO[kind(ph[i]["text"])], r.random())):          # meaningful points first: results, then setups, then steps
    if all(abs(ph[i]["end"] - ph[j]["end"]) >= SPACE for j in chosen): chosen.append(i)
    if len(chosen) >= n: break
chosen.sort()

def quiet_point(s, e):
    """quietest 60 ms of the teacher channel between s and e (samples)"""
    fr = int(.06 * SR); best = None
    for k in range(s, max(s + 1, e - fr), fr // 2):
        en = float(np.sqrt(np.mean(T[k:k + fr] ** 2))) if k + fr <= len(T) else 1
        if best is None or en < best[0]: best = (en, k + fr // 2)
    return best[1]

plan, shift, ins, events = [], 0, [], []   # ins: (original time where silence was inserted, seconds) so the final timeline can be written
for i in chosen:
    u = ph[i]; pl = a.placement if a.placement != "mix" else r.choices(["pause", "overlap_end", "mid"], [50, 30, 20])[0]
    k = kind(u["text"]); ok = [p for t in want for p in pool.get(t, []) if p in FIT[k]] or [p for t in want for p in pool.get(t, []) if p in FIT["step"]]
    if not ok: continue
    ok = [x for x in ok if not plan or x not in plan[-1]] or ok                          # never the same phrase twice in a row
    p = r.choice(ok); typ = next(t for t in want if p in pool.get(t, [])); c = r.choice(clips[p])
    ps, pe = int(u["start"] * SR) + shift, int(u["end"] * SR) + shift; nxt = int(ph[i + 1]["start"] * SR) + shift
    if pl == "pause":
        st = pe + int(r.uniform(D0, D1) * SR); need = st + len(c) + int(r.uniform(.12, .3) * SR) - nxt
        if need > 0:                                                           # lengthen the pause: insert silence in both channels
            S = np.concatenate([S[:nxt], np.zeros(need, np.float32), S[nxt:]]); T = np.concatenate([T[:nxt], np.zeros(need, np.float32), T[nxt:]]); shift += need; ins.append((ph[i + 1]["start"], need / SR))
    elif pl == "overlap_end": st = pe - int(r.uniform(.1, .3) * SR)
    else: st = quiet_point(ps + int(.4 * (pe - ps)), ps + int(.8 * (pe - ps))) - len(c) // 3
    if len(S) < st + len(c): S = np.concatenate([S, np.zeros(st + len(c) - len(S), np.float32)]); T = np.concatenate([T, np.zeros(st + len(c) - len(T), np.float32)])
    S[st:st + len(c)] += c; ut = re.sub(r"\[[^\]]*\]\s*", "", u["text"])[-60:]; events.append(dict(speaker="S1", kind="backchannel", text=p, type=typ, moment=k, placement=pl, start=round(st / SR, 3), end=round((st + len(c)) / SR, 3), after_text=re.sub(r"\[[^\]]*\]\s*", "", u["text"])[-80:])); plan.append(f"{st / SR:7.2f}s  {pl:11s} {k}/{typ} '{p}'  after/inside: ...{ut}")

out = np.stack([S, T], 1); out /= max(1.0, float(np.abs(out).max()))
sf.write(a.out + ".wav", out, SR); sf.write(a.out + "_mono.wav", out.mean(1), SR)
open(a.out + ".txt", "w").write(f"placement={a.placement} types={a.types} rate={a.rate}/min gain={a.gain} spacing>={SPACE:.1f}s delay={D0:.2f}-{D1:.2f}s  teacher talk {talk:.0f}s -> {len(plan)} backchannels\n" + "\n".join(plan) + "\n")
off = lambda t: sum(l for t0, l in ins if t >= t0 - 1e-6)
final = [dict(u, start=round(u["start"] + off(u["start"]), 3), end=round(u["end"] + off(u["start"]), 3)) for u in tl]
json.dump(dict(duration_s=round(len(out) / SR, 2), backchannel_settings=dict(placement=a.placement, types=a.types, rate_per_min=a.rate, gain=a.gain, min_spacing_s=round(SPACE, 2), delay_s=[round(D0, 3), round(D1, 3)], seed=a.seed),
               timeline=final, backchannels=events), open(a.out + ".json", "w"), ensure_ascii=False, indent=1)
print(a.out, len(plan), "backchannels")
