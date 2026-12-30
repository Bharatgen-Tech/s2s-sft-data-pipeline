"""30 Dec: how repeatable is the judge? Same 300 approved talks: old text and natural-level text, each judged twice by Qwen and twice by gpt-oss."""
import json,sys,os,random,time,collections,concurrent.futures as cf
H="/nvme/dhruv.patil_text_data/multidomain_night/"; sys.path.insert(0,H+"code"); import express_pass as X, judge as J
G=",".join(f"http://10.20.235.133:{p}/v1/chat/completions" for p in range(8100,8108)); O=H+"express_nat/"; os.makedirs(O,exist_ok=True)
F=[]
for dm in os.scandir(H+"express_test"):
    if dm.is_dir(): F+=[(dm.name,e.name) for e in os.scandir(dm.path)]
F=sorted(F)
def go(a):
    dm,f=a; d=json.load(open(f"{H}out_judged/{dm}/{f}")); r={}
    def q(k,x,u,m):
        try: j=J.judge(x,u,m); return k,(j["verdict"],[(str(i.get("severity","")).lower(),i.get("turn"),str(i.get("issue",""))[:160]) for i in j["issues"]],sum(j["scores"].values())/7 if j["scores"] else 0)
        except Exception as e: return k,("error",[],0)
    try: n=X.express(d)
    except Exception: n=None
    if n: json.dump(n,open(O+dm+"__"+f,"w"),ensure_ascii=False)
    T=[(f"{w}_{m}{i}",x,X.URL if m=="qwen" else G,"judge" if m=="qwen" else "openai/gpt-oss-120b") for w,x in (("old",d),("new",n)) if x for m in ("qwen","oss") for i in (1,2)]
    with cf.ThreadPoolExecutor(8) as ex: r=dict(ex.map(lambda t:q(*t),T))
    return dm+"/"+f,r
t0=time.time()
with cf.ThreadPoolExecutor(300) as ex: R=dict(ex.map(go,F))
json.dump(R,open(O+"_agree.json","w")); print(len(R),f"{time.time()-t0:.0f}s")
for w in ("old","new"):
    for m in ("qwen","oss"):
        P=[(r[f"{w}_{m}1"][0],r[f"{w}_{m}2"][0]) for r in R.values() if f"{w}_{m}1" in r]; P=[p for p in P if "error" not in p]; print(w,m,"n",len(P),"pass %",round(100*sum(x=="pass" for p in P for x in p)/max(1,2*len(P))),"agree with itself %",round(100*sum(a==b for a,b in P)/max(1,len(P))),collections.Counter(P))
