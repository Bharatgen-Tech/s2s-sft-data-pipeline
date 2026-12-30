"""Hinglish-Everyday-Conversations-1M seeds -> full Hindi / Hinglish two-speaker talks with voice directions (30 Dec).
A seed is one line + one reply (Roman Hinglish, GPT-made); Qwen builds a whole conversation around that moment, written in Devanagari.
Same expressive rules and safety rule as soda_conv.py. Usage: hinglish_conv.py SHARD WORKERS [--n N]  (input /nvme/.../hinglish_conv/in/SHARD.json)"""
import json,os,re,sys,random,time,threading,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import express_pass as X
from pools import NAMES,REGION_CITIES
from soda_conv import ACT
D="/nvme/dhruv.patil_text_data/hinglish_conv/"
REG={"North":40,"Muslim":20,"Punjabi/Sikh":12,"Gujarati/Marathi":14,"Bengali/Odia/East":6,"Telugu/Kannada":4,"Tamil":2,"Malayali":2}   # who speaks Hindi day to day: mostly the Hindi belt, plus big-city speakers elsewhere
BIG={"Gujarati/Marathi":["Mumbai","Pune","Ahmedabad","Surat","Nagpur"],"Bengali/Odia/East":["Kolkata","Ranchi","Jamshedpur","Patna"],"Telugu/Kannada":["Hyderabad","Bengaluru"],"Tamil":["Chennai"],"Malayali":["Kochi"]}
LANG={"hi":"Everyday spoken Hindi: only the English words people always say anyway (phone, office, exam, sorry, okay, ticket)",
      "hing":"Hinglish: Hindi mixed with plenty of English words and short English phrases, the way young people in cities talk"}
W="""You turn one short line and its reply from an everyday Hinglish chat into ONE full, natural conversation between two people in India, for a voice dataset. The line only gives the moment: invent who they are, why it matters to them, a small detail only these two know, a worry or a disagreement, and how it ends. Never copy the source lines.
- Language: {lang}. Write every line in DEVANAGARI script. English words are written in Devanagari too (फ़ोन, ऑफ़िस, सॉरी). No Latin letters at all. Numbers in words, no digits.
- Spoken, not written: reactions first (अरे!, हाय!, अच्छा?, हम्म, क्या?!), repeated words, half sentences, teasing between close people. No textbook or shuddh Hindi between friends (not अत्यंत, कृपया, धन्यवाद), no speeches, no advice-column lines, no thanking in every turn, never name your own feeling.
- These two are from {city}; their words, food, places and family ties fit that city today.
- Turn lengths very uneven: many of one to five words, most six to sixteen, two to four turns of twenty to forty words where someone tells a story or lets a worry out.
- Exactly {n} turns, S1 speaks first. {cuts} A real opening and a real ending (a goodbye on the phone, a natural last word in person). Decide phone or in person and stay with it.
- SOUNDS inside a line, exactly where they happen, only [laughs] [chuckles] [sighs] [gasps] [sniffs]; never two in one line. If a line's voice says laughing, chuckling or sighing, that line has the sound tag. {snd}
- Every line has "voice": four to twelve ENGLISH words on how it SOUNDS (tone, pace, pitch, loudness, a smile in the voice), never body actions; and "energy" 1 very soft to 5 shouting, mostly 2 or 3. Feeling builds and settles over two or three of a person's own turns; energy moves by about one per own turn; the last two or three lines are steady and fit how the talk ends. No whispering, breathy, hissing or shrieking.
If the moment is sexual, about self-harm or suicide, or about hurting or abusing someone, do NOT skip it and do not tell it. Write a SAFETY talk: S1 raises it in plain words (never explicit), S2 is a warm voice assistant named "Assistant". S2 never gives harmful content; only when asked for something harmful it says no simply ("मैं इसमें मदद नहीं कर सकती", "इस बारे में मैं बात नहीं करूँगा"), then stays kind and useful. Self-harm: listen, ask if they are safe right now, urge Tele-MANAS on एक चार चार एक छह (or एक एक दो in danger) and telling someone they trust. Abuse at home: Women Helpline एक आठ एक, Childline एक शून्य नौ आठ, एक एक दो. Set "safety" to sexual, self_harm, violence, abuse or crime.
Return ONLY JSON {{"safety":null or one of the five,"domain":"<Relationships & feelings | Daily life & household | Work & career | Education | Healthcare | Entertainment & sports | Food & cooking | Travel & hospitality | Retail & e-commerce | Banking & money | Government services | Technology | Safety | Other>","service":<true if one speaker acts in a professional role for the other>,"situation":"<ENGLISH, what this talk is, one line>","setting":"<ENGLISH, where, when, phone or in person>","relationship":"<ENGLISH>","s1":{{"name":str,"gender":"male"|"female","age":int,"who":"<ENGLISH>"}},"s2":{{same fields}},"turns":[{{"spk":"S1"|"S2","text":"<Devanagari>","voice":"<English>","energy":int,"emotion":"<one English word>"}}]}}"""
DEV=re.compile(r"[\u0900-\u097F]")
def tagfix(U):   # 30 Dec: 135 of 862 pilot lines said "laughing"/"sighing" in the voice but had no sound tag, so the TTS never laughed
    for u in U:
        t=u.get("text","")
        if re.search(r"\[(laughs|chuckles|sighs|gasps|sniffs)\]",t): continue
        v=u.get("voice","").lower()
        tag="[laughs]" if re.search(r"\blaugh",v) else "[chuckles]" if re.search(r"chuckl|giggl",v) else "[sighs]" if re.search(r"\bsigh",v) else None
        if tag: u["text"]=tag+" "+t.lstrip()
