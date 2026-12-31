"""31 Dec: apply emopunct (LLM, punctuation only, words checked) + qfix to eval500 in place; sets text_tagged and text, adds "punct": true."""
import json,re,sys,concurrent.futures as cf
sys.path.insert(0,"/nvme/dhruv.patil_text_data/wt_multidomain/multidomain_dialogue/voices"); sys.path.insert(0,"/tmp/claude-2015/s/055105423159/scratchpad/matched2")
from emopunct import emopunct
O="/nvme/dhruv.patil_text_data/eval500/"
def one(d):
    U=d["utterances"]; V=[dict(text=u.get("text_tagged") or u["text"],voice=u.get("voice") or u.get("emotion","")) for u in U]
    for u,t in zip(U,emopunct(V)):
        u["text_tagged"]=t; u["text"]=re.sub(r"\s{2,}"," ",re.sub(r"\[[^\]]*\]","",t)).strip()
    d["punct"]=True; return d
for s in (sys.argv[1].split(",") if len(sys.argv)>1 else ("multidomain","soda","hinglish")):
    D=[json.loads(l) for l in open(O+s+".jsonl")]
    if all(d.get("punct") for d in D): continue
    with cf.ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv)>2 else 900) as ex: D=list(ex.map(one,D))
    open(O+s+".jsonl","w").write("".join(json.dumps(d,ensure_ascii=False)+"\n" for d in D)); print(s,len(D),"done",flush=True)
