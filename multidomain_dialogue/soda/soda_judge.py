"""gpt-oss checks finished SODA talks as they arrive (30 Dec). Same judge prompt; gpt-oss agrees with itself 86% (Qwen 66%). Output: judged/<shard>.jsonl"""
import json,os,sys,time,threading,glob,collections,itertools,concurrent.futures as cf
H="/nvme/dhruv.patil_text_data/multidomain_night/"; S="/nvme/dhruv.patil_text_data/soda_conv/"; sys.path.insert(0,H+"code"); import judge as J
G=",".join(f"http://10.20.235.133:{p}/v1/chat/completions" for p in range(8100,8108)); os.makedirs(S+"judged",exist_ok=True); L=threading.Lock(); c=collections.Counter(); O=open(S+"judged/all.jsonl","a"); done=set(json.loads(l)["id"] for l in open(S+"judged/all.jsonl"))
def go(d):
    try: j=J.judge(d,G,"openai/gpt-oss-120b")
    except Exception as e: j=dict(verdict="error",scores={},issues=[])
    with L:
        c[j["verdict"]]+=1
        if j["verdict"]!="error": O.write(json.dumps(dict(id=d["id"],verdict=j["verdict"],scores=j["scores"],issues=j["issues"]),ensure_ascii=False)+"\n"); O.flush()
        if sum(c.values())%500==0: print(time.strftime("%H:%M"),dict(c),flush=True)
def stream():
    pos=collections.Counter()
    while True:
        n=0
        for f in sorted(glob.glob(S+"out/*.jsonl")):
            with open(f) as h:
                h.seek(pos[f])
                for _ in range(40):
                    p=h.tell(); l=h.readline()
                    if not l.endswith("\n"): h.seek(p); break
                    d=json.loads(l)
                    if "skip" not in d and d["id"] not in done: n+=1; yield d
                pos[f]=h.tell()
        if not n: time.sleep(20)
with cf.ThreadPoolExecutor(900) as ex:
    it=stream(); P=set(ex.submit(go,next(it)) for _ in range(900))
    while P: D,P=cf.wait(P,return_when=cf.FIRST_COMPLETED); P|=set(ex.submit(go,next(it)) for _ in D)
