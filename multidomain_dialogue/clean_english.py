"""English clean-up (30 Dec), after generation stopped at 1,000 h per domain. Originals are not changed. Writes export/keep.txt (paths), export/dropped.jsonl (path, reason), export/fixes.jsonl (sir/ma'am swaps to apply).
Order matters: broken talks first, then at most 2 per domain+situation+cause (newest first: better rhythm since 29 Dec 08:00), then thin the leaked WhatsApp line in News."""
import json,glob,os,re,collections,random,sys
from multiprocessing import Pool
H="/nvme/dhruv.patil_text_data/multidomain_night/"; sys.path.insert(0,H+"code"); from roman_hindi import frac
CHAT=re.compile(r"\b(friends?|roommates?|flatmates?|siblings?|brothers?|sisters?|cousins?|debates?|family|uncle|neighbou?rs?|college forum|group chat|colleagues?|husband|wife)\b.{0,40}\b(debates?|discuss\w*|argues?|chats?|shares?|compares?|gossip\w*)",re.I)
SELF=re.compile(r"\b(?:number|id|name|details)\b[^.?!]{0,50}\?\s*(?:\.\.\.|…)\s*(?:thank you|thanks|okay|got it)",re.I); WA=re.compile(r"whatsapp[^.?!]{0,60}(official|personal|not |trust|random)|(personal|random|unknown)[^.?!]{0,30}whatsapp",re.I)
REL=re.compile(r"whatsapp|fraud|scam|fake|cheat|forward|rumou?r|message",re.I)
def VOC(w,t): return bool(re.search(rf"(?:^|[,.?!]\s*|\b(?:hello|yes|no|okay|ok|thank you|thanks|sorry|please|namaste|good (?:morning|evening|afternoon)) )(?:{w})\b(?=\s*[,.?!—]|$)|,\s*(?:{w})\b",t,re.I))   # only when spoken TO, not "the vet sir told me"
def rd(f):
    try: d=json.load(open(f))
    except Exception: return None
    if d.get("status")!="pass": return None
    c=d["card"]; U=d["utterances"]; peer=bool(c.get("peer_known")); why=None; T=" \n".join(u["text"] for u in U)
    if frac(U)>.08: why="romanised Hindi mixed in"
    elif not peer and CHAT.search(c["situation"]): why="chat situation answered by an office"
    elif SELF.search(T): why="asks and thanks in one breath"
    elif U[-1]["text"].rstrip().endswith("—") : why="ends on a cut-off"
    fix=[]
    if not peer:
        for i,u in enumerate(U):
            g=c["caller_gender"] if u["spk"]=="S2" else c["agent"]["gender"]
            if g=="female" and VOC("sir",u["text"]) and not re.search(r"\bma'?am\b|\bmadam\b",T,re.I): fix.append((i,"sir->ma'am"))
            if g=="male" and VOC("ma'?am|madam",u["text"]) and not re.search(r"\bsir\b",T,re.I): fix.append((i,"ma'am->sir"))
    return f,c["domain"],c["situation"],str(c.get("cause"))[:200],peer,d["est_seconds"]/3600,os.path.getmtime(f),why,fix,bool(WA.search(T)) and not REL.search(c["situation"]+" "+str(c.get("cause")))
if __name__=="__main__":
    with Pool(64) as p: R=[r for r in p.imap_unordered(rd,glob.glob(H+"out_judged/*/*.json"),chunksize=400) if r]
    R.sort(key=lambda r:-r[6]); C=collections.Counter(); keep=[]; drop=[]
    for r in R:
        k=(r[1],r[2],r[3]); 
        if r[7]: drop.append((r,r[7])); continue
        if C[k]>=2: drop.append((r,"third or later with the same situation and cause")); continue
        C[k]+=1; keep.append(r)
    random.Random(5).shuffle(keep); news=[r for r in keep if r[1].startswith("News")]; w=[r for r in news if r[9]]; cut=set(r[0] for r in w[int(.03*len(news)):]); drop+=[(r,"unrelated WhatsApp-number warning (News)") for r in keep if r[0] in cut]; keep=[r for r in keep if r[0] not in cut]
    open(H+"export/keep.txt","w").write("\n".join(r[0] for r in keep)); open(H+"export/dropped.jsonl","w").write("\n".join(json.dumps(dict(path=r[0],reason=y)) for r,y in drop)); open(H+"export/fixes.jsonl","w").write("\n".join(json.dumps(dict(path=r[0],fix=r[8])) for r in keep if r[8]))
    print("approved",len(R),f"{sum(r[5] for r in R):.0f} h | kept",len(keep),f"{sum(r[5] for r in keep):.0f} h | sir/ma'am fixes in",sum(bool(r[8]) for r in keep)); Y=collections.Counter(); Z=collections.Counter()
    for r,y in drop: Y[y]+=1; Z[y]+=r[5]
    for y in Y: print(f"  dropped {Y[y]:6d} {Z[y]:5.0f} h  {y}")
    N=collections.Counter(); S=collections.Counter()
    for r in keep: N[r[1]]+=r[5]; S[r[1]]+=0 if r[4] else r[5]
    print({k[:10]:f"{v:.0f}h {100*S[k]/v:.0f}%svc" for k,v in N.most_common()})
