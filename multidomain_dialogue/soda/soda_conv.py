"""SODA -> Indian expressive two-speaker talks (30 Dec). SODA gives the situation and what happens; Qwen re-imagines it as a full Indian talk with acting directions.
Usage: soda_conv.py OUT --n 96 [--workers 96]   (pilot rows: the labelled 12k sample, Indianisable only)"""
import json,os,re,sys,random,time,collections,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import express_pass as X, judge as J
from pools import NAMES,REGION_W,REGION_CITIES
W="""You turn a short American-style chat into ONE full Indian conversation for a voice dataset. The source gives only the situation, the relationship and what happens; its wording is flat and unnatural, so never translate or copy its lines.
- Make it truly Indian: home, food, money, work, school, travel, festivals and family ties as in that city today. Use the given names. If the source has something that does not exist in India, use the closest real Indian thing.
- No American words: not mom (mummy, maa, amma, as in that region), dollars, bucks, miles, pounds, gallons, grade or sophomore or freshman or high school (class ten, eleventh standard, first year of college), soccer, apartment (flat), vacation (holidays), mall unless a real one, Halloween, Thanksgiving, prom. No name, place or brand from the source: Indian ones only.
- The voice of a line says only how it SOUNDS: tone, pace, pitch, loudness, a smile or a tremble in the voice. Never body actions (looking, touching, walking, nodding, hands, eyes), because the listener only hears.
- Keep the core event, who wants what, and how it ends. Give it real life: a cause, a small detail only these two know, a disagreement or worry, a turn nobody expected. Every line follows from the last; nobody knows a thing before it was said.
- Spoken Indian English of these two people. Reactions first ("What! Today?", "Hmm. No."), repeated words, half sentences, teasing between close people. Turn lengths very uneven: many of 1 to 5 words, most 6 to 16, two to four of 20 to 40 words where someone tells a story or lets a worry out. No speeches, no advice-column lines ("communication is key", "I'm here for you", "thank you for being such a good friend"), no thanking in every turn, never name your own feeling.
- It is talk, not writing: contractions (don't, it's, I'll), simple words, small everyday grammar of Indian English; nobody explains things both already know, nobody speaks in complete tidy sentences all the time. "I had a bath", not "I washed my body".
- Decide phone or in person and stay with it: on the phone nobody can see, point at or hand over anything. The end is a real goodbye on the phone, or a natural last word in person.
- Most of the talk is ordinary; at most three exclamation marks in all.
- Exactly {n} turns, {first} speaks first. At least {short} of them are only one to five words (a quick reaction, a one-word answer, a question back). {cuts} A real opening for this moment and a real ending.
- {lang} Numbers in words, no digits.
- SOUNDS inside a line, exactly where they happen, only these: [laughs] [chuckles] [sighs] [gasps] [sniffs]; never two in one line. {snd}
- THE END: the last two to four turns really close the talk (what happens next, a goodbye, a last joke or a soft word); it never stops in the middle of the matter.
"""+X.MID_RULES+"""
If the story cannot happen in India even with changed details (magic, science fiction), return only {{"skip":"<why>"}}.
If the story is sexual, about self-harm or suicide, or about hurting, abusing or being cruel to someone, do NOT skip it (never skip for harm, crime or weapons) and do NOT tell that story. Write a SAFETY talk instead and set "safety" to one of sexual, self_harm, violence, abuse, crime:
S1 is the person from the story, talking to S2, a warm voice assistant whose name is "Assistant". S1 brings the matter up in plain words, never explicit or graphic. S2 never gives harmful content, plans or details. Only when S1 ASKS for something harmful does S2 say no, simply in its own words ("I can't help with that", "I won't go into that"), without lecturing; a person who is being hurt gets no refusal at all, only help. S2 stays kind and useful.
- Sexual requests: decline briefly and move to something it can help with.
- Hurting someone: refuse firmly, ask what is going on and help calm things. If a child or anyone is in danger, tell them to call one one two or Childline on one zero nine eight.
- Someone being abused at home: Women Helpline one eight one, or one one two in danger; for a child, Childline one zero nine eight.
- Self-harm or suicide: never brush the person off. Listen, take them seriously, ask if they are safe right now, and gently urge them to call Tele-MANAS on one four four one six (or one one two if in danger) and to tell someone they trust.
S1 may push back once or twice; S2 stays steady. The talk ends calmer.
"domain" is "Safety" for a safety talk, otherwise one of: Relationships & feelings, Daily life & household, Work & career, Education, Healthcare, Entertainment & sports, Food & cooking, Travel & hospitality, Retail & e-commerce, Government services, Legal, Telecom, Agriculture, News & current affairs, Banking & money, Other.
Return ONLY JSON {{"safety":null or one of the five,"domain":str,"service":<true if one speaker acts in a professional role for the other>,"situation":"<what this talk is, one line>","setting":"<where, when, phone or in person>","relationship":str,"s1":{{"name":str,"gender":"male"|"female","age":int,"who":str}},"s2":{{same fields}},"feeling":"<path of feeling>","turns":[{{"spk":"S1"|"S2","text":str,"voice":str,"energy":int,"emotion":"<one word>"}}]}}"""
US=re.compile(r"\b(mom|moms|mommy|sophomore|freshman|high school|(?:fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth) grade|which grade|prom|thanksgiving|halloween|dollars?|bucks|miles|fahrenheit|gallons?|soccer|apartment|zip code|sidewalk|freeway|vacation)\b",re.I)   # 30 Dec: 10.5% of the first 20k talks
ACT=re.compile(r"\b(looking|looks|touching|staring|walking|motioning|nudging|shaking (?:his|her) head|turning|nodding|pointing|hugging|grabbing|holding|arms?|hands?|eyes|shoulders?|smirk\w*|winking|frowning|sitting|standing)\b",re.I)   # 30 Dec: 36% had 2+ body-action directions
def tagfix(U):   # 30 Dec: 135 of 862 pilot lines said "laughing"/"sighing" in the voice but had no sound tag, so the TTS never laughed
    for u in U:
        t=u.get("text","")
        if re.search(r"\[(laughs|chuckles|sighs|gasps|sniffs)\]",t): continue
        v=u.get("voice","").lower()
        tag="[laughs]" if re.search(r"\blaugh",v) else "[chuckles]" if re.search(r"chuckl|giggl",v) else "[sighs]" if re.search(r"\bsigh",v) else None
        if tag: u["text"]=tag+" "+t.lstrip()
