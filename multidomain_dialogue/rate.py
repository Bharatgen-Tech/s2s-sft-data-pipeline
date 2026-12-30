# approved hours/day over the last N minutes, new-pipeline dialogues only (they carry judge calls capped at ~3.7k tokens) and all. usage: rate.py [min]
import json,glob,os,time,sys,collections
M=int(sys.argv[1]) if len(sys.argv)>1 else 10; t=time.time(); n=p=h=tok=0; r=collections.Counter()
for f in glob.glob("/nvme/dhruv.patil_text_data/multidomain_night/out_judged/*/*.json"):
    if os.path.getmtime(f)<t-M*60: continue
    try: d=json.load(open(f))
    except Exception: continue
    n+=1; tok+=sum(x[2] for x in d["card"].get("tokens") or [])
    if d["status"]=="pass": p+=1; h+=d["est_seconds"]/3600; r[d["card"].get("judge_round")]+=1
print(f"last {M} min: written {n}, pass {p} ({100*p//max(1,n)}%) by round {dict(r)}, tokens/dialogue {tok//max(1,n)}, {h:.1f} h -> {h*1440/M:.0f} h/day, {h*60/max(1,p):.2f} min/talk")