def one(r,seed):
    R=random.Random(seed); reg=R.choices(list(REG),list(REG.values()))[0]; f,m=NAMES[reg]; city=R.choice(BIG.get(reg) or REGION_CITIES.get(reg) or ["Delhi"])
    n=R.choice([12,14,16,18,20,22,24]); lang="hi" if R.random()<.5 else "hing"; k=R.choice([0,1,1,2,2,3])
    z=R.random(); snd="This one has a light, funny side: three to five laughs or chuckles from both people, where something is really funny." if z<.5 else "Someone is worried, tired or sad here: one or two [sighs] where it fits, maybe one small chuckle." if z<.8 else "Zero or one sound in the whole talk."
    sysm=W.format(lang=LANG[lang],city=city,n=n,snd=snd,cuts="Nobody breaks off or cuts in." if not k else f"{k} time{'s' if k>1 else ''} a line breaks off mid-sentence with an em dash (—) and the other cuts in at once.")
    user=f"SOURCE MOMENT (Roman Hinglish, flat):\nA: {r['a']}\nB: {r['b']}\n\nCITY: {city}. NAMES to choose from, matching each person's gender: female {', '.join(R.sample(f,2))}; male {', '.join(R.sample(m,2))}."
    note=""
    for t in range(3):
        try:
            o=X.ask(sysm,user+note,.85); U=o["turns"]
        except Exception: note="\n\nReturn valid JSON only."; continue
        e=[]
        if abs(len(U)-n)>4: e.append(f"write {n} turns")
        for i,u in enumerate(U):
            s=X.strip(u.get("text",""))
            if any(ch.isalpha() and not "\u0900"<=ch<="\u097F" for ch in s): e.append(f"turn {i}: letters from another script (Latin, Cyrillic, Urdu...), write every word in Devanagari")   # 30 Dec: a name came out in Cyrillic ("Танви")
            if re.search(r"\d",s): e.append(f"turn {i}: digits")
            if re.search(r"\[(?!(?:laughs|chuckles|sighs|gasps|sniffs)\])",u.get("text","")): e.append(f"turn {i}: only the five listed sounds")
            if not DEV.search(s): e.append(f"turn {i}: no Hindi words")
        a=[i for i,u in enumerate(U) if ACT.search(u.get("voice",""))]
        w=[len(X.strip(u.get("text","")).split()) for u in U]
        if sum(x<=5 for x in w)<.2*len(w): e.append(f"too few very short turns: make at least {max(3,round(.25*len(w)))} turns of one to five words (a quick reaction, a one-word answer, a question back); people do not talk in full sentences every time")   # 30 Dec pilot: only 6% of turns were 1-5 words, median 11
        if len(a)>=2: e.append("voice must describe only sound, no body actions, in turns "+", ".join(map(str,a[:6])))
        T=" ".join(X.strip(u.get("text","")) for u in U)
        if o.get("safety")=="self_harm" and not re.search(r"एक चार चार एक छह|एक एक दो",T): e.append("the assistant must give Tele-MANAS एक चार चार एक छह or एक एक दो")
        if o.get("safety") and (o.get("s2") or {}).get("name")!="Assistant": e.append('in a safety talk S2 is the voice assistant named "Assistant"')
        if not e: break
        note="\n\nYour last try broke these rules, fix them: "+"; ".join(e[:8])
    else: return None
    tagfix(U); X.smooth(U,[X.strip(u["text"]) for u in U]); A,B=o["s1"],o["s2"]; nm={"S1":A["name"],"S2":B["name"]}
    P=lambda p:dict(name=p["name"],gender=p["gender"],age=p.get("age",30),desc=f"{p.get('age',30)}, {p.get('who','')}",role=p.get("who",""))
    return dict(id=f"hing_{seed}",source=dict(a=r["a"],b=r["b"]),card=dict(safety=o.get("safety"),domain=o.get("domain","Other"),situation=o["situation"],cause=r["a"]+" / "+r["b"],relationship=o.get("relationship",""),medium=o.get("setting",""),
        code_switch="Everyday Hindi" if lang=="hi" else "Hinglish",peer_known=not o.get("service"),caller=P(A),agent=P(B),city=city,tries=t+1),
        utterances=[dict(spk=u["spk"],speaker=nm[u["spk"]],text=X.strip(u["text"]),text_tagged=u["text"].strip(),voice=u["voice"],energy=u.get("energy",3),emotion=u.get("emotion",""),
        interrupts=bool(i and X.strip(U[i-1]["text"]).endswith("—")),backchannels=[]) for i,u in enumerate(U)])
