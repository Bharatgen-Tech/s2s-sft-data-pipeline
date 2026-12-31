# 31 Dec: in-dialogue liveliness = pitch movement inside two ordinary lively lines (EN + HI), plus pace; resumable
import json,os,base64,io,urllib.request,numpy as np,soundfile as sf,concurrent.futures as cf,threading
exec(open("/d/voicecheck/f0.py").read().split("V=[json")[0])
L1=("en","[lively, natural conversational ups and downs in pitch] Actually I was thinking we could leave a bit early tomorrow, because the traffic near the flyover gets really bad after nine.",21)
L2=("hi","[lively, natural conversational ups and downs in pitch] अरे सुनो, कल शाम को मम्मी के घर चलें? बहुत दिन हो गए, वो भी याद कर रही थीं।",19)
OUT="/d/voices3/lively.jsonl"; LK=threading.Lock()
reg=[json.loads(l) for l in open("/d/voices3/voice_registry_v4tmp.jsonl")]+[json.loads(l) for l in open("/fsx/speech_data/team_folders/dhruv.patil/sft-data/voices_v2/voice_registry_new_only.jsonl")]
seen=set(); V=[]
for v in reg:
    k=(v["voice_id"],v["audio_path"])
    if k not in seen: seen.add(k); V.append(v)
done=set()
if os.path.exists(OUT): done={(json.loads(l)["voice_id"],json.loads(l)["audio_path"]) for l in open(OUT)}
V=[v for v in V if (v["voice_id"],v["audio_path"]) not in done]; print("to test",len(V),flush=True)
def one(v):
    r=dict(voice_id=v["voice_id"],audio_path=v["audio_path"])
    try:
        for lang,t,n in (L1,L2):
            b=json.dumps({"model":"fishaudio/drama-3","input":t,"voice":"default","ref_audio":"data:audio/wav;base64,"+base64.b64encode(open(v["audio_path"],"rb").read()).decode(),"ref_text":v["ref_text"],"response_format":"wav","max_new_tokens":800}).encode()
            w,sr=sf.read(io.BytesIO(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8023/v1/audio/speech",b,{"Content-Type":"application/json"}),timeout=300).read()))
            w=w.mean(1) if w.ndim>1 else w; f=f0(w,sr); st=12*np.log2(f/np.median(f)) if len(f)>10 else np.zeros(1)
            m=int(.02*sr); e=np.sqrt((w[:len(w)//m*m].reshape(-1,m)**2).mean(1)); on=np.where(e>.05*e.max())[0]
            r[lang+"_move"]=round(float(np.percentile(st,90)-np.percentile(st,10)),2); r[lang+"_wps"]=round(n/((on[-1]-on[0]+1)*0.02),2)
    except Exception as ex: r["err"]=str(ex)[:80]
    with LK: open(OUT,"a").write(json.dumps(r)+"\n")
with cf.ThreadPoolExecutor(8) as ex: list(ex.map(one,V))
print("done",flush=True)
