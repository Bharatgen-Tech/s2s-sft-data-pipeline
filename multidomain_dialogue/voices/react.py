import json,base64,io,urllib.request,numpy as np,soundfile as sf,concurrent.futures as cf
exec(open("/d/voicecheck/f0.py").read().split("V=[json")[0])
V=[json.loads(l) for l in open("/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/voice_registry.jsonl")]
TXT="Wait, are you serious? They actually gave us the whole day off tomorrow?"
D={"calm":"[Calm, flat, quiet, slow, low energy, natural Indian English accent]","hot":"[Excited, loud, fast, high energy, big rises and falls in pitch, natural Indian English accent]"}
def tts(v,d):
    b=json.dumps({"model":"fishaudio/drama-3","input":d+" "+TXT,"voice":"default","ref_audio":"data:audio/wav;base64,"+base64.b64encode(open(v["audio_path"],"rb").read()).decode(),"ref_text":v["ref_text"],"response_format":"wav","max_new_tokens":600}).encode()
    w,sr=sf.read(io.BytesIO(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8023/v1/audio/speech",b,{"Content-Type":"application/json"}),timeout=300).read())); return (w.mean(1) if w.ndim>1 else w),sr
def feat(w,sr):
    f=f0(w,sr); n=int(.02*sr); m=len(w)//n; e=np.sqrt((w[:m*n].reshape(m,n)**2).mean(1)); e=e[e>.1*e.max()]
    return dict(f0=float(np.median(f)) if len(f) else 0,db=float(20*np.log10(np.mean(e)+1e-9)),secs=len(w)/sr)
def one(v):
    try:
        a=feat(*tts(v,D["calm"])); b=feat(*tts(v,D["hot"]))
        return dict(voice_id=v["voice_id"],ds=v["dataset"],g=v["gender"],acc=v["accent"],calm=a,hot=b,pitch_up_st=round(12*np.log2(b["f0"]/a["f0"]),2) if a["f0"] and b["f0"] else None,louder_db=round(b["db"]-a["db"],2),faster=round(a["secs"]/b["secs"],2))
    except Exception as e: return dict(voice_id=v["voice_id"],err=str(e)[:80])
with cf.ThreadPoolExecutor(4) as ex: R=list(ex.map(one,V))
json.dump(R,open("/d/voicecheck/react.json","w")); print("done",len(R),sum("err" in r for r in R))
