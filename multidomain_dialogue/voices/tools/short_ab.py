import json,base64,io,urllib.request,numpy as np,soundfile as sf,concurrent.futures as cf,statistics as S
reg={json.loads(l)["voice_id"]:json.loads(l) for l in open("/d/voices3/voice_registry_v4tmp.jsonl")}
reg.update({json.loads(l)["voice_id"]:json.loads(l) for l in open("/fsx/speech_data/team_folders/dhruv.patil/sft-data/voices_v2/voice_registry_new_only.jsonl")})
V=["v2_rasa_Hindi_train_5666","v2_ivr_Hindi_003234","v3_ivr_assamese_Assamese_045266","v3_ivr_hindi_Hindi_012152"]
T=[("Understood, sir.","Professional, polite, steady acknowledgement"),("Haan, bilkul.","Warm, agreeing, friendly"),("What happened?","Worried, alarmed question"),("Okay, thank you.","Grateful, relieved"),("Really?","Surprised, curious"),("No, not yet.","Tired, a little annoyed")]
ARM={"full":lambda d:f"[{d}, lively, natural conversational ups and downs in pitch, natural Indian English accent]",
     "short":lambda d:f"[{d.split(',')[0]}, quick natural reply]",
     "none":lambda d:""}
def say(v,t,a,d):
    r=reg[v]; inp=(ARM[a](d)+" "+t).strip()
    b=json.dumps({"model":"fishaudio/drama-3","input":inp,"voice":"default","ref_audio":"data:audio/wav;base64,"+base64.b64encode(open(r["audio_path"],"rb").read()).decode(),"ref_text":r["ref_text"],"response_format":"wav","max_new_tokens":400}).encode()
    w,sr=sf.read(io.BytesIO(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8023/v1/audio/speech",b,{"Content-Type":"application/json"}),timeout=300).read()))
    w=w.mean(1) if w.ndim>1 else w; n=int(.01*sr); e=np.sqrt((w[:len(w)//n*n].reshape(-1,n)**2).mean(1)); on=np.where(e>.05*e.max())[0]
    return (on[-1]-on[0]+1)*0.01
jobs=[(v,t,d,a) for v in V for t,d in T for a in ARM for rep in (0,1)]
with cf.ThreadPoolExecutor(8) as ex: R=list(ex.map(lambda j:(j[3],len(j[1].split()),say(j[0],j[1],j[3],j[2])),jobs))
for a in ARM: x=[s for aa,n,s in R if aa==a]; y=[n/s for aa,n,s in R if aa==a]; print(a,"speech secs median %.2f  words/s %.2f"%(S.median(x),S.median(y)))
