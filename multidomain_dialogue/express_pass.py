"""Expressive pass over finished dialogues (30 Dec). One Qwen call per talk: same turns, same facts; lines get real reactions where the moment calls for it,
plus a per-line acting direction and energy 1-5 that move GRADUALLY (user 30 Dec: transitions too drastic; a closing line told to 'whisper happily' came out as a fearful hiss).
Originals are never changed; output goes to OUT/<domain>/<id>.json with card["express"].
Usage: express_pass.py OUT --n 25 [--judge-old] | --demo gen.json out.json"""
import json,os,re,sys,random,time,urllib.request,collections,concurrent.futures as cf
H="/nvme/dhruv.patil_text_data/multidomain_night/"; sys.path.insert(0,H+"code"); import judge as J
URL="@"+os.environ.get("XURLS",H+"judge_urls.txt")   # 30 Dec: express run uses its own 2 nodes (express_urls.txt); SODA uses judge_urls.txt
RULES="""FEELING MOVES LIKE IN REAL LIFE
- Decide first how much feeling this talk really has. An ordinary booking, bill or information call stays mostly level: small human colour only (a relieved laugh, a tired sigh, mild irritation, a smile). Only talks with something at stake have a real peak. Friends and family are livelier than strangers. At most one or two peaks in a talk.
- A person builds up to a peak over two or three of their own turns and comes down over two or three: worried, then upset, then shouting; shouting, then still sharp, then tired, then calm. Never from calm to shouting or from crying to cheerful in one step. Only real sudden news (a win, a shock, a joke landing) may jump, and what follows keeps a trace of it for some turns.
- Every "voice" fits the words of that line AND carries on from how the same person sounded one turn earlier ("still annoyed but listening now", "calming down, a little tired"). The other person reacts to it.
- The last two or three lines settle into the feeling the talk ends on, steady and clear: a happy talk ends warm and smiling, a solved call ends relieved, a sad one ends gentle.
"voice" = 4 to 12 plain words on tone, pace and pitch, only what a microphone hears: no gestures, faces or movement (no "arms crossed", "leaning in", "eyes down"). Clear full voice always. Do NOT use whispering, breathy, breathless, hushed, hissing, trembling, hysterical, shrieking, screaming, sobbing uncontrollably, unless the speaker is really hiding from someone or crying in that very line; never in the last three lines.
"energy" = 1 very soft, 2 quiet, 3 normal, 4 raised, 5 shouting. Most lines are 2 or 3; 5 is rare."""
FULL="""You make a finished Indian conversation sound ALIVE for a voice dataset without changing what happens. The original wording is flat: people give information politely and nobody reacts.
KEEP: the same number of turns in the same order with the same speaker, every fact, name, number, place, date, scheme, medicine and dose, who knows what when, who asks what, the language mix, and a line that breaks off with an em dash (—) still breaks off with one (no other line does). Roughly the same length per line (up to 6 words more).
CHANGE: wording, so that a real person is heard. Reactions come first ("Oh no, again?", "What! Five days?", "Arre, finally!", "Hmm. No. I don't like this."), repeated words, a half sentence, mild exaggeration, teasing between friends, a sharp question when angry. Use ! and ... and ? where the voice does it, not on every line. Plain lines may stay as they are: change nothing when a line already works. Never name one's own feeling ("I am so angry"). Staff stay professional and human: no jokes about the problem, no pet names.
SOUNDS inside a line, exactly where they happen, only [laughs] [chuckles] [sighs] [gasps] [sniffs]: funny talks 2 to 5 laughs from both people; ordinary calls 0 or 1; never a laugh near bad news; never two sounds in one line.
No Hindi words in a pure English talk. No digits, numbers stay in words. Never add new facts, promises, IDs, brand names or OTP warnings.
"""+RULES+"""
Return ONLY JSON {"feeling":"<how much feeling this talk has and its path, one short sentence>","turns":[{"i":<turn number>,"text":str,"voice":str,"energy":int}]}"""
DIRECT="""You are the voice director of an Indian conversation. Do NOT change any words. Give every line its acting direction.
"""+RULES+"""
Return ONLY JSON {"feeling":"<path of feeling, one short sentence>","turns":[{"i":<turn number>,"voice":str,"energy":int}]}"""
NAT_RULES="""NATURAL, NOT ACTED (listeners found the last version over-dramatic)
- This is a real call or chat between ordinary people, not a film or a radio play. People underplay: they are a bit annoyed, a little worried, quietly pleased. Most lines are plain talk with a small colour of feeling. When in doubt, choose less.
- At most ONE moment in the talk is clearly stronger, and only if something really happens there; many talks have none. Feeling grows and fades over several turns, and the other person reacts in a normal, everyday way.
- The last lines sound settled and ordinary, in line with how the talk ended.
"voice" = 1 to 5 everyday words for how it sounds, only what a microphone hears: "a bit annoyed", "friendly, relaxed", "tired", "worried, slower", "amused", "plain, matter of fact", "relieved". No theatre words (furious, explosive, ecstatic, bursting, booming, desperate, pleading, shocked gasp, voice cracking), no gestures, no whispering or breathy voice. Vary them: consecutive lines of one person rarely carry the same words, and make them your own, not only these examples.
"energy": 2 quiet, 3 normal, 4 raised. About two thirds of the lines are 3. 4 on at most four lines, 5 only if someone truly loses their temper, once."""
MID_VOICE=""""voice" = 5 to 12 plain words that DESCRIBE how this very line sounds: the feeling, plus pace, pitch, loudness or a smile in the voice, plus what carries over from this person's previous line. Calm, everyday description, never theatre: "annoyed, speaking a little faster, firm but controlled"; "warm and gentle, slower, reassuring"; "amused, light, a smile in the voice"; "still worried, quieter, a small pause before answering"; "businesslike and friendly, steady pace". Every line gets its own description, fitted to its words; no two lines in a talk are the same. Only what a microphone hears: no gestures or faces. Never: explosive, furious, bursting, ecstatic, booming, desperate, pleading, voice cracking, trembling, sobbing, shouting (say "loud, upset"), whispering, breathy.
"""
MID_RULES=NAT_RULES[:NAT_RULES.index('"voice" = 1 to 5')]+MID_VOICE+NAT_RULES[NAT_RULES.index('"energy": 2 quiet'):]
NAT="""You lightly polish a finished Indian conversation for a voice dataset so it sounds like two real people and not like text being read out. The feeling is real but held back. Change the lines that sound read out (the user message says how many), leave the rest word for word.
KEEP: the same number of turns in the same order with the same speaker, every fact, name, number, place, date, scheme, medicine and dose, who knows what when, who asks what, the language mix, and a line that breaks off with an em dash (—) still breaks off with one (no other line does). About the same length per line (up to 4 words more).
CHANGE only stiff or bland lines: a small real reaction first ("Oh, again?", "Hmm.", "Five days? Okay.", "Haan, tell me."), a short repeated word, a trailing "..." where someone thinks, a dry joke between friends, a sharper short question when annoyed. At most three exclamation marks in the whole talk. No stretched words, no exaggeration, no "Oh my god" unless something shocking was just said. Never name one's own feeling. Staff stay calm, professional and human.
SOUNDS inside a line, only [laughs] [chuckles] [sighs], as many as the user message says, at the exact spot in the line; a line with a sound counts as an improved line and goes into "edits"; never next to bad news.
No Hindi words in a pure English talk. No digits, numbers stay in words. Never add new facts, promises, IDs, brand names or OTP warnings.
"""+MID_RULES+"""
Return ONLY JSON {"feeling":"<path of feeling, one short sentence>","edits":[{"i":<turn number>,"text":"<the new line, really different from the old one>"}],"turns":[{"i":<EVERY turn number>,"voice":str,"energy":int}]}. "edits" holds only the lines you improve."""
LEVEL=os.environ.get("XLEVEL","natural")
SND=r"\[(laughs|chuckles|sighs|gasps|sniffs)\]"
def strip(t): return re.sub(r"\s+"," ",re.sub(r"\[[^\]]*\]","",t)).strip()
SWAP=[(r"\bwhisper\w*|\bhushed\b|\bhiss\w*|\bunder (?:his|her|their) breath\b","softly spoken"),(r"\bbreath(?:less|y|ily)\w*|\bout of breath\b|\bpanting\b","quick and lively"),(r"\bhysterical\w*|\buncontrollabl\w*","freely"),(r"\bshriek\w*|\bscream\w*|\byelling\b","loud"),(r"\btrembl\w*|\bquiver\w*|\bshaky\b","unsteady")]
THEATRE=re.compile(r"explosive|furious|bursting|ecstatic|booming|desperate|pleading|crack|sobb|shout|scream|shriek|yell|whisper|hush|hiss|breath|trembl|quiver|hysteri|uncontroll|eyebrow|eyes|leaning|nodding|gestur|shoulder|hands|smirk|implied|water running|background",re.I)
def smooth(U,texts):
    """code guard: energy of one person moves by at most 1 per own turn (one jump of 2 allowed per talk on a real outburst); closing lines steady"""
    last={}; jump=1; n=len(U)
    for i,u in enumerate(U):
        e=max(1,min(5,int(u["energy"]))); p=last.get(u["spk"])
        if p is not None and abs(e-p)>1:
            if e>p and e-p==2 and jump and "!" in texts[i] and i<n-3: jump=0
            else: e=p+(1 if e>p else -1)
        if i>=n-2: e=max(2,min(3,e))
        if LEVEL=='natural': e=max(2,min(4,e)) if not (e==5 and jump) else 4
        hide=re.search(r"\b(someone is|he is here|they will hear|quiet|shh)\b",texts[i],re.I) and i<n-3
        if LEVEL=="natural" or not hide:   # 30 Dec: drop the whole phrase; swapping single words left broken tags ("almost a softly spoken")
            ph=[x.strip(" .") for x in re.split(r"\s*[,;]\s*",u["voice"]) if x.strip(" .") and not THEATRE.search(x)]
            u["voice"]=", ".join(ph) or {2:"quiet, slower, steady",3:"plain, steady pace",4:"upset, a little louder"}.get(e,"upset, louder")
        u["energy"]=e; last[u["spk"]]=e
    return U
