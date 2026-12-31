"""31 Dec user: "why every conversation has chai at end" -> 25% of Hinglish, 9% of SODA talks ended on chai/tea.
Rewrites only the last 3 lines of those talks (same speakers, same fields), writes patches to /nvme/.../endfix/<set>.jsonl
{id, from, utterances}: apply at export by replacing utterances[from:]. Originals untouched. Usage: fix_endings.py hinglish|soda WORKERS"""
import json,glob,re,os,sys,random,threading,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import express_pass as X
S=sys.argv[1]; W=int(sys.argv[2]); SRC={"hinglish":"/nvme/dhruv.patil_text_data/hinglish_conv/out/","soda":"/nvme/dhruv.patil_text_data/soda_conv/out/"}[S]
OUT=f"/nvme/dhruv.patil_text_data/endfix/{S}.jsonl"
PAT=re.compile(r"चाय|कॉफ़ी|कॉफी|\bchai\b|\btea\b|coffee",re.I)
ENDS=["a plan is fixed (a time, a place, who does what)","one of them has to rush off for something specific to their day","a promise to call or message back after something is checked","the problem is not solved and they leave it hanging, honestly","a last joke or tease, then goodbye","thanks and a short good wish","something in their surroundings cuts the talk short (a person, a vehicle, work, a child, cooking)","agreeing to disagree, a little stiffly","one person sums up what they will do now","a quick reminder of something unrelated before parting","warm reassurance after a worry","they simply say bye once the matter is done"]
SYS="""You write the ending of a two-person conversation. You get the talk without its last {k} lines; write those {k} lines, spoken by {who} in that order, so it ends this way: {end}.
Rules: no chai, tea or coffee at all. Same speakers in the same order, same number of lines, same language and script as the talk ({lang}), same spoken style, same length range as the lines you replace. Keep anything the earlier lines need answered. Keep sound tags like [laughs] only if natural.
Return JSON: {{"lines":[{{"speaker":"...","text":"...","voice":"short sound-only direction","energy":1-5}}, ...]}}"""
done=set()
if os.path.exists(OUT):
    for l in open(OUT): done.add(json.loads(l)["id"])
todo=[]
for f in sorted(glob.glob(SRC+"*.jsonl")):
    for l in open(f):
        if '"utterances"' not in l: continue
        d=json.loads(l); U=d["utterances"]
        if len(U)<6 or d.get("id") in done: continue
        if PAT.search(" ".join(u["text"] for u in U[-3:])) and not PAT.search(" ".join(u["text"] for u in U[:-3])): todo.append(d)
print("to fix",len(todo),flush=True)
F=open(OUT,"a"); L=threading.Lock(); c=dict(ok=0,bad=0)
def go(d):
    U=d["utterances"]; k=3; R=random.Random(hash(d["id"])); T=U[-k:]
    hindi=any("\u0900"<=ch<="\u097F" for u in U for ch in u["text"])
    talk="\n".join(f'{u["speaker"]}: {u["text"]}' for u in U[:-k])
    for _ in range(3):
        try: o=X.ask(SYS.format(k=k,who=", then ".join(u["speaker"] for u in T),end=R.choice(ENDS),lang="Hindi in Devanagari" if hindi else "English"),talk,.8); N=o["lines"]
        except Exception: continue
        if len(N)!=k or [n.get("speaker") for n in N]!=[u["speaker"] for u in T] or any(PAT.search(n.get("text","")) for n in N): continue
        if hindi and any(re.search(r"[A-Za-z0-9]",re.sub(r"\[[a-z]+\]","",n["text"])) for n in N): continue
        new=[dict(u,text=n["text"],text_tagged=n["text"],voice=n.get("voice") or u.get("voice"),energy=int(n.get("energy") or u.get("energy",3)),backchannels=[]) for u,n in zip(T,N)]
        with L: F.write(json.dumps(dict(id=d["id"],**{"from":len(U)-k},utterances=new),ensure_ascii=False)+"\n"); F.flush(); c["ok"]+=1
        return
    with L: c["bad"]+=1
def log():
    import time
    while True: time.sleep(60); print(time.strftime("%H:%M"),c,flush=True)
threading.Thread(target=log,daemon=True).start()
with cf.ThreadPoolExecutor(W) as ex: list(ex.map(go,todo))
print("finished",c,flush=True)
