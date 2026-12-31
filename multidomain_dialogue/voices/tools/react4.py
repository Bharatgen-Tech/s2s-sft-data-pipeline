# 31 Dec: reaction test on IndicVoices-R candidates (same test and score as react2.py), resumable, one json line per voice
import json,os,base64,io,urllib.request,numpy as np,soundfile as sf,concurrent.futures as cf,threading
exec(open("/d/voicecheck/f0.py").read().split("V=[json")[0])
TXT="Wait, are you serious? They actually gave us the whole day off tomorrow?"
EN="Actually I was thinking we could leave a bit early tomorrow, because the traffic near the flyover gets really bad after nine."
D={"plain":"[lively, natural conversational ups and downs in pitch]","calm":"[Calm, flat, quiet, slow, low energy, natural Indian English accent]","hot":"[Excited, loud, fast, high energy, big rises and falls in pitch, natural Indian English accent]"}
URLS=os.environ.get("DRAMA","http://127.0.0.1:8023").split(",")
OUT="/d/voices3/react4.jsonl"; LK=threading.Lock()
def tts(v,d,i):
    b=json.dumps({"model":"fishaudio/drama-3","input":d+" "+(EN if "lively" in d else TXT),"voice":"default","ref_audio":"data:audio/wav;base64,"+base64.b64encode(open(v["ref"],"rb").read()).decode(),"ref_text":v["ref_text"],"response_format":"wav","max_new_tokens":600}).encode()
    u=URLS[i%len(URLS)]+"/v1/audio/speech"
    w,sr=sf.read(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,b,{"Content-Type":"application/json"}),timeout=300).read())); return (w.mean(1) if w.ndim>1 else w),sr
def feat(w,sr):
    f=f0(w,sr); n=int(.02*sr); m=len(w)//n; e=np.sqrt((w[:m*n].reshape(m,n)**2).mean(1)); e=e[e>.1*e.max()]
    return dict(f0=float(np.median(f)) if len(f) else 0,db=float(20*np.log10(np.mean(e)+1e-9)),secs=len(w)/sr)
done=set()
if os.path.exists(OUT):
    for l in open(OUT): done.add(json.loads(l)["id"])
L=[v for v in json.load(open("/d/voices3/cand4.json")) if v["id"] not in done]
old=set()
print("to test",len(L),flush=True)
def one(a):
    i,v=a
    try:
        x=feat(*tts(v,D["calm"],i)); y=feat(*tts(v,D["hot"],i)); w,sr=tts(v,D["plain"],i); n=int(.02*sr); e=np.sqrt((w[:len(w)//n*n].reshape(-1,n)**2).mean(1)); on=np.where(e>.05*e.max())[0]; v["pace_wps"]=round(21/((on[-1]-on[0]+1)*0.02),2)
        v.update(calm=x,hot=y,pitch_up_st=round(12*np.log2(y["f0"]/x["f0"]),2) if x["f0"] and y["f0"] else None,louder_db=round(y["db"]-x["db"],2))
        if v["pitch_up_st"] is not None: v["react"]=round(v["pitch_up_st"]+.5*v["louder_db"],2)
    except Exception as e: v["err"]=str(e)[:80]
    with LK: open(OUT,"a").write(json.dumps(v,ensure_ascii=False)+"\n")
with cf.ThreadPoolExecutor(int(os.environ.get("TH","6"))) as ex: list(ex.map(one,enumerate(L)))
print("done",flush=True)
