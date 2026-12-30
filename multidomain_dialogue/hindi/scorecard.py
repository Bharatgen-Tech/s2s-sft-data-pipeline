"""Compact automatic scorecard for a folder of gen_dom.py dialogues. Usage: python scorecard.py DIR [DIR...]"""
import json, glob, sys, re, collections, itertools
D = [json.load(open(f)) for d in sys.argv[1:] for f in sorted(glob.glob(f"{d}/*.json"))]
C = collections.Counter; pct = lambda a, b: f"{100 * a / max(1, b):.0f}%"
ok = [d for d in D if d["status"] == "pass"]
print(f"dialogues {len(D)} | pass {len(ok)} ({pct(len(ok), len(D))}) | turns avg {sum(len(d['utterances']) for d in D) / max(1, len(D)):.1f} | secs avg {sum(d['secs'] for d in D) / max(1, len(D)):.0f}")
byd = C(d["card"]["domain"] for d in D); okd = C(d["card"]["domain"] for d in ok)
print("pass by domain:", ", ".join(f"{k} {okd[k]}/{v}" for k, v in byd.items()))
print("fail reasons:", dict(C(r.get("type") for d in D if d["status"] != "pass" for r in d["review"])),
      "| rule-left:", sum(1 for d in D if d["status"] != "pass" and not d["review"]))
# realism (on passing dialogues)
U = [(d, u) for d in ok for u in d["utterances"]]; cal = [u for d, u in U if u["spk"] == "S1"]; agt = [u for d, u in U if u["spk"] == "S2"]
dis = sum(1 for u in cal if re.search(r"\b(um|uh|I mean|wait,? no|sorry,? I|actually,? no)\b|\b(\w+),? \1\b", u["text"], re.I))
pos = sum(1 for d, u in U if u["emotion"] in ("happy", "relieved", "grateful", "excited"))
thanks_end = sum(1 for d in ok if re.search(r"\bthank", " ".join(u["text"] for u in d["utterances"][-2:]), re.I))
hon = sum(1 for u in agt if re.search(r"\b(sir|ma'?am)\b", u["text"], re.I))
print(f"realism: caller disfluent turns {pct(dis, len(cal))} (target 15-30) | positive turns {pct(pos, len(U))} (<=10) | thanks in last 2 turns {pct(thanks_end, len(ok))} (<=50) | agent sir/ma'am turns {pct(hon, len(agt))}")
print(f"events: cut-ins {sum(u['interrupts'] for d, u in U)} in {sum(1 for d in ok if any(u['interrupts'] for u in d['utterances']))} dialogues | backchannels {sum(len(u.get('backchannels', [])) for d, u in U)}")
# diversity
w = lambda t: re.findall(r"[a-z']+", t.lower())
bi = [tuple(x) for d, u in U for x in zip(w(u["text"]), w(u["text"])[1:])]
print(f"diversity: distinct-2 {len(set(bi)) / max(1, len(bi)):.2f}")
for name, sel in (("openings", lambda d: d["utterances"][0]["text"]), ("caller first lines", lambda d: next((u["text"] for u in d["utterances"] if u["spk"] == "S1"), "")),
                  ("last lines", lambda d: d["utterances"][-1]["text"])):
    top = C(" ".join(w(sel(d))[:3]) for d in ok).most_common(3); print(f"  top {name}:", "; ".join(f"'{k}' {pct(v, len(ok))}" for k, v in top))
ag3 = C(" ".join(w(u["text"])[:2]) for u in agt).most_common(4); print("  top agent turn starts:", "; ".join(f"'{k}' {pct(v, len(agt))}" for k, v in ag3))
sh = lambda d: {tuple(x) for u in d["utterances"] for x in zip(w(u["text"]), w(u["text"])[1:], w(u["text"])[2:])}
S = [sh(d) for d in ok]; js = [len(a & b) / max(1, len(a | b)) for a, b in itertools.combinations(S, 2)]
print(f"  max pairwise 3-gram Jaccard {max(js, default=0):.2f} (near-dup if >0.5)")
# coverage of planned labels (all dialogues)
for k in ("interaction_type", "length_band", "outcome", "caller_behaviour", "code_switch", "barge_in", "abstention", "context_switch"):
    print(f"  {k}:", dict(C(d["card"][k] for d in ok)))