import threading as _th
_INF={}; _LK=_th.Lock()
def _lb_post(b):   # 30 Dec: send to the server with the fewest of our requests in flight (random routing left 3,952 queued on the slow shared node 176.23)
    cap=int(os.environ.get("LB_CAP","0"))   # 31 Dec: per-process cap per server; with many threads, load grows by itself as nodes join the list
    while True:
        us=J._urls(URL)
        with _LK:
            u=min(us,key=lambda x:(_INF.get(x,0),random.random()))
            if not cap or _INF.get(u,0)<cap: _INF[u]=_INF.get(u,0)+1; break
        time.sleep(0.5)
    try: return J._post(u,b,600)
    finally:
        with _LK: _INF[u]-=1

def ask(sys_,user,temp):
    b=json.dumps(dict(model="judge",messages=[{"role":"system","content":sys_},{"role":"user","content":user}],temperature=temp,max_tokens=5000,chat_template_kwargs={"enable_thinking":False})).encode()
    t=_lb_post(b)   # 30 Dec: random node, not least-loaded (24 processes chased the same node)
    return json.loads(t[t.index("{"):t.rindex("}")+1])
def errs(old,new,pure):
    e=[]
    for i,(u,x) in enumerate(zip(old,new)):
        t=strip(x["text"]); o=u["text"]
        if o.rstrip().endswith("—")!=t.rstrip().endswith("—"): e.append(f"turn {i}: "+("must break off with —" if o.rstrip().endswith("—") else "must not break off"))
        if re.search(r"\d",t): e.append(f"turn {i}: digits")
        if re.search(r"[^\x00-\x7f—–’‘“”…₹é]",t): e.append(f"turn {i}: other script")
        if re.search(r"\[(?!(?:laughs|chuckles|sighs|gasps|sniffs)\])",x["text"]): e.append(f"turn {i}: only the five listed sounds")
        if len(t.split())>len(o.split())+9: e.append(f"turn {i}: too long")
        if pure and re.search(r"\b(arre|yaar|haan|achha|accha|na|ji|beta|bas)\b",t,re.I): e.append(f"turn {i}: Hindi word in a pure English talk")
    return e
