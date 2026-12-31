"""Hinglish-Everyday-Conversations-1M seeds -> full Hindi / Hinglish two-speaker talks with voice directions (30 Dec).
A seed is one line + one reply (Roman Hinglish, GPT-made); Qwen builds a whole conversation around that moment, written in Devanagari.
Same expressive rules and safety rule as soda_conv.py. Usage: hinglish_conv.py SHARD WORKERS [--n N]  (input /nvme/.../hinglish_conv/in/SHARD.json)"""
import collections
FAIL=collections.Counter()
import json,os,re,sys,random,time,threading,urllib.error,concurrent.futures as cf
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
- SPOKEN, NOT TRANSLATED (linguist review, 30 Dec): think in Hindi the way these two would say it aloud; never compose in English and translate. Spoken word order: the main point first, extra bits added after the verb; tag questions (ना?, है ना?, नहीं क्या?); repeating a verb for weight. No written connectors (जैसे…वैसे, जो…वो, जिससे, तथा, एवं, कि-clauses), only one पर or लेकिन in a sentence.
- PUNCTUATE EVERY PHRASE: put a mark ( , ? ! ; । — ) at the end of every phrase, where a person pauses. A mark where a person takes a breath, usually every eight to twelve words; never a comma inside a phrase (the voice actor stops at every comma, so a comma every three words sounds like a list of sentences). Punctuation marks the pauses INSIDE a turn: keep long turns long and full of real content (a story, a reason, a worry, a detail only these two know), with commas between their phrases. Never chop the talk into tiny empty lines like "मैं तो सोच रही हूँ।" / "क्या सोच रही हो अब?"; every line moves the talk forward.
- Written-translated → spoken (from the linguist):
  "बिल्कुल वैसे जैसे हमने उस बार ओबेरोई में देखा था।" → "हाँ यार! हमने उस बार ओबेरोई में देखा था ना बिल्कुल वैसे।"
  "क्या? रॉयल? मतलब सबको जोधपुरी और लहंगा पहनना पड़ेगा?" → "रॉयल थीम? मतलब सबको जोधपुरी पहनना पड़ेगा, या फिर लहंगा पहनना पड़ेगा?"
  "पर तान्वी, ये आइडिया तो कमाल का है पर प्लानिंग तो बहुत—" → "ये आइडिया तो कमाल का है; पर प्लानिंग तो बहुत—"
  "तुम्हें पता है ना भोपाल में इतने लोग कहाँ से मैनेज होंगे?" → "तुम्हें पता है ना? भोपाल में इतने लोग कहाँ से मैनेज होंगे?"
- These two are from {city}; their words, food, places and family ties fit that city today.
- Turn lengths very uneven: many of one to five words, most six to sixteen, two to four turns of twenty to forty words where someone tells a story or lets a worry out.
- Exactly {n} turns, S1 speaks first. {cuts} A real opening and a real ending (a goodbye on the phone, a natural last word in person). ENDING: {ending} Do not end with chai, tea or coffee plans unless the talk is about them. OPENING: {opener} "अरे" starts at most one line in the whole talk and "यार" appears at most twice. Decide phone or in person and stay with it.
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
RUN=lambda u: max([len(p.split()) for p in re.split(r"[,?!।;—…:.]",X.strip(u.get("text",""))) if p.strip()] or [0])
NOP=lambda x: re.sub(r"[,?!।;—…:.\s]+"," ",x).strip()
CONJ=re.compile(r"(?<=[\u0900-\u097F]{2}) (और|पर|लेकिन|तो|क्योंकि|जब|अगर|मगर|फिर)(?= [\u0900-\u097F])")

def repunct(U,idx):
    L=[U[i]["text"] for i in idx]
    try: o=X.ask("You punctuate spoken Hindi for a voice actor. For each line, put punctuation marks ( , ? ! ; । — ) only at the real phrase ends where a speaker takes a breath, usually every eight to twelve words. Never put a comma inside a phrase: not between जो/जब/अगर and its verb, not before a postposition, not between a noun and its verb. Remove commas that sit inside a phrase. The voice actor stops at every comma, so fewer is better. Keep every word, sound tag and its order exactly the same: only add or move marks. Return JSON {\"lines\": [...]} with the same number of lines.",json.dumps({"lines":L},ensure_ascii=False),.2)["lines"]
    except Exception: FAIL.update(["repunct error"]); return
    ok=0
    for i,a,b in zip(idx,L,o):
        if isinstance(b,str) and NOP(a)==NOP(b): U[i]["text"]=b; ok+=1
    FAIL.update(["repunct fixed"]*ok+["repunct changed words"]*(len(idx)-ok))

