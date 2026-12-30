# Hindi pilot (30 Dec): approved English dialogues -> natural spoken Hindi, one no-thinking Qwen call each; then one judge call for Hindi. 150 talks, all domains.
import json,glob,random,re,sys,time,collections,urllib.request,os,statistics as st
from concurrent.futures import ThreadPoolExecutor
H="/nvme/dhruv.patil_text_data/multidomain_night"; D="/nvme/dhruv.patil_text_data/hindi_study/"; sys.path.insert(0,H+"/code"); import judge as J; URL="@"+H+"/judge_urls.txt"
P="""You turn ONE approved Indian phone or in-person conversation (written in Indian English) into the same conversation as these two people would really speak it in HINDI today.
Not a translation: say each turn the way a real Hindi speaker of that age, place, education and relationship would say it aloud. Everyday spoken Hindi (Hindustani), never textbook or news Hindi (say 'पैसे वापस', not 'धनराशि प्रत्यर्पण').
Keep the English words Indians really use in Hindi speech (mobile, booking, refund, doctor, appointment, problem, form, online), written in Devanagari (मोबाइल, बुकिंग).
Write everything in Devanagari. Numbers, amounts, dates and phone digits as spoken Hindi words (पाँच सौ रुपये, नौ आठ चार). Keep names, places, brands and facts exactly.
Choose आप / तुम / तू by relationship: आप to customers, officers, elders, strangers; तुम among friends; keep it the same all through for each pair. Gender of verbs must match each speaker (करता हूँ / करती हूँ). Respect: जी, भैया, दीदी, अंकल only where a real speaker would.
Short turns stay short, long turns stay long, broken-off turns keep the em dash (—). Small Hindi fillers where the English had um/uh (अ..., मतलब, वो...). Same number of turns, same speakers, same emotions.
Return ONLY JSON {"turns": [{"spk": "S1"|"S2", "text": str}]}."""
Q="""You are a strict judge of spoken HINDI conversations for a speech dataset, listening like a native Hindi speaker. Look for: textbook/Sanskritised words nobody says; word-for-word translation from English; wrong verb gender for the speaker; mixing आप and तुम to the same person; wrong or missing postpositions; stiff, long written sentences; digits or Latin letters; meaning lost or changed against the English source; turns that make no sense.
major = a native listener would notice it is not real Hindi speech or it is wrong; minor = small. Return ONLY JSON {"issues": [{"turn": int, "severity": "major"|"minor", "quote": str, "issue": str, "fix": str}], "naturalness": 1-10, "verdict": "pass"|"fail"} ; pass = no major issue."""
def body(d): c=d["card"]; return f"S1 = {c['caller']['name']} ({c['caller']['gender']}, {c['caller'].get('desc','')[:160]})\nS2 = {c['agent']['name']} ({c['agent']['gender']}, {c['agent']['role']})\nRelationship: {c.get('relationship','caller and service staff, strangers')}\nSituation: {c['situation']}\n\n"
def ask(msgs,think,mx,bud=None,temp=.6):
    o=dict(model="judge",messages=msgs,temperature=temp,max_tokens=mx,chat_template_kwargs={"enable_thinking":think})
    if bud: o["thinking_token_budget"]=bud
    J.TOK.log=[]; t=J._post(J._pick(J._urls(URL)),json.dumps(o).encode(),1200,"hindi"); return json.loads(re.search(r"\{.*\}",t.split("</think>")[-1],re.S).group(0)),J.TOK.log[-1]
def run(f):
    d=json.load(open(f)); U=d["utterances"]
    try:
        src="\n".join(f"{i}. {u['spk']} [{u['emotion']}] {u['text']}" for i,u in enumerate(U)); o,t1=ask([{"role":"system","content":P},{"role":"user","content":body(d)+src}],False,9000); T=o["turns"]
        if len(T)!=len(U): return dict(f=f,err=f"turns {len(U)}->{len(T)}")
        hi="\n".join(f"{i}. {u['spk']} {x['text']}" for i,(u,x) in enumerate(zip(U,T))); g,t2=ask([{"role":"system","content":Q},{"role":"user","content":body(d)+"ENGLISH SOURCE:\n"+src+"\n\nHINDI:\n"+hi}],True,12000,3000,.1)
        mj=[i for i in g["issues"] if i.get("severity")=="major"]; return dict(f=f,dom=d["card"]["domain"],sit=d["card"]["situation"],en=[u["text"] for u in U],hi=[x["text"] for x in T],spk=[u["spk"] for u in U],ok=not mj,nat=g.get("naturalness"),issues=g["issues"],t=(t1[2],t2[2]))
    except Exception as e: return dict(f=f,err=repr(e)[:120])
F=sorted(glob.glob(H+"/out_judged/*/*.json"),key=os.path.getmtime)[-9000:]; random.seed(8); random.shuffle(F); F=[f for f in F if json.load(open(f))["status"]=="pass"][:150]
with ThreadPoolExecutor(150) as ex: R=list(ex.map(run,F))
json.dump(R,open(D+"pilot.json","w"),ensure_ascii=False,indent=1); G=[r for r in R if "hi" in r]; print("done",len(G),"errors",collections.Counter(r["err"][:40] for r in R if "err" in r))
print("pass first try",sum(r["ok"] for r in G),"of",len(G),"| naturalness mean",st.mean(r["nat"] or 0 for r in G),"| tokens write",st.mean(r["t"][0] for r in G),"judge",st.mean(r["t"][1] for r in G)); print("words en/hi",st.mean(len(" ".join(r["en"]).split()) for r in G),st.mean(len(" ".join(r["hi"]).split()) for r in G))
random.seed(2)
for r in random.sample([r for r in G if r["ok"]],2): print("\n===",r["dom"],"|",r["sit"][:80]); [print(s,h[:170]) for s,h in list(zip(r["spk"],r["hi"]))[:16]]
print("\nMAJOR examples:"); [print("  ",i.get("quote","")[:80],"|",i.get("issue","")[:140]) for i in random.sample([i for r in G for i in r["issues"] if i.get("severity")=="major"],12)]
