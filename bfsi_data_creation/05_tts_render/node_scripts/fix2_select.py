import json,glob,os,re,sys,collections
root,D,dry=sys.argv[1],sys.argv[2],(len(sys.argv)>3 and sys.argv[3]=="dry")
DROP=set("sies_M1300,sies_M805,spont_152,sies_M654,sies_M118,spont_179,sies_M1650,sies_F271,sies_M2013,sies_M1847,spont_071,spont_154,spont_159,sies_M1273,sies_M1823,sies_M1033,spont_039,spont_047,sies_M2148,indictimit_M33,indictimit_M26".split(","))
strip=lambda t: re.sub(r"\[[^\]]*\]","",t).strip()
cur={}   # (partkey,name) -> (timeline path, order) ; later dirs override earlier (fix_ over g_/g2_)
def order(n): return 1 if n.startswith("fix") else 0
for d in sorted(os.listdir(root+"/out"),key=order):
    m=re.match(r"^(?:g2?_|fix2?_)(review_)?(\d+k)$",d)
    if not m: continue
    key=("review/" if m.group(1) else "")+m.group(2)
    for f in glob.glob(f"{root}/out/{d}/*/BFSI-*/timeline.json"): cur[(key,f.split("/")[-2])]=f
sel=collections.defaultdict(lambda: collections.defaultdict(list)); cnt=collections.Counter()
for (key,name),f in cur.items():
    try: t=json.load(open(f))
    except: continue
    v={x["ref_id"] for x in t["refs"].values()}; why=None
    if v&DROP: why="dropped_voice"
    else:
        for u in t["timeline"]:
            w=len(strip(u["text"]).split()); dd=u["end"]-u["start"]
            if w>=6 and dd>0 and (w/dd>4.9 or w/dd<1.4): why="flagged"; break
    cnt[(key,why)]+=1
    if why: fam="i" if any(x.startswith("indictimit") for x in v) else "s"; sel[key][fam].append(name)
for k in sorted(sel): print(k,{fam:len(n) for fam,n in sel[k].items()},"of",sum(c for (kk,w),c in cnt.items() if kk==k))
print("TOTAL to re-render:",sum(len(n) for k in sel for n in sel[k].values()))
if not dry:
    for key,fams in sel.items():
        for fam,names in fams.items():
            sd=f"{root}/chunks/fix2src_{key.replace('/','_')}_{fam}"; os.system(f"rm -rf {sd}"); os.makedirs(sd)
            sub="_review/" if key.startswith("review/") else ""; part=key.split("/")[-1]
            for n in names:
                m=glob.glob(f"{D}/{part}/{sub}S*/{n}.json")
                if m: os.symlink(m[0],f"{sd}/{n}.json")
            print("SRC",key,fam,sd)
