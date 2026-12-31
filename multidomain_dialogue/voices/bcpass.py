# 31 Dec user: "no backchannels or cut-ins". SODA/Hinglish texts carry none; this code-only pass adds listener backchannels and natural overlaps.
# Rules (memory vary-repeated-patterns / duplex lessons): only inside real pauses of the other's longer turns, never two in a row the same, mood-aware words, ~2-3 per minute, no fixed spacing.
import random,re
EN={"neutral":["Mm.","Mm-hmm.","Right.","Okay.","Yeah.","Haan.","Achha.","I see."],"sad":["Mm.","Oh.","Hmm.","Achha."],"surprise":["Oh!","Really?","Arre!","What?"],"happy":["Haha.","Nice!","Yeah!","Wow."],"angry":["Hmm.","Okay.","Haan."]}
HI={"neutral":["हम्म।","हाँ।","अच्छा।","हाँ हाँ।","ठीक है।","हूँ।","सही।"],"sad":["ओह।","हम्म।","अच्छा।"],"surprise":["अरे!","सच में?","क्या!","ओह!"],"happy":["हाहा।","वाह!","हाँ!"],"angry":["हम्म।","हाँ।","अच्छा।"]}
def mood(v):
    v=(v or "").lower()
    if re.search(r"sad|worr|upset|tired|hurt|anxious|lonely|scared|nervous|disappoint|emotional|tearful|hesitant|small|heavy|quiet",v): return "sad"
    if re.search(r"surpris|shock|amaz|disbelie|alarm",v): return "surprise"
    if re.search(r"happy|excit|laugh|joy|delight|amus|teas|playful|cheer",v): return "happy"
    if re.search(r"angr|annoy|frustrat|irritat",v): return "angry"
    return "neutral"
# 31 Dec ear test: "the backchannel is very random", "okay doesnt make sense here" (Okay after a question, then he answers).
# Now: only inside a statement turn that tells/explains something, at a real phrase break (comma, …, —, ;, mid sentence end)
# with words before and after it; never on a question, never the first or last turn, never at the end of a turn.
# The word follows what is said: listening to a story -> mm-hmm/haan; sad/worried -> soft oh/hmm; news/surprise -> oh!/achha?;
# funny/happy -> haha/wow; a plan or instruction -> okay/theek hai (the only place "okay" is allowed).
EN2={"listen":["Mm-hmm.","Mm.","Haan.","Hmm.","Achha.","Haan haan."],"sad":["Oh.","Hmm.","Mm.","Achha."],"surprise":["Oh!","Achha?","Really?","Arre!"],"happy":["Haha.","Wow.","Nice."],"plan":["Okay.","Okay, okay.","Theek hai.","Hmm, okay."],"angry":["Hmm.","Haan.","Mm."]}
HI2={"listen":["हम्म।","हाँ।","अच्छा।","हूँ।","हाँ हाँ।"],"sad":["ओह।","हम्म।","अरे रे।"],"surprise":["अच्छा?","सच में?","अरे!","ओह!"],"happy":["हाहा।","वाह!","अरे वाह!"],"plan":["ठीक है।","हाँ ठीक है।","अच्छा ठीक है।"],"angry":["हम्म।","हाँ।"]}
PLAN=re.compile(r"\b(we will|i will|you will|we'll|i'll|you'll|let's|tomorrow|next week|first\b.*\bthen|you need to|you have to|you should|please)\b|कल (सुबह|शाम|को)|पहले .* फिर|कर देना|कर लेना|ले आना|भेज देना|चलते हैं",re.I)   # only real plans/instructions
BRK=re.compile(r"[,;…—]|\.(?=\s)|।(?=\s)")
def kind(u):
    v=(u.get("emo","").partition("|")[0]); m=mood(v); t=u["text"]
    if m in("sad","surprise","happy","angry"): return m
    return "plan" if PLAN.search(t) else "listen"
def add(U,hindi,rng,rate=2.6):
    words=sum(len(u["text"].split()) for u in U); mins=words/2.6/60; want=max(1,round(rate*mins*rng.uniform(.7,1.2)))
    cand=[]
    for i,u in enumerate(U):
        t=re.sub(r"\[[^\]]*\]","",u["text"]).strip()
        if i==0 or i==len(U)-1 or "?" in t or len(t.split())<12 or U[i].get("interrupt"): continue
        md0=mood(U[i].get("emo","").partition("|")[0])
        if md0=="angry" or (md0=="sad" and re.search(r"\byou\b|\byour\b|तुम|तू|तुझे|तेरा|तुम्हारा|आप",t,re.I)): continue   # 31 Dec: nobody says "hmm" while being scolded or warned
        ok=[]
        for m in BRK.finditer(t):
            before=t[:m.start()].split(); after=t[m.end():].split()
            if len(before)>=4 and len(after)>=4: ok.append(" ".join(before[-3:]))
        if ok: cand.append((i,ok))
    rng.shuffle(cand); last=None; n=0; prev=-9
    for i,ok in sorted(cand[:want]):
        if i-prev<2: continue   # not in two turns in a row
        bank=(HI2 if hindi else EN2)[kind(U[i])]
        b=rng.choice([x for x in bank if x!=last] or bank); last=b; prev=i
        md=mood(U[i].get("emo","").partition("|")[0])
        U[i]["bc"]=U[i].get("bc",[])+[dict(text=b,after=rng.choice(ok),emo={"neutral":"attentive, interested, quiet","sad":"soft, sympathetic, quiet","surprise":"surprised","happy":"amused, warm","angry":"concerned, quiet"}[md])]; n+=1
    return n
def timing(U,rng):
    """turn starts: cut-ins overlap 0.3-0.8 s; ~15% of short reactive replies start 0.1-0.3 s early; other gaps 0.05-0.7 s"""
    O=[];t=0.0
    for j,u in enumerate(U):
        n=len(u["text"].split())
        if j and u.get("interrupt"): gap=-rng.uniform(.3,.8)
        elif j and n<=4 and rng.random()<.3: gap=-rng.uniform(.1,.3)
        else: gap=rng.choice([.05,.1,.15,.2,.3,.4,.5,.7])
        st=max(0,t+gap) if j else 0.0; dur=n/2.6+0.3; O.append(dict(start_time=round(st,2),end_time=round(st+dur,2),backchannels=[])); t=st+dur
    return O
