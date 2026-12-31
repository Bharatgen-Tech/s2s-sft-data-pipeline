"""31 Dec text audit -> multi-domain v2. The v1 multi-domain talks scored natural 6/10 (75% robotic, 50% filler turns, stock service
phrases); a line-by-line polish only reached 6.9. v2 writes each talk again from ITS OWN scene card (same people, names, city,
situation, cause, facts, emotion arc, outcome, barge-ins) with the SODA/Hinglish writer rules that score natural 8.
Output rows look like SODA rows (card + utterances, no timeline): backchannels/timing come from bcpass at render.
Usage: md_v2.py IN_PART OUT_FILE THREADS  |  md_v2.py --test N"""
import json,re,os,sys,random,gzip,glob,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import express_pass as X, soda_conv as SC
L=SC.W.split("\n"); keep=[l for l in L[1:19] if l.strip()]   # the writing rules (Indian, sound-only voice, spoken, ends, natural-not-acted, voice/energy)
keep=[l for l in keep if not l.startswith("- Keep the core event")]
W2=("""You write ONE real Indian conversation for a voice dataset from a scene card. The card fixes the two people (names, ages, gender, where they are from), the city, the situation, the cause, the facts that must be correct, how feelings move, the outcome and how often someone cuts in. Write it fresh; nothing is copied.
- Use the card's names, roles and city exactly.
- FACTS: say only what the card's FACTS support or what any Indian would know for sure. No invented rules, fees, deadlines, laws, technology or procedures. If the card's CAUSE sounds implausible, keep the problem but give it an ordinary real cause (a typo, a missed SMS, a wrong form, a network outage, a busy office). When a person is unsure, they say so ("I think…", "let me check", "not sure, ask at the counter").
- It is a real phone call or chat, not a script or a public service message. Nobody lectures. An agent gives steps one at a time and checks ("Done? Okay, now…"); the caller mishears a number or a word and asks again, repeats it back, gets something wrong and is corrected, goes off on a small worry of their own.
- A service call sounds like a real Indian call centre or office desk: no "How can I help you", "Thank you for calling", "Have a good day", "Is there anything else"; the agent is a real person (busy, warm, brisk, tired). Friends talk like friends: gossip, opinion, teasing, worry, their own lives; never a summary of the news.
- No filler lines that only agree ("I know.", "That makes sense.", "True.", "Exactly.", "Right."): a short line is a real reaction with feeling, a question back, or a half-sentence.
- Give it life: one small detail only these two know (a name, a habit, a past event), and one moment where they disagree, misunderstand or get emotional.
- One or two longer turns where a person tells what happened to THEM or what they feel, never an explanation of rules.
- At least one moment where they talk over each other: a line breaks off with an em dash (—) and the other jumps in.
"""+"\n".join(keep)+"""
- Punctuation for a voice actor: "?" on every question, "!" only on strong feeling, "…" for trailing off (rare).
Return ONLY JSON {{"turns":[{{"spk":"S1"|"S2","text":str,"voice":str,"energy":int,"emotion":"<one word>"}}]}}
S1 = {s1}. S2 = {s2}.""")
def card_text(d):
    c=d["card"]; p=d.get("plan") or {}
    f="\n".join("- "+x for x in (p.get("facts") or [])[:8])
    return (f"DOMAIN: {c.get('domain')}\nSITUATION: {c.get('situation')}\nSETTING: {p.get('setting') or c.get('medium')}\nCAUSE: {c.get('cause')}\n"
        f"CALLER: {c['caller'].get('name')}, {c['caller'].get('desc','')[:300]}\nOTHER: {c['agent'].get('name')}, {c['agent'].get('desc') or c['agent'].get('role')} (role: {p.get('agent_role') or c['agent'].get('role')})\n"
        f"FEELINGS: {c.get('emotion_arc')} ({c.get('intensity')}). OUTCOME: {c.get('outcome')}. CALLER BEHAVIOUR: {c.get('caller_behaviour')}. AGENT STYLE: {c.get('agent_style')}.\n"
        f"OPENING: {c.get('opening')}. LANGUAGE: {c.get('code_switch')}.\nFACTS:\n{f}")
import audit_text_rev as AR   # the audit reviewer (same prompt as the scorecard)
def one(d,seed=None):
    o=one_(d,seed)
    if o is None: return None
    r=AR.review(dict(utterances=[dict(speaker=u["speaker"],text=u["text"]) for u in o["utterances"]]))
    o["review1"]=r
    bad=r and (r.get("natural",10)<7 or {"wrong_fact","robotic_or_written","dead_or_filler_turn","incoherent","stock_phrase"}&set(r.get("flags",[])))
    if not bad: o.pop("_U",None); return o
    fx=("\n\nA reviewer read your last version and said: "+str(r.get("note",""))+" Problems: "+", ".join(r.get("flags",[]))+
        (". Worst line: \""+str(r.get("worst_line",""))+"\"" if r.get("worst_line") else "")+". Write the talk again, fixing these; keep the card's people and facts.")
    o2=one_(d,seed,note_extra=fx)
    if o2 is None: o.pop("_U",None); return o
    o2["review1"]=r; o2["rewritten_after_review"]=True; o2.pop("_U",None); return o2