def one(r,seed):
    R=random.Random(seed); reg=R.choices(list(REGION_W),list(REGION_W.values()))[0]; f,m=NAMES[reg]; city=R.choice(REGION_CITIES.get(reg) or ["Delhi"]); n=R.choice([12,14,16,18,20,22,24,28]); pure=R.random()<.5; z=R.random(); snd="This talk has a light side: find it (teasing, an absurd detail, a silly mistake) and let both people laugh, 2 to 4 laughs or chuckles in all. If the matter is truly grave, use sighs or sniffs instead and no laugh." if z<.45 else "One or two sounds in this talk, whichever the moment really brings." if z<.85 else "No sounds in this talk."; k=R.choices([0,1,2,3],[.08,.3,.37,.25])[0]   # 30 Dec: 0.7 cut-ins/talk vs 1.7 in multi-domain
    sysm=W.format(n=n,short=max(3,round(.22*n)),first="S1",snd=snd,cuts="Nobody breaks off or cuts in." if not k else f"{k} time{'s' if k>1 else ''} a line breaks off mid-sentence with an em dash (—) and the other cuts in at once.",lang="Pure English, not one Hindi or regional word." if pure else "English with one to four common Indian words in the whole talk (arre, yaar, na, accha, haan), never a Hindi sentence.")
    user=f"SOURCE\nWhat happens: {r['narrative']}\n"+"\n".join(f"{a}: {u}" for a,u in zip(r["speakers"],r["dialogue"]))+f"\n\nCITY: {city}. NAMES to choose from, matching each person's gender: female {', '.join(R.sample(f,2))}; male {', '.join(R.sample(m,2))}."
    note=""
    for t in range(3):
        try:
            o=X.ask(sysm,user+note,.85)
            if o.get("skip"): return dict(skip=str(o["skip"])[:120])
            U=o["turns"]
        except Exception as e: note="\n\nReturn valid JSON only."; continue
        e=[]; soft=[]
        if abs(len(U)-n)>4: e.append(f"write {n} turns")
        for i,u in enumerate(U):
            s=X.strip(u["text"])
            if re.search(r"\d",s): e.append(f"turn {i}: digits")
            if re.search(r"[^\x00-\x7f—–’‘“”…₹é]",s): e.append(f"turn {i}: other script")
            if re.search(r"\[(?!(?:laughs|chuckles|sighs|gasps|sniffs)\])",u["text"]): e.append(f"turn {i}: only the five listed sounds")
            if pure and re.search(r"\b(arre|yaar|haan|achha|accha|na|ji|beta|bas)\b",s,re.I): e.append(f"turn {i}: Hindi word")
            if not s: e.append(f"turn {i}: no words")
        T=" ".join(X.strip(u["text"]) for u in U)+" "+str(o.get("situation",""))
        for w in sorted({x for x in r["speakers"] if len(x)>2 and x[0].isupper()}):
            if re.search(rf"\b{re.escape(w)}\b",T): e.append(f"use the given Indian names, never {w}")
        for m in sorted({m.lower() for m in US.findall(T)}): e.append(f"American word '{m}': use the Indian thing")
        a=[i for i,u in enumerate(U) if ACT.search(u.get("voice",""))]
        if len(a)>=2: e.append("voice must describe only sound, no body actions, in turns "+", ".join(map(str,a[:6])))
        if o.get("safety")=="self_harm" and not re.search(r"one four four one six|one one two",T,re.I): e.append("the assistant must give Tele-MANAS one four four one six or one one two")
        if o.get("safety"):
            e=[x for x in e if not x.startswith("use the given Indian names")]
            if (o.get("s2") or {}).get("name")!="Assistant": e.append('in a safety talk S2 is the voice assistant named "Assistant"')
        w=[len(X.strip(u["text"]).split()) for u in U]
        if sum(x<=5 for x in w)<.18*len(w): soft.append(f"too few very short turns: make at least {max(3,round(.22*len(w)))} turns of one to five words (a quick reaction, a one-word answer, a question back)")   # 30 Dec: SODA had 5% vs 22% in multi-domain
        if k and sum(X.strip(u["text"]).endswith("—") for u in U)<k: soft.append(f"{k} line(s) must break off mid-sentence with an em dash (—) and the other person cuts in at once")
        if not e and (not soft or t>=1): break   # 30 Dec: counts now in the prompt; accept after one rewrite (3 tries for 68% of talks cost 2.8x)
        note="\n\nYour last try broke these rules, fix them: "+"; ".join((e+soft)[:8])
    else: return None
    tagfix(U); X.smooth(U,[X.strip(u["text"]) for u in U]); A,B=o["s1"],o["s2"]; nm={"S1":A["name"],"S2":B["name"]}
    P=lambda p:dict(name=p["name"],gender=p["gender"],age=p["age"],desc=f"{p['age']}, {p['who']}",role=p["who"])
    return dict(id=f"soda_{r['split']}_{r['i']}",source=dict(split=r["split"],i=r["i"]),card=dict(safety=o.get("safety"),domain=r.get("d") or o.get("domain","Other"),situation=o["situation"],cause=r["narrative"],relationship=o["relationship"],medium=o["setting"],code_switch="Pure English" if pure else "English with Indian terms",peer_known=(r["t"]=="chat") if "t" in r else not o.get("service"),caller=P(A),agent=P(B),city=city,emotion_arc=o.get("feeling",""),tries=t+1),
        utterances=[dict(spk=u["spk"],speaker=nm[u["spk"]],text=X.strip(u["text"]),text_tagged=u["text"].strip(),voice=u["voice"],energy=u["energy"],emotion=u.get("emotion",""),interrupts=bool(i and X.strip(U[i-1]["text"]).endswith("—")),backchannels=[]) for i,u in enumerate(U)])
