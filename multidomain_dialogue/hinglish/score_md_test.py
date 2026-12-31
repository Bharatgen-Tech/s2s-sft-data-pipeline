import json,sys,statistics as S,collections,concurrent.futures as cf
F=sys.argv[1]; sys.argv=["x"]; src=open("/nvme/dhruv.patil_text_data/multidomain_night/code/audit_text.py").read(); src=src[:src.index('md=["# Text audit')]
exec(src)
N=[json.loads(l) for l in open(F)]
A={json.loads(l)["id"]:json.loads(l) for l in open("/nvme/dhruv.patil_text_data/audit/multidomain.jsonl")}
with cf.ThreadPoolExecutor(200) as ex: RV=list(ex.map(review,N))
pairs=[(A[d["source"]["md_id"]]["review"],r) for d,r in zip(N,RV) if r and A[d["source"]["md_id"]]["review"]]
print(len(N),"talks")
for k in ("natural","indian","logic","emotion"): print(k,"v1 %.1f new %.1f"%(S.mean(x[k] for x,_ in pairs),S.mean(y[k] for _,y in pairs)))
print("natural<=6: v1 %.0f%% new %.0f%%"%(100*sum(x["natural"]<=6 for x,_ in pairs)/len(pairs),100*sum(y["natural"]<=6 for _,y in pairs)/len(pairs)))
for f in ("robotic_or_written","dead_or_filler_turn","stock_phrase","cliche_ending","too_polite_no_overlap","wrong_fact","role_mixup","name_error","incoherent"):
    print(f,"v1 %.0f%% new %.0f%%"%(100*sum(f in x["flags"] for x,_ in pairs)/len(pairs),100*sum(f in y["flags"] for _,y in pairs)/len(pairs)))
C=[code(d) for d in N]; print("short %.2f long %.2f cutins %.2f"%(S.median(c['short'] for c in C),S.median(c['long'] for c in C),S.mean(c['cutins'] for c in C)))
json.dump([dict(id=d["id"],r=r) for d,r in zip(N,RV)],open(F+".scores.json","w"))
