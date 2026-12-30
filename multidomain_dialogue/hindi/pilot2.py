# Hindi pilot 2: A = converted Hindi repaired with the judge's notes (2 rounds); B = written natively in Hindi from the same scenario (capped thinking) then the same repair rounds. Same strict Hindi judge.
import os; exec(open("/nvme/dhruv.patil_text_data/hindi_study/pilot.py").read().split("F=sorted(")[0]); os.environ.update(CREM="1",TMIX="1",TURNX="1.5",CTHINK="1")
FX="""You fix a spoken HINDI conversation using a native listener's notes. Rewrite every flagged turn, and any other turn with the same fault, the way these two people would really say it aloud. Everyday Hindustani in Devanagari only (common English words in Devanagari are fine when Indians really say them; no Latin letters, no digits). Correct verb gender, one consistent आप/तुम per pair. Same number of turns, same speakers, same meaning. Return ONLY JSON {"turns": [{"spk": "S1"|"S2", "text": str}]}."""
HN="""

LANGUAGE OVERRIDE (stronger than anything above about English): these two people speak HINDI with each other. Write every "text" directly in natural spoken Hindi (Hindustani) in Devanagari, thought in Hindi from the start, never translated from English: how a real person of that age, town, education and relationship talks. English words only where Indians really use them in Hindi talk (मोबाइल, बिल, डॉक्टर, रिचार्ज), in Devanagari. No textbook words (हेतु, कृपया, धनराशि), no Latin letters, no digits: numbers as spoken Hindi words. आप to strangers, customers, elders, officers; तुम or तू only among people who would; the same all through. Verb endings match each speaker's gender. Hindi fillers (अ..., मतलब, वो..., अच्छा) instead of um/uh. The company or office greeting is the one really used in Hindi (नमस्ते, ... से बोल रही हूँ, बताइए). Word counts and turn lengths as asked."""
def judge_hi(d,spk,hi): g,t=ask([{"role":"system","content":Q},{"role":"user","content":body(d)+"HINDI (no English source; judge as real speech and sense):\n"+"\n".join(f"{i}. {s} {x}" for i,(s,x) in enumerate(zip(spk,hi)))}],True,12000,3000,.1); return g,t[2]
def major(g): return [i for i in g["issues"] if i.get("severity")=="major"]
def repair(d,spk,hi,tok):
    for k in range(3):
        g,t=judge_hi(d,spk,hi); tok+=t; m=major(g)
        if not m or k==2: return hi,g,k,tok
        for _ in range(2):
            try: o,t=ask([{"role":"system","content":FX},{"role":"user","content":body(d)+"\n".join(f"{i}. {s} {x}" for i,(s,x) in enumerate(zip(spk,hi)))+"\n\nNOTES:\n"+"\n".join(f"- turn {i.get('turn')}: {i.get('issue')} -> {i.get('fix')}" for i in g["issues"][:20])}],False,9000); tok+=t[2]
            except Exception: continue
            if len(o["turns"])==len(hi): hi=[x["text"] for x in o["turns"]]; break
def armA(r):
    try: d=json.load(open(r["f"])); hi,g,k,tok=repair(d,r["spk"],r["hi"],r["t"][0]); return dict(f=r["f"],spk=r["spk"],hi=hi,ok=not major(g),round=k,tok=tok,nat=g.get("naturalness"))
    except Exception as e: return dict(err=repr(e)[:90])
_p=J._post
def _post(url,b,to,stage=None):
    o=json.loads(b)
    if o["messages"][0]["content"].startswith("You write ONE realistic Indian conversation"): o["messages"][0]["content"]+=HN; o["messages"][1]["content"]+=HN; o["thinking_token_budget"]=2500; b=json.dumps(o).encode()
    return _p(url,b,to,stage)
J._post=_post; J.LANG=dict(J.LANG); [J.LANG.__setitem__(k,"spoken Hindi in Devanagari (see LANGUAGE OVERRIDE)") for k in list(J.LANG)]
def armB(r):
    try:
        d=json.load(open(r["f"])); c={k:v for k,v in d["card"].items() if k not in("judge","judge_round","tokens","left_rules","mobile")}; c["_facts"]=d["plan"].get("facts") or []; J.TOK.log=[]
        U=J.compose2(c,c["scenario"],d["plan"].get("setting",""),URL); tok=sum(x[2] for x in J.TOK.log); hi,g,k,tok=repair(d,[u["spk"] for u in U],[u["text"] for u in U],tok); return dict(f=r["f"],spk=[u["spk"] for u in U],hi=hi,ok=not major(g),round=k,tok=tok,nat=g.get("naturalness"))
    except Exception as e: return dict(err=repr(e)[:90])
R=[r for r in json.load(open(D+"pilot.json")) if "hi" in r][:120]
with ThreadPoolExecutor(240) as ex: fa=[ex.submit(armA,r) for r in R]; fb=[ex.submit(armB,r) for r in R]; A=[f.result() for f in fa]; B=[f.result() for f in fb]
json.dump(dict(A=A,B=B),open(D+"pilot2.json","w"),ensure_ascii=False,indent=1)
for n,X in (("A converted + repaired",A),("B written in Hindi",B)):
    G=[x for x in X if "hi" in x]; ok=[x for x in G if x["ok"]]; w=[len(" ".join(x["hi"]).split()) for x in ok]
    print(n,"done",len(G),"pass",len(ok),"by round",dict(collections.Counter(x["round"] for x in ok)),"naturalness",round(st.mean(x["nat"] or 0 for x in G),1),"tokens/dialogue",round(st.mean(x["tok"] for x in G)),"words",round(st.mean(w)) if w else 0,"latin letters",sum(bool(re.search("[A-Za-z]"," ".join(x["hi"]))) for x in ok),"errors",collections.Counter(x["err"][:40] for x in X if "err" in x).most_common(2))
random.seed(5)
for x in random.sample([x for x in B if x.get("ok")],min(3,sum(bool(x.get("ok")) for x in B))): d=json.load(open(x["f"])); print("\n=== B",d["card"]["domain"],"|",d["card"]["situation"][:80],"|",d["card"]["agent"]["role"]); [print(s,h[:180]) for s,h in list(zip(x["spk"],x["hi"]))[:20]]
print("END")
