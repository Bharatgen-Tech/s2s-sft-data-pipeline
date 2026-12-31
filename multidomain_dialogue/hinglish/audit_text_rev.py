"""31 Dec plan step 1: text audit before the training render. 3,000 random talks per set (multidomain / soda judge-pass / hinglish),
chai patches applied. (a) code checks on the sample; (b) one Qwen review per talk with a fixed flag list. Out: /nvme/.../audit/<set>.jsonl + scorecard.md"""
import json,gzip,glob,re,os,sys,random,collections,statistics as S,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import express_pass as X
R=random.Random(31); O=os.environ.get("AO","/nvme/dhruv.patil_text_data/audit/"); N=int(os.environ.get("N","3000"))
HELD=set()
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