ENDINGS=["a plan is fixed (a time, a place, who does what)","one of them has to rush off for something specific to their day","a promise to call or message back after something is checked","the problem is not solved and they leave it hanging, honestly","a last joke or tease, then goodbye","thanks and a short blessing or good wish","something in their surroundings cuts the talk short (vary what: a person, a vehicle, work, a child, cooking; rarely a phone)","agreeing to disagree, a little stiffly","one person sums up what they will do now","a quick reminder of something unrelated before hanging up","warm reassurance after a worry","they simply say bye after the matter is done"]   # 31 Dec user: "why every conversation has chai at end" (25% of talks ended on चाय)
OPENERS=[   # 31 Dec: 42% of talks opened with "अरे यार!"; one opening style per talk
 "S1 goes straight into the matter with no greeting or exclamation word.",
 "S1 opens by calling the other by name, then the matter.",
 "S1 opens with a direct question.",
 "On the phone: S1 and the other greet the way people pick up a call, then the matter.",
 "S1 opens with news or something that just happened and no अरे; own words, not सुनो आज.",
 "S1 opens mid-thought, as if continuing an earlier talk; own words, not तो वो.",
 "S1 opens with a complaint or a tired sigh, no greeting word.",
 "S1 opens with a request or favour; own words, not एक काम.",
 "S1 opens with a tease or a joke about the other.",
 "S1 opens with a worry said plainly.",
 "S1 opens with something they see or hear right now.",
 "S1 opens with an opinion said strongly.",
 "S1 opens by answering something the other just said before the talk starts.",
 "S1 opens with an excited reaction, but not अरे or यार.",
]
def one(r,seed):
    R=random.Random(seed); reg=R.choices(list(REG),list(REG.values()))[0]; f,m=NAMES[reg]; city=R.choice(BIG.get(reg) or REGION_CITIES.get(reg) or ["Delhi"])
    n=R.choice([12,14,16,18,20,22,24]); lang="hi" if R.random()<.5 else "hing"; k=R.choice([0,1,1,2,2,3])
    z=R.random(); snd="This one has a light, funny side: three to five laughs or chuckles from both people, where something is really funny." if z<.5 else "Someone is worried, tired or sad here: one or two [sighs] where it fits, maybe one small chuckle." if z<.8 else "Zero or one sound in the whole talk."
    opener=R.choice(OPENERS); ending=R.choice(ENDINGS)
    sysm=W.format(opener=opener,ending=ending,lang=LANG[lang],city=city,n=n,snd=snd,cuts="Nobody breaks off or cuts in." if not k else f"{k} time{'s' if k>1 else ''} a line breaks off mid-sentence with an em dash (—) and the other cuts in at once.")
    user=f"SOURCE MOMENT (Roman Hinglish, flat):\nA: {r['a']}\nB: {r['b']}\n\nCITY: {city}. NAMES to choose from, matching each person's gender: female {', '.join(R.sample(f,2))}; male {', '.join(R.sample(m,2))}."
    note=""
    for t in range(3):
        try:
            o=X.ask(sysm,user+note,.85); U=o["turns"]
        except urllib.error.HTTPError: note="\n\nReturn valid JSON only."; continue
        except (OSError,ConnectionError) as ex:   # 31 Dec: servers down must not burn the seed (30k seeds drained as "none" when nodes were taken)
            for _ in range(60):
                time.sleep(30)
                try: o=X.ask(sysm,user+note,.85); U=o["turns"]; break
                except urllib.error.HTTPError: U=None; break
                except (OSError,ConnectionError): continue
                except Exception: U=None; break
            else: raise
            if U is None: note="\n\nReturn valid JSON only."; continue
        except Exception: note="\n\nReturn valid JSON only."; continue
        e=[]; soft=[]
        if abs(len(U)-n)>4: e.append(f"write {n} turns")
        for i,u in enumerate(U):
            s=X.strip(u.get("text",""))
            if any(ch.isalpha() and not "\u0900"<=ch<="\u097F" for ch in s): e.append(f"turn {i}: letters from another script (Latin, Cyrillic, Urdu...), write every word in Devanagari")   # 30 Dec: a name came out in Cyrillic ("Танви")
            if re.search(r"\d",s): e.append(f"turn {i}: digits")
            if re.search(r"\[(?!(?:laughs|chuckles|sighs|gasps|sniffs)\])",u.get("text","")): e.append(f"turn {i}: only the five listed sounds")
            if not DEV.search(s): e.append(f"turn {i}: no Hindi words")
        for u in U:   # 31 Dec: strip body-action phrases from the voice instead of rejecting the talk (13k rejections per shard)
            v=u.get("voice","")
            if ACT.search(v): u["voice"]=", ".join(x.strip() for x in v.split(",") if x.strip() and not ACT.search(x)) or "natural, conversational"
        a=[i for i,u in enumerate(U) if ACT.search(u.get("voice",""))]
        w=[len(X.strip(u.get("text","")).split()) for u in U]
        lp=[i for i,u in enumerate(U) if max([len(p.split()) for p in re.split(r"[,?!।;—…:.]",X.strip(u.get("text",""))) if p.strip()] or [0])>12]
        hp=[i for i,u in enumerate(U) if max([len(p.split()) for p in re.split(r"[,?!।;—…:.]",X.strip(u.get("text",""))) if p.strip()] or [0])>14]
        cm=[i for i,u in enumerate(U) if len(X.strip(u.get("text","")).split())>=10 and X.strip(u.get("text","")).count(",")>len(X.strip(u.get("text","")).split())/6]
        if cm: lp=sorted(set(lp+cm)); soft.append("too many commas inside phrases in turns "+", ".join(map(str,cm[:8]))+": keep only the breath points")   # 30 Dec ear test: comma every 3-4 words = sentence-like stops
        if lp: soft.append("punctuate every phrase end: turns "+", ".join(map(str,lp[:8]))+" have more than twelve words without a mark")   # 30 Dec linguist: 20% of turns had 11+ unpunctuated words
        wr=[i for i,u in enumerate(U) if re.search(r"जैसे.{0,40}वैसे|वैसे ही जैसे|\bजो\b.{0,40}\b(वो|वह)\b|(\bपर\b.*\bपर\b)|\bतथा\b|\bएवं\b",u.get("text",""))]
        ar=sum(u["text"].startswith("अरे") for u in U); yr=sum(u["text"].count("यार") for u in U)
        if ar>1 or yr>2 or (U and U[0]["text"].startswith(("अरे यार","अरे सुन")) and "अरे" not in opener): soft.append(f"too many अरे ({ar} lines start with it) or यार ({yr}); opening must follow: {opener}")
        if re.search(r"चाय|कॉफ़ी|कॉफी|chai|tea\b|coffee"," ".join(u["text"] for u in U[-3:]),re.I) and not re.search(r"चाय|chai|tea|coffee|कॉफ़ी",json.dumps(r,ensure_ascii=False)[:3000],re.I): soft.append("the talk ends on chai/tea/coffee: end it a different way, the way this situation would really end")   # 31 Dec
        if wr: soft.append("written or translated structure (जैसे…वैसे, जो…वो, two पर, तथा) in turns "+", ".join(map(str,wr[:6]))+": say it the spoken way")
        if sum(x>=16 for x in w)<2: soft.append("add two to four longer turns of sixteen to forty words where someone tells a story or explains a worry, with commas between phrases")
        if sum(x<=5 for x in w)<.2*len(w): soft.append(f"too few very short turns: make at least {max(3,round(.25*len(w)))} turns of one to five words (a quick reaction, a one-word answer, a question back); people do not talk in full sentences every time")   # 30 Dec pilot: only 6% of turns were 1-5 words, median 11
        if k and sum(X.strip(u.get("text","")).endswith("—") for u in U)<k: soft.append(f"{k} line(s) must break off mid-sentence with an em dash (—) and the other person cuts in at once")   # 31 Dec: 0.6 cut-ins/talk
        if len(a)>=2: e.append("voice must describe only sound, no body actions, in turns "+", ".join(map(str,a[:6])))
        T=" ".join(X.strip(u.get("text","")) for u in U)
        if o.get("safety")=="self_harm" and not re.search(r"एक चार चार एक छह|एक एक दो",T): e.append("the assistant must give Tele-MANAS एक चार चार एक छह or एक एक दो")
        if o.get("safety") and (o.get("s2") or {}).get("name")!="Assistant": e.append('in a safety talk S2 is the voice assistant named "Assistant"')
        FAIL.update(x.split(":")[0][:40] for x in e+soft)
        if not e and t>=1 and (hp or lp): repunct(U,sorted(set(hp+lp)))   # 30 Dec: cheap fix of only the flagged lines, words unchanged
        for i in [i for i,u in enumerate(U) if RUN(u)>14]: U[i]["text"]=CONJ.sub(r", \1",U[i]["text"])   # 31 Dec: comma before a conjunction inside a long run
        hp=[i for i,u in enumerate(U) if RUN(u)>14]
        if hp: soft.append("turns "+", ".join(map(str,hp[:8]))+" run more than fourteen words without any punctuation mark: add a mark where the speaker breathes")   # 31 Dec: was blocking silently (writer never told) -> 77% of seeds lost
        if not e and (not soft or t>=1): break   # 30 Dec: style rules guide rewrites, only hard rules reject (pilot 4 lost 30/30)
        note="\n\nYour last try broke these rules, fix them: "+"; ".join((e+soft)[:8])
    else: return None
    FAIL.update(["passed at try %d"%(t+1)])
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
    print("fail reasons",FAIL.most_common(10)); print("finished",c,flush=True)