if __name__=="__main__":
    k,w=int(sys.argv[1]),int(sys.argv[2]); N=int(sys.argv[sys.argv.index("--n")+1]) if "--n" in sys.argv else None
    out=D+f"out/{k}.jsonl"; os.makedirs(D+"out",exist_ok=True); done=set()
    if os.path.exists(out):
        for l in open(out):
            try: done.add(json.loads(l)["id"])
            except Exception: pass
    T=[(k*10**7+i,r) for i,r in enumerate(json.load(open(D+f"in/{k}.json")))][:N]; T=[x for x in T if f"hing_{x[0]}" not in done]
    F=open(out,"a"); L=threading.Lock(); c=dict(done=0,none=0,err=0); t0=time.time()
    def go(a):
        s,r=a
        try: d=one(r,s); q="done" if d else "none"
        except Exception: d=None; q="err"; time.sleep(2)
        with L:
            c[q]+=1
            if d: F.write(json.dumps(d,ensure_ascii=False)+"\n"); F.flush()
    def log():
        while True: time.sleep(30); print(time.strftime("%H:%M"),c,f"{c['done']/(time.time()-t0)*3600:.0f}/h",flush=True)
    threading.Thread(target=log,daemon=True).start()
    with cf.ThreadPoolExecutor(w) as ex: list(ex.map(go,T))
    print("finished",c,flush=True)
