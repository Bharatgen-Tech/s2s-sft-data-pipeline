"""Corpus-level audit of passing dialogues (27 Dec): patterns no single-dialogue judge can see. Usage: python corpus_audit.py DIR"""
import json, glob, re, sys, collections, statistics as st
sys.path.insert(0, "/nvme/dhruv.patil_text_data/multidomain_night/code"); from pools import HINDI_SENTENCE_WORDS, DISCOURSE
D = [d for f in glob.glob(sys.argv[1] + "/*/*.json") for d in [json.load(open(f))] if d["status"] == "pass"]
N = len(D); print("passing dialogues", N); C = collections.Counter
def top(c, k=6): return ", ".join(f"{x!r} {v*100/N:.0f}%" for x, v in c.most_common(k))
op = C(" ".join(re.findall(r"[a-z']+", d["utterances"][0]["text"].lower())[:3]) for d in D); print("openings (first 3 words):", top(op))
cl = C(" ".join(re.findall(r"[a-z']+", d["utterances"][-1]["text"].lower())[:3]) for d in D); print("closings (first 3 words):", top(cl))
STOCK = ["i understand", "rest assured", "no worries", "thank you so much", "i apologize", "i apologise", "for the inconvenience", "is there anything else", "have a great day", "take care", "don't worry", "do not worry", "sorry to hear", "i completely", "happy to help"]
sc = C(s for d in D for s in STOCK if any(s in u["text"].lower() for u in d["utterances"])); print("stock phrases (% of talks):", top(sc, 10))
g4 = C(); 
for d in D:
    seen = set()
    for u in d["utterances"]:
        w = re.findall(r"[a-z']+", u["text"].lower()); seen |= {" ".join(w[i:i + 4]) for i in range(len(w) - 3)}
    g4.update(seen)
print("4-grams in >3% of talks:", [(x, round(v * 100 / N)) for x, v in g4.most_common(15) if v / N > .03])
nm = C(d["card"]["caller"]["name"].split()[0] for d in D) + C(d["card"]["agent"]["name"].split()[0] for d in D); print("names most used:", nm.most_common(8))
L = [len(u["text"].split()) for d in D for u in d["utterances"]]; print("turn words median", st.median(L), "| 1-3 word turns", f"{sum(l <= 3 for l in L)*100/len(L):.0f}%", "| >30 words", f"{sum(l > 30 for l in L)*100/len(L):.0f}%", "| turns/talk", round(st.mean(len(d['utterances']) for d in D), 1))
pe = [d for d in D if d["card"]["code_switch"] == "Pure English" and any(set(re.findall(r"[a-z']+", u["text"].lower())) & (HINDI_SENTENCE_WORDS | DISCOURSE) for u in d["utterances"])]
hs = [d for d in D if any(set(re.findall(r"[a-z']+", u["text"].lower())) & HINDI_SENTENCE_WORDS for u in d["utterances"])]
print("Pure English talks with Indian words", f"{len(pe)}/{sum(d['card']['code_switch']=='Pure English' for d in D)}", "| talks with Hindi sentence words", len(hs))
mm = sum(1 for d in D for u in d["utterances"] if u["spk"] == "S2" and ((re.search(r"\bsir\b", u["text"], re.I) and d["card"]["caller"]["gender"] == "female") or (re.search(r"\b(ma'?am|madam)\b", u["text"], re.I) and d["card"]["caller"]["gender"] == "male")))
print("sir/ma'am gender mismatches", mm)
em = C(u.get("emotion", "") for d in D for u in d["utterances"]); print("emotions:", [(e, round(v * 100 / sum(em.values()))) for e, v in em.most_common(10)])
mins = sum(d["est_seconds"] for d in D) / 60
print("cut-ins/min", round(sum(u.get("interrupts", False) for d in D for u in d["utterances"]) / mins, 2), "| talks with a cut-in", f"{sum(any(u.get('interrupts') for u in d['utterances']) for d in D)*100/N:.0f}%",
      "| backchannels/min", round(sum(len(u.get("backchannels") or []) for d in D for u in d["utterances"]) / mins, 2))
print("peer talks", f"{sum(bool(d['card'].get('peer_known')) for d in D)*100/N:.0f}%", "| in person", f"{sum(d['card'].get('medium')=='in person' for d in D)*100/N:.0f}%",
      "| callers 58+", f"{sum(d['card']['caller']['age']>=58 for d in D)*100/N:.0f}%", "| mean minutes", round(mins / N, 2))
dup = C((d["card"]["situation"], d["card"].get("cause", "")) for d in D); print("duplicate situation+cause", sum(v - 1 for v in dup.values() if v > 1))
