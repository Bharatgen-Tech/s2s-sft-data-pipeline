# 31 Dec user: "no backchannels or cut-ins". SODA/Hinglish texts carry none; this code-only pass adds listener backchannels and natural overlaps.
# Rules (memory vary-repeated-patterns / duplex lessons): only inside real pauses of the other's longer turns, never two in a row the same, mood-aware words, ~2-3 per minute, no fixed spacing.
import random,re
EN={"neutral":["Mm.","Mm-hmm.","Right.","Okay.","Yeah.","Haan.","Achha.","I see."],"sad":["Mm.","Oh.","Hmm.","Achha."],"surprise":["Oh!","Really?","Arre!","What?"],"happy":["Haha.","Nice!","Yeah!","Wow."],"angry":["Hmm.","Okay.","Haan."]}
HI={"neutral":["हम्म।","हाँ।","अच्छा।","हाँ हाँ।","ठीक है।","हूँ।","सही।"],"sad":["ओह।","हम्म।","अच्छा।"],"surprise":["अरे!","सच में?","क्या!","ओह!"],"happy":["हाहा।","वाह!","हाँ!"],"angry":["हम्म।","हाँ।","अच्छा।"]}
def mood(v):
    v=(v or "").lower()
    if re.search(r"sad|worr|upset|tired|hurt|anxious|lonely|scared|nervous|disappoint",v): return "sad"
    if re.search(r"surpris|shock|amaz|disbelie|alarm",v): return "surprise"
    if re.search(r"happy|excit|laugh|joy|delight|amus|teas|playful|cheer",v): return "happy"
    if re.search(r"angr|annoy|frustrat|irritat",v): return "angry"
    return "neutral"
def add(U,hindi,rng,rate=2.6):
    words=sum(len(u["text"].split()) for u in U); mins=words/2.6/60; want=max(1,round(rate*mins*rng.uniform(.7,1.3)))
    cand=[i for i,u in enumerate(U) if len(u["text"].split())>=10 and not u.get("interrupt") and "[" not in u["text"][:12]]
    rng.shuffle(cand); last=None; n=0
    for i in sorted(cand[:want]):
        bank=(HI if hindi else EN)[mood(U[i].get("emo","").partition("|")[0])]
        b=rng.choice([x for x in bank if x!=last] or bank); last=b
        U[i]["bc"]=U[i].get("bc",[])+[dict(text=b)]; n+=1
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
