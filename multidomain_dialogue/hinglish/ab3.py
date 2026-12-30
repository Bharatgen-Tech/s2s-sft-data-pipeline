exec(open("/d/abtest/ab.py").read().split("for i,(d,en,x)")[0])
import numpy as np
H="natural everyday spoken Hindi, North Indian accent, clear full voice, spontaneous and lively"
B="हाँ यार! सबको अपने फेवरेट गाने{}गाने का मौका मिलेगा।"
def gap(w,sr):   # longest pause after the first second (skip the 'हाँ यार!' pause by taking pauses in the 2nd half)
    n=int(.01*sr); m=len(w)//n; e=np.sqrt((w[:m*n].reshape(m,n)**2).mean(1)); q=e<.08*e.max(); r=[];c=0;st=0
    for j,x in enumerate(q):
        if x:
            if not c: st=j
            c+=1
        else:
            if c and st>.45*m: r.append(c)
            c=0
    return max(r or [0])/100
for k,sep in {"none":" ","comma":", ","dash":" - ","ellipsis":"… ","semicolon":"; "}.items():
    for v in ("spont_066",):
        for rep in range(2):
            w,sr=tts(v,f"[Excited, happy, high energy, animated, {H}] "+B.format(sep)); sf.write(f"/d/abtest/gaane_{k}_{rep}.mp3",w,sr,format="MP3"); print(k,rep,"pause between gaane: %.2f s"%gap(w,sr),"len %.1f"%(len(w)/sr),flush=True)
