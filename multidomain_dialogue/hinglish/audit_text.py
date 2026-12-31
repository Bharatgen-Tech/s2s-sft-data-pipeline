"""31 Dec plan step 1: text audit before the training render. 3,000 random talks per set (multidomain / soda judge-pass / hinglish),
chai patches applied. (a) code checks on the sample; (b) one Qwen review per talk with a fixed flag list. Out: /nvme/.../audit/<set>.jsonl + scorecard.md"""
import json,gzip,glob,re,os,sys,random,collections,statistics as S,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import express_pass as X
R=random.Random(31); O=os.environ.get("AO","/nvme/dhruv.patil_text_data/audit/"); N=int(os.environ.get("N","3000"))
HELD={l.rstrip("\n").split("\t")[-1] for l in open("/fsx/speech_data/team_folders/dhruv.patil/sft-data/eval500/heldout_ids.txt")}
def patches(s):
    P={}
    for l in open(f"/nvme/dhruv.patil_text_data/endfix/{s}.jsonl"): p=json.loads(l); P[p["id"]]=p
    return P
def sample(s):
    out=[]
    if s=="multidomain":
        fs=glob.glob("/fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data/final/*.jsonl.gz")
        for f in fs:
            L=[l for i,l in zip(range(6000),gzip.open(f,"rt"))]; out+= [json.loads(l) for l in R.sample(L,N//len(fs)+1)]
    else:
        src={"soda":"/nvme/dhruv.patil_text_data/soda_conv/out/","hinglish":"/nvme/dhruv.patil_text_data/hinglish_conv/out/"}[s]
        ok={json.loads(l)["id"] for l in open("/nvme/dhruv.patil_text_data/soda_conv/judged/all.jsonl") if '"pass"' in l} if s=="soda" else None
        P=patches(s); fs=sorted(glob.glob(src+"*.jsonl"))
        for f in fs:
            L=[l for l in open(f) if '"utterances"' in l]; L=R.sample(L,min(len(L),N//len(fs)*3))
            k=0
            for l in L:
                d=json.loads(l)
                if ok is not None and d["id"] not in ok: continue
                if d["id"] in P: p=P[d["id"]]; d["utterances"]=d["utterances"][:p["from"]]+p["utterances"]
                out.append(d); k+=1
                if k>=N//len(fs)+1: break
    out=[d for d in out if d["id"] not in HELD]; R.shuffle(out); return out[:N]
FLAGS=["name_error","role_mixup","wrong_fact","robotic_or_written","stock_phrase","cliche_ending","cliche_opening","missing_question_mark","dead_or_filler_turn","repetition","not_indian","script_mix","unsafe","incoherent","too_polite_no_overlap"]
SYS="""You are a strict reviewer of synthetic two-person spoken conversations for training an Indian speech model.
Read the talk and return JSON {"natural":1-10,"indian":1-10,"logic":1-10,"emotion":1-10,"flags":[...],"worst_line":"<quote or empty>","note":"<one short sentence>"}.
Flags (use only these, only when clearly true): """+", ".join(FLAGS)+""".
name_error = a name used wrongly, before it was said, or swapped; role_mixup = a speaker says the other's lines; robotic_or_written = sounds read out or textbook;
stock_phrase = a phrase that every talk would use; cliche_ending/opening = a tired formula; dead_or_filler_turn = a line that adds nothing; too_polite_no_overlap = nobody interrupts or reacts, perfect turn-taking all through."""
def review(d):
    talk="\n".join(f'{u["speaker"]}: {u["text"]}' for u in d["utterances"])
    try: r=X.ask(SYS,talk,.2); r["flags"]=[f for f in r.get("flags",[]) if f in FLAGS]; return r
    except Exception as e: return None
def code(d):
    U=d["utterances"]; w=[len(u["text"].split()) for u in U]; c=d.get("card") or {}
    return dict(turns=len(U),words=sum(w),short=sum(x<=5 for x in w)/len(w),long=sum(x>=16 for x in w)/len(w),
        cutins=sum(bool(u.get("interrupts")) for u in U),bc=sum(len(u.get("backchannels") or []) for u in U)+sum(t.get("kind")=="backchannel" for t in d.get("timeline") or []),
        q=sum("?" in u["text"] for u in U)/len(U),ex=sum("!" in u["text"] for u in U)/len(U),
        same_name=bool(c.get("caller",{}).get("name") and c["caller"]["name"]==c.get("agent",{}).get("name")),
        latin_in_hindi=sum(bool(re.search(r"[A-Za-z]",re.sub(r"\[[a-z]+\]","",u["text"]))) for u in U) if any("\u0900"<=ch<="\u097F" for u in U for ch in u["text"]) else 0,
        first=" ".join(U[0]["text"].split()[:3]).lower().strip(",.!?।"),last=" ".join(U[-1]["text"].split()[:3]).lower().strip(",.!?।"))
md=["# Text audit, 31 Dec (3,000 random talks per set, chai patches applied)\n"]
for s in sys.argv[1:] or ["multidomain","soda","hinglish"]:
    D=sample(s); C=[code(d) for d in D]
    with cf.ThreadPoolExecutor(int(os.environ.get("TH","600"))) as ex: RV=list(ex.map(review,D))
    with open(O+s+".jsonl","w") as F:
        for d,c,r in zip(D,C,RV): F.write(json.dumps(dict(id=d["id"],domain=(d.get("card") or {}).get("domain"),code=c,review=r),ensure_ascii=False)+"\n")
    ok=[r for r in RV if r]; fl=collections.Counter(f for r in ok for f in r["flags"])
    ng=collections.Counter(); [ng.update({" ".join(t[i:i+4]) for t in [re.findall(r"\w+",u["text"].lower())] for i in range(len(t)-3)}) for d in D for u in d["utterances"]]
    md.append(f"## {s}: {len(D)} talks, {len(ok)} reviewed\n")
    md.append("scores (median): "+", ".join(f"{k} {S.median(r.get(k,0) for r in ok):.0f}" for k in ("natural","indian","logic","emotion"))+f"; talks with natural<=6: {100*sum(r.get('natural',10)<=6 for r in ok)/len(ok):.1f}%\n")
    md.append("flags (% of talks): "+", ".join(f"{k} {100*v/len(ok):.1f}" for k,v in fl.most_common())+"\n")
    md.append(f"code: turns median {S.median(c['turns'] for c in C)}, short-turn share {S.median(c['short'] for c in C):.2f}, long-turn share {S.median(c['long'] for c in C):.2f}, cut-ins/talk {S.mean(c['cutins'] for c in C):.2f} (0 in {100*sum(c['cutins']==0 for c in C)/len(C):.0f}%), backchannels/talk {S.mean(c['bc'] for c in C):.2f}, question lines {100*S.mean(c['q'] for c in C):.0f}%, ! lines {100*S.mean(c['ex'] for c in C):.0f}%, same-name talks {sum(c['same_name'] for c in C)}, lines with Latin in Hindi talks {sum(c['latin_in_hindi'] for c in C)}\n")
    md.append("top openings: "+"; ".join(f"'{k}' {100*v/len(C):.1f}%" for k,v in collections.Counter(c['first'] for c in C).most_common(6))+"\n")
    md.append("top last-line starts: "+"; ".join(f"'{k}' {100*v/len(C):.1f}%" for k,v in collections.Counter(c['last'] for c in C).most_common(6))+"\n")
    md.append("4-word phrases in most talks: "+"; ".join(f"'{k}' {100*v/len(D):.1f}%" for k,v in ng.most_common(12))+"\n")
    md.append("worst lines (natural<=5): "+" | ".join(r.get("worst_line","")[:90] for r in ok if r.get("natural",10)<=5)[:1500]+"\n")
    open(O+"scorecard.md","w").write("\n".join(md)); print("done",s,flush=True)
