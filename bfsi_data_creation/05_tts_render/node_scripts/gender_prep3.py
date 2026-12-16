import os,sys,re,hashlib,json,glob
src,cd,cs,skipdir=sys.argv[1],sys.argv[2],int(sys.argv[3]),(sys.argv[4] if len(sys.argv)>4 else "")
done=set()
if skipdir:   # dialogues already rendered AND uploaded in an earlier run (batch has the .uploaded marker)
    for m in glob.glob(skipdir+"/*/.uploaded"):
        b=os.path.dirname(m)
        for d in os.listdir(b):
            if d.startswith("BFSI-") and os.path.exists(f"{b}/{d}/dialogue.wav"): done.add(d)
fs=[]
for r,ds,f in os.walk(src):
    ds[:]=sorted(d for d in ds if not d.startswith("_") and d!="logs")
    for x in sorted(f):
        if x.endswith(".json") and not x.startswith(("report","source_map","timeline")): fs.append(os.path.join(r,x))
fs.sort(); skipped=0
SIR=re.compile(r"\bsir\b"); MAD=re.compile(r"\b(madam|ma'am)\b")
def cue(t):
    s,m=bool(SIR.search(t)),bool(MAD.search(t))
    return "M" if s and not m else "F" if m and not s else None
groups={}; unk=0
for p in fs:
    k=os.path.basename(p)[:-5]
    if k in done: skipped+=1; continue
    u=json.load(open(p))["utterances"]
    al=" ".join(x["text"] for x in u if x["speaker"]=="S2").lower(); cl=" ".join(x["text"] for x in u if x["speaker"]=="S1").lower()
    a=cue(cl); c=cue(al)
    if a is None: a="FM"[int(hashlib.md5((k+"a").encode()).hexdigest(),16)%2]; unk+=1
    if c is None: c="FM"[int(hashlib.md5((k+"c").encode()).hexdigest(),16)%2]; unk+=1
    groups.setdefault(a+c,[]).append(p)
PFX=os.environ.get('PREFIX','n'); os.makedirs(cd,exist_ok=True); n=0
for g in sorted(groups):
    L=groups[g]
    for i in range(0,len(L),cs):
        d=f"{cd}/{PFX}{n:04d}_{g}"; os.makedirs(d+"/S00"); n+=1
        for p in L[i:i+cs]: os.symlink(p,f"{d}/S00/{os.path.basename(p)}")
print(len(fs),"dialogues,",skipped,"already done,",n,"chunks; groups",{g:len(v) for g,v in groups.items()},"| fallback:",unk)
