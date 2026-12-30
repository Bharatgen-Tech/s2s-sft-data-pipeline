"""Shape check on fresh approved dialogues (29 Dec): averages hid that turns were too even. Compares DISTRIBUTIONS with targets
and prints ALERT lines. Usage: python shape_check.py [minutes=60]. Targets are working ranges for casual/phone speech, not from one paper."""
import random, json, glob, os, re, sys, time, statistics as st, collections
H="/nvme/dhruv.patil_text_data/multidomain_night/out_judged"; M=int(sys.argv[1]) if len(sys.argv)>1 else 60; t0=time.time(); D=[]
for f in glob.glob(H+"/*/*.json"):
    if os.path.getmtime(f)<t0-M*60: continue
    try: d=json.load(open(f))
    except Exception: continue
    if d["status"]=="pass": D.append(d)
if not D: sys.exit("no fresh passes")
W=[len(u["text"].split()) for d in D for u in d["utterances"]]; T=[u["text"] for d in D for u in d["utterances"]]; p=lambda c,n: 100*c/max(1,n)
base=[]; runs=[]   # share of talks with 5+ consecutive turns of similar length (within 3 words)
for d in D:
    w=[len(u["text"].split()) for u in d["utterances"]]; r=b=1
    for a,c in zip(w,w[1:]): r=r+1 if abs(a-c)<=3 else 1; b=max(b,r)
    runs.append(b>=5)
    w=random.sample(w,len(w)); r=b=1
    for a_,c in zip(w,w[1:]): r=r+1 if abs(a_-c)<=3 else 1; b=max(b,r)
    base.append(b>=5)
X={"turns of 1-4 words %":(p(sum(x<5 for x in W),len(W)),12,35),"turns of 18+ words %":(p(sum(x>17 for x in W),len(W)),6,25),"words per turn sd":(st.pstdev(W),5,14),
   "5+ even turns in a row, % above chance":(p(sum(runs)-sum(base),len(runs)),-40,10),"turns with um/uh/I mean %":(p(sum(bool(re.search(r"\b(um|uh|hmm|i mean)\b",x,re.I)) for x in T),len(T)),2,12),
   "talks with a cut-in %":(p(sum(any(u.get("interrupts") for u in d["utterances"]) for d in D),len(D)),55,85),"service share %":(p(sum(not d["card"].get("peer_known") for d in D),len(D)),35,70),
   "minutes per talk":(sum(d["est_seconds"] for d in D)/60/len(D),1.8,6)}
print(f"{len(D)} fresh passes, {sum(d['est_seconds'] for d in D)/3600:.0f} h in {M} min")
for k,(v,lo,hi) in X.items(): print(("ALERT " if not lo<=v<=hi else "ok    ")+f"{k}: {v:.1f} (target {lo}-{hi})")
g=collections.Counter(q for d in D for q in {" ".join(k) for u in d["utterances"] for ws in [re.findall(r"[a-z']+",u["text"].lower())] for k in zip(ws,ws[1:],ws[2:],ws[3:])})
bad=[(q,round(p(c,len(D)))) for q,c in g.most_common(12) if p(c,len(D))>=6]; print("ALERT phrases in 6%+ of talks:" if bad else "ok    no phrase in 6%+ of talks", bad or "")

O=collections.defaultdict(collections.Counter)   # 29 Dec: 86% of Legal service calls were answered by one office and nobody noticed
for d in D:
    if not d["card"].get("peer_known"): O[d["card"]["domain"]][d["card"]["agent"]["role"].lower()[:40]]+=1
for k,c in O.items():
    r,v=c.most_common(1)[0]; n=sum(c.values())
    if n>=30 and v/n>.4: print(f"ALERT one office answers {100*v//n}% of {k} service calls: {r}")
LK={"whatsapp not official":r"whatsapp[^.?!]{0,60}(official|personal|not |trust|random)|(personal|random)[^.?!]{0,30}whatsapp","otp/password warning":r"\b(otp|password|pin)\b"}   # 30 Dec: background notes that leaked into unrelated talks
for k_,p_ in LK.items():
    r_=re.compile(p_,re.I); z=[d for d in D if any(r_.search(u["text"]) for u in d["utterances"]) and not re.search(r"whatsapp|fraud|scam|fake|cheat|forward|rumou?r|otp|password|\bpin\b|kyc|hack",d["card"]["situation"]+" "+str(d["card"].get("cause")),re.I)]
    v_=p(len(z),len(D)); print(("ALERT " if v_>2.5 else "ok    ")+f"{k_} in unrelated talks %: {v_:.1f} (target under 2.5)")
