import json,numpy as np,soundfile as sf,collections
from scipy.signal import resample_poly
def f0(w,sr):
    if w.ndim>1: w=w.mean(1)
    w=resample_poly(w,16000,sr) if sr!=16000 else w; sr=16000; fl=640; hp=160; out=[]
    for i in range(0,len(w)-fl,hp):
        x=w[i:i+fl]; x=x-x.mean()
        if np.sqrt((x**2).mean())<0.01: continue
        c=np.correlate(x,x,"full")[fl-1:]; lo,hi=sr//400,sr//70; k=lo+np.argmax(c[lo:hi])
        if c[k]>0.45*c[0]: out.append(sr/k)
    return np.array(out)
V=[json.loads(l) for l in open("/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/voice_registry.jsonl")]; R=[]
for v in V:
    try:
        w,sr=sf.read(v["audio_path"]); f=f0(w,sr)
        if len(f)<30: continue
        st=12*np.log2(f/np.median(f)); R.append(dict(voice_id=v["voice_id"],ds=v["dataset"],g=v["gender"],acc=v["accent"],range_st=float(np.percentile(st,95)-np.percentile(st,5)),std_st=float(st.std())))
    except Exception as e: pass
json.dump(R,open("/d/voicecheck/f0.json","w"))
by=collections.defaultdict(list)
for r in R: by[r["ds"]].append(r["range_st"])
for k,x in by.items(): x.sort(); print(f"{k:12s} n={len(x):3d} pitch range (semitones) p25 {x[len(x)//4]:.1f} median {x[len(x)//2]:.1f} p75 {x[3*len(x)//4]:.1f}")
for vid in ("sies_M717","sies_M360","spont_021","spont_066","sies_F1736"):
    r=[r for r in R if r["voice_id"]==vid]; print(vid, round(r[0]["range_st"],1) if r else "n/a")
x=sorted(r["range_st"] for r in R); print("all: p20 %.1f median %.1f"%(x[len(x)//5],x[len(x)//2]))
