"""31 Dec text audit: multi-domain talks read written/robotic (natural median 6/10; 75% robotic, 50% filler turns, stock service
phrases). Rewrites every line to real spoken Indian English, keeping: line count, speaker per line, facts/names/numbers/brands,
cut-offs (— and the next line jumping in), so the timeline (backchannels, interrupts) still fits. Also does the punctuation pass."""
import json,re,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import express_pass as X
SYS="""You turn a written-sounding conversation into how two real Indian people would actually say it out loud. Domain: {dom}. Situation: {sit}
Rewrite EVERY line, same number of lines, same speaker on each line, in the same order. Keep every fact, name, number, brand, place, office and step exactly.
Make it sound spoken, not read:
- Contractions and everyday Indian English ("I'm", "it's", "na?", "haan", "achha", "arre", "yaar" between friends, "ji"/"sir"/"madam" in service calls) — mixed in naturally, not on every line.
- Replace filler lines ("I know.", "That makes sense.", "True.", "Exactly.", "Okay.") with a real reaction that carries feeling or a small new detail, a question back, a joke, a worry, a half-thought.
- Vary length a lot: several one-to-four-word reactions, and two to four longer turns where someone explains or tells something (sixteen to forty words, with commas between phrases).
- Service calls: no stock formulas ("How can I help you", "Thank you for calling", "Have a good day", "Is there anything else"); agents sound like real local staff, a bit busy, warm or brisk; callers ramble, hesitate, repeat a number, get annoyed or relieved.
- People react to each other's feelings; small talk is fine; a news topic is discussed as gossip/opinion, not summarised.
- A line ending in an em dash (—) must still break off mid-sentence, and the next line still jumps in.
- The ending must not be a bare "Bye"/"Goodbye"/"You're welcome": close the way this situation would really end.
- Punctuation for a voice actor: "?" on every question, "!" only on strong feeling, "…" for trailing off (rare), a comma where a breath goes; no comma every few words.
Return JSON {{"lines":["...", "..."]}} with exactly {n} lines, text only (no speaker names)."""
CAP=lambda t:set(re.findall(r"\b[A-Z][a-zA-Z]{2,}\b",t))-{"The","And","But","Yes","Okay","Hello","Sir","Madam","Thank","Thanks","What","When","Why","How","Who","Where","That","This","Then","They","There","Please","Hi","Hey","Arre","Achha","Haan","Bye","Good","Well","Also","Just","Can","Did","Does","Will","Let","Not","Now","Right","Sure","Great","You","Your","Are","Is","It","We","My","Our","So","Oh","No","Do","Have","Has","Its","For","If","Ji"}
def nat(d,temp=.8):
    U=d["utterances"]; c=d.get("card") or {}; n=len(U)
    talk="\n".join(f'{i+1}. {u["speaker"]}: {u["text"]}' for i,u in enumerate(U))
    sysm=SYS.format(dom=c.get("domain",""),sit=c.get("situation",""),n=n)
    for _ in range(3):
        try: L=X.ask(sysm,talk,temp)["lines"]
        except Exception: continue
        if not isinstance(L,list) or len(L)!=n or not all(isinstance(x,str) and x.strip() for x in L): continue
        L=[re.sub(r"^\s*\d+\.\s*","",re.sub(r"^\s*\w[\w .']{0,20}:\s+","",x)).strip() for x in L]
        if any(U[i]["text"].rstrip().endswith("—")!=L[i].rstrip().endswith("—") for i in range(n)): continue
        before=CAP(" ".join(u["text"] for u in U)); after=CAP(" ".join(L))
        if before and len(before&after)/len(before)<0.8: continue   # names/brands/places kept
        new=json.loads(json.dumps(d))
        for u,t in zip(new["utterances"],L): u["text"]=t; u["text_tagged"]=t
        for t in new.get("timeline") or []:
            if t.get("kind")=="turn" and t.get("idx") is not None and t["idx"]<n: t["text"]=L[t["idx"]]
        new["naturalised"]=True; new["punct"]=True; return new
    return None
if __name__=="__main__":
    import gzip,glob,random,concurrent.futures as cf
    A={json.loads(l)["id"]:json.loads(l) for l in open("/nvme/dhruv.patil_text_data/audit/multidomain.jsonl")}
    ids=random.Random(5).sample(sorted(A),200); D=[]
    for f in glob.glob("/fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data/final/*.jsonl.gz"):
        for i,l in zip(range(6000),gzip.open(f,"rt")):
            j=json.loads(l)
            if j["id"] in ids: D.append(j)
    with cf.ThreadPoolExecutor(200) as ex: N=list(ex.map(nat,D))
    out=[n for n in N if n]; print("rewritten",len(out),"of",len(D))
    open("/nvme/dhruv.patil_text_data/audit/md_nat_test.jsonl","w").write("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out))