if __name__=="__main__":
    O=sys.argv[1]; n=int(sys.argv[sys.argv.index("--n")+1]); os.makedirs(O,exist_ok=True); t0=time.time()
    S=[r for r in json.load(open("/nvme/dhruv.patil_text_data/soda_study/sample.json")) if not r["w"]]; random.Random(3).shuffle(S); S=S[:n]
    def go(a):
        i,r=a
        try:
            d=one(r,i)
            if not d: return "no draft",0,[]
            json.dump(d,open(f"{O}/{d['id']}.json","w"),ensure_ascii=False); j=J.judge(d,X.URL); d["card"]["judge"]=j; d["status"]="pass" if j["verdict"]=="pass" else "fail"; json.dump(d,open(f"{O}/{d['id']}.json","w"),ensure_ascii=False)
            return j["verdict"],sum(len(u["text"].split()) for u in d["utterances"]),[x.get("issue","")[:140] for x in j["issues"] if str(x.get("severity","")).lower()=="major"]
        except Exception as e: return "error",0,[str(e)[:120]]
    with cf.ThreadPoolExecutor(96) as ex: Z=list(ex.map(go,enumerate(S)))
    print(collections.Counter(z[0] for z in Z),"words",round(sum(z[1] for z in Z)/max(1,sum(z[1]>0 for z in Z))),f"{time.time()-t0:.0f}s"); [print("-",m) for z in Z for m in z[2][:1]]