def one_(d,seed=None,note_extra=None):
    c=d["card"]; R=random.Random(seed if seed is not None else hash(d["id"]))
    n=max(12,min(28,int(c.get("turns") or len(d["utterances"]))+R.choice([0,2,4]))); n+=n%2
    k=2 if "twice" in str(c.get("barge_in")) else 1   # 31 Dec: every talk has at least one cut-in (audit: 91% too polite)
    pure=str(c.get("code_switch","")).lower().startswith("pure")
    first="S2" if c.get("first_speaker")=="S2" else "S1"
    a,b=c["caller"],c["agent"]
    sysm=W2.format(n=n,short=max(3,round(.22*n)),first=first,snd="",cuts="Nobody breaks off or cuts in." if not k else f"{k} time{'s' if k>1 else ''} a line breaks off mid-sentence with an em dash (—) and the other cuts in at once.",
        lang="Pure English, not one Hindi word." if pure else "English with the Indian words these people really use.",s1=f"{a['name']} (the caller/visitor)",s2=f"{b['name']} ({b.get('role') or 'the other person'})")
    note=note_extra or ""
    for t in range(3):
        try: o=X.ask(sysm,card_text(d)+note,.85); U=o["turns"]
        except Exception: note="\n\nReturn valid JSON only."; continue
        e=[]
        if not isinstance(U,list) or abs(len(U)-n)>4: e.append(f"write {n} turns"); U=U if isinstance(U,list) else []
        for i,u in enumerate(U):
            s=X.strip(u.get("text",""))
            if not s: e.append(f"turn {i}: no words")
            if re.search(r"\d",s): e.append(f"turn {i}: digits")
            if re.search(r"[^\x00-\x7f—–’‘“”…₹é]",s): e.append(f"turn {i}: other script")
            if pure and re.search(r"\b(arre|yaar|haan|achha|accha|na|ji|beta|bas)\b",s,re.I): e.append(f"turn {i}: Hindi word")
        T=" ".join(X.strip(u.get("text","")) for u in U)
        if re.search(r"how can i help|thank you for calling|have a (good|nice|great) day|anything else i can",T,re.I): e.append("no stock service phrases")
        w=[len(X.strip(u.get("text","")).split()) for u in U]
        soft=[]
        if U and sum(x<=5 for x in w)<.18*len(w): (e if t<2 else soft).append(f"make at least {max(3,round(.22*len(w)))} turns of only one to five words (a quick reaction, a one-word answer, a question back)")
        if U and sum(x>=16 for x in w)<1: (e if t<2 else soft).append("one or two turns of sixteen words or more where a person tells what happened to them")
        if re.search(r"(^|\n)\S+: (I know|That makes sense|True|Exactly|Right)\.",chr(10).join(u.get("speaker","")+": "+X.strip(u.get("text","")) for u in U)): soft.append("replace the filler agreement lines")
        if k and sum(X.strip(u.get("text","")).endswith("—") for u in U)<k: (e if t<2 else soft).append(f"{k} line(s) must break off with an em dash (—)")
        if not e and (not soft or t>=1): break
        note="\n\nYour last try broke these rules, fix them: "+"; ".join((e+soft)[:8])
    else: return None
    SC.tagfix(U); X.smooth(U,[X.strip(u["text"]) for u in U])
    nm={"S1":a["name"],"S2":b["name"]}
    return dict(id=d["id"]+"_v2",source=dict(md_id=d["id"]),card=dict(c),
        utterances=[dict(spk=u["spk"],speaker=nm.get(u["spk"],u["spk"]),text=X.strip(u["text"]),text_tagged=u["text"].strip(),voice=u.get("voice",""),energy=int(u.get("energy") or 3),emotion=u.get("emotion",""),interrupts=bool(i and X.strip(U[i-1]["text"]).endswith("—")),backchannels=[]) for i,u in enumerate(U)],
        md_v2=True,punct=True,_U=U)
if __name__=="__main__":
    if sys.argv[1]=="--test":
        A={json.loads(l)["id"]:json.loads(l) for l in open("/nvme/dhruv.patil_text_data/audit/multidomain.jsonl")}
        ids=set(random.Random(5).sample(sorted(A),int(sys.argv[2]))); D=[]
        for f in glob.glob("/fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data/final/*.jsonl.gz"):
            for i,l in zip(range(6000),gzip.open(f,"rt")):
                if l[8:40].split('"')[0] in ids or json.loads(l)["id"] in ids: D.append(json.loads(l))
        with cf.ThreadPoolExecutor(200) as ex: N=list(ex.map(one,D))
        out=[x for x in N if x]; print("written",len(out),"of",len(D))
        open(os.environ.get("TOUT","/nvme/dhruv.patil_text_data/audit/md_v2_test.jsonl"),"w").write("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out))
