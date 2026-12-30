import json,sys,numpy as np,soundfile as sf
sys.path.insert(0,"/d/voicecheck"); exec(open("/d/voicecheck/f0.py").read().split("V=[json")[0])
k=sys.argv[1]; base=f"/d/{sys.argv[2]}/audio/{k}/"; t=json.load(open(base+"timeline.json")); w,sr=sf.read(base+"dialogue_stereo.wav")
ch={t["channels"]["left"]:0,t["channels"]["right"]:1}; meta={m["k"]:m for m in json.load(open(f"/d/{sys.argv[2]}/meta.json"))}[k]
per={}; T=[x for x in t["timeline"] if x["kind"]=="turn"]
for i,x in enumerate(T):
    seg=w[int(x["start"]*sr):int(x["end"]*sr),ch[x["speaker"]]]; f=f0(seg,sr)
    if len(f)<15: continue
    st=12*np.log2(f/np.median(f)); u=meta["utt"][i]
    per.setdefault(x["speaker"],[]).append((float(np.median(f)),float(np.percentile(st,90)-np.percentile(st,10)),u.get("energy"),u["voice"][:45]))
for s,L in per.items():
    print(f"\n{s}: turns {len(L)} | median F0 per turn varies {min(a for a,*_ in L):.0f}-{max(a for a,*_ in L):.0f} Hz | pitch movement inside a turn median {sorted(b for _,b,*_ in L)[len(L)//2]:.1f} st")
    for a,b,e,v in L[:8]: print(f"   F0 {a:5.0f} Hz  move {b:4.1f} st  energy {e}  | {v}")