def express(d):
    c=d["card"]; U=d["utterances"]
    user=(f"Situation: {c['situation']}. {c.get('cause','')}\nFeeling planned: {c.get('emotion_arc','')}. Relationship: {c.get('relationship') or ('they know each other' if c.get('peer_known') else 'strangers, caller and staff')}. Language: {c.get('code_switch','')}.\nS1 {c['caller']['name']} ({c['caller']['gender']}, {c['caller'].get('age','')}), S2 {c['agent']['name']} ({c['agent']['gender']}, {c['agent']['role']}).\n\n"
          +"\n".join(f"{i}. {u['spk']} ({u['emotion']}): {u['text']}" for i,u in enumerate(U)))
    lo=round(len(U)*.28); hi=round(len(U)*.45)
    if LEVEL=="natural": user+=f"\n\nChange the wording of {lo} to {hi} of these {len(U)} lines, spread over the talk."
    if LEVEL=="natural":   # 30 Dec: left to itself the model used a sound in 2 of 279 talks
        z=random.Random(d.get("id","")).random(); grave=re.search(r"death|died|passed away|funeral|accident|cancer|icu|suicid|abuse|violence",str(c.get("cause",""))+c["situation"],re.I)
        if grave: user+="\nSounds: at most one [sighs], no laugh."
        elif c.get("peer_known"): user+="\nSounds: "+("two or three [laughs] or [chuckles], from both people, at the lightest moments (find them: teasing, a silly detail)." if z<.4 else "one [laughs], [chuckles] or [sighs] where it fits best." if z<.75 else "none.")
        else: user+="\nSounds: "+("one [sighs] or [chuckles] where it fits best." if z<.3 else "none.")
    note=""; pure="pure" in str(c.get("code_switch","")).lower()
    for k in range(3):
        try: o=ask(NAT if LEVEL=='natural' else FULL,user+note,.6 if LEVEL=='natural' else .7); T={int(x["i"]):x for x in o["turns"]}; E={int(x["i"]):x["text"] for x in o.get("edits",[])}; T=[dict(T[i],text=E.get(i,T[i].get("text") or U[i]["text"])) for i in range(len(U))]
        except Exception as x: note="\n\nReturn every turn number exactly once."; continue
        e=errs(U,T,pure)
        if LEVEL=='natural' and k<2:
            ch=sum(strip(x['text'])!=u['text'].strip() for u,x in zip(U,T))
            if ch<lo*.7: e.append(f'only {ch} lines were changed, change at least {lo}')
        if not e: break
        note="\n\nYour last try broke these rules, fix them: "+"; ".join(e[:8])
    else: return None
    N=json.loads(json.dumps(d))
    for u,x in zip(N["utterances"],T): u["text_tagged"]=x["text"].strip(); u["text"]=strip(x["text"]); u["voice"]=str(x["voice"]); u["energy"]=int(x["energy"]); u["backchannels"]=[]
    smooth(N["utterances"],[u["text"] for u in N["utterances"]]); N["card"]["express"]=dict(feeling=o.get("feeling",""),tries=k+1); return N
def main():
    if sys.argv[1]=="--demo":
        G=[r for f in sys.argv[2].split(",") for r in json.load(open(f)) if not r["v"] and "err" not in r and r["k"]!="cricket"]
        def one(r):
            U=r["turns"]; user=f"Situation: {r['sit']}\n\n"+"\n".join(f"{i}. {u['spk']}: {u['text']}" for i,u in enumerate(U))
            for _ in range(3):
                try: T={int(x["i"]):x for x in ask(DIRECT,user,.5)["turns"]}; V=[dict(spk=u["spk"].split()[0],voice=str(T[i]["voice"]),energy=T[i]["energy"]) for i,u in enumerate(U)]; break
                except Exception as x: err=x
            smooth(V,[u["text"] for u in U])
            for u,v in zip(U,V): u["voice"],u["energy"]=v["voice"],v["energy"]
            return r
        with cf.ThreadPoolExecutor(15) as ex: R=list(ex.map(one,G))
        json.dump(R,open(sys.argv[3],"w"),ensure_ascii=False,indent=1); print(len(R),"directed"); return
    OUT=sys.argv[1]; n=int(sys.argv[sys.argv.index("--n")+1]); R=random.Random(7); F=[]
    for dm in os.scandir(H+"out_judged"):
        if not dm.is_dir(): continue
        L=sorted(e.name for e in os.scandir(dm.path) if e.name.endswith(".json")); R.shuffle(L); k=0
        for f in L:
            d=json.load(open(dm.path+"/"+f))
            if d["status"]=="pass": F.append((dm.name,f,d)); k+=1
            if k==n: break
    def go(a):
        dm,f,d=a; t=time.time()
        try:
            N=express(d); old=J.judge(d,URL) if "--judge-old" in sys.argv else None
            if not N: return dm,None,old and old["verdict"],[],time.time()-t
            r=J.judge(N,URL); N["card"]["judge_express"]=r; N["status"]="pass" if r["verdict"]=="pass" else "fail"; os.makedirs(f"{OUT}/{dm}",exist_ok=True); json.dump(N,open(f"{OUT}/{dm}/{f}","w"),ensure_ascii=False)
            return dm,r["verdict"],old and old["verdict"],[i.get("issue","")[:150] for i in r["issues"] if str(i.get("severity","")).lower()=="major"],time.time()-t
        except Exception as x: return dm,"error",None,[str(x)[:100]],time.time()-t
    t0=time.time()
    with cf.ThreadPoolExecutor(300) as ex: Z=list(ex.map(go,F))
    print("new",collections.Counter(z[1] for z in Z),"old re-judged",collections.Counter(z[2] for z in Z),"both",collections.Counter((z[2],z[1]) for z in Z),f"{time.time()-t0:.0f}s"); [print("-",z[0],z[3][0]) for z in Z if z[3]][:0]
    json.dump(Z,open(OUT+"/summary.json","w"))
if __name__=="__main__": main()
