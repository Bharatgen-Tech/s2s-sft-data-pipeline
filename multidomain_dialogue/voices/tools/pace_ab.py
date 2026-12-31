import json,base64,io,urllib.request,numpy as np,soundfile as sf,concurrent.futures as cf,statistics as S
reg={json.loads(l)["voice_id"]:json.loads(l) for l in open("/fsx/speech_data/team_folders/dhruv.patil/sft-data/voices_v2/voice_registry_v3.jsonl")}
fast=json.load(open("/d/voices3/fastclip.json"))
V=["v3_ivr_hindi_Hindi_025100","v3_ivr_telugu_Telugu_025605","v3_ivr_assamese_Assamese_067763","v3_ivr_malayalam_Malayalam_025029","v3_ivr_bengali_Bengali_017193","v3_ivr_telugu_Telugu_025006","v3_ivr_urdu_Urdu_003393","v3_ivr_hindi_Hindi_021201","v3_ivr_assamese_Assamese_041898","v3_ivr_hindi_Hindi_012152","v3_ivr_maithili_Maithili_010632","v3_ivr_bengali_Bengali_037397"]
EN="Actually I was thinking we could leave a bit early tomorrow, because the traffic near the flyover gets really bad after nine."
HI="मैं सोच रहा था कि कल थोड़ा जल्दी निकलें, क्योंकि नौ बजे के बाद फ्लाईओवर के पास बहुत ट्रैफ़िक हो जाता है।"
DIR={"plain":"[lively, natural conversational ups and downs in pitch]","brisk":"[lively, brisk natural conversational pace, energetic and awake, natural ups and downs in pitch]"}
def say(ref,txt,d,t):
    b=json.dumps({"model":"fishaudio/drama-3","input":DIR[d]+" "+t,"voice":"default","ref_audio":"data:audio/wav;base64,"+base64.b64encode(open(ref,"rb").read()).decode(),"ref_text":txt,"response_format":"wav","max_new_tokens":800}).encode()
    w,sr=sf.read(io.BytesIO(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8023/v1/audio/speech",b,{"Content-Type":"application/json"}),timeout=300).read()))
    w=w.mean(1) if w.ndim>1 else w; n=int(.02*sr); e=np.sqrt((w[:len(w)//n*n].reshape(-1,n)**2).mean(1)); on=np.where(e>.05*e.max())[0]
    return (on[-1]-on[0]+1)*0.02
jobs=[]
for v in V:
    r=reg[v]; fc=fast.get(r["speaker_id"])
    for arm,(ref,txt) in {"old":(r["audio_path"],r["ref_text"]),"fast":(fc["path"],fc["text"])}.items():
        for d in DIR:
            for lang,t in (("en",EN),("hi",HI)): jobs.append((v,arm,d,lang,ref,txt,t))
def run(j):
    v,arm,d,lang,ref,txt,t=j; s=say(ref,txt,d,t); return (arm,d,lang,len(t.split())/s)
with cf.ThreadPoolExecutor(8) as ex: R=list(ex.map(run,jobs))
for arm in("old","fast"):
    for d in DIR:
        for lang in("en","hi"):
            x=[r[3] for r in R if r[:3]==(arm,d,lang)]; print(arm,d,lang,"words/s median %.2f"%S.median(x))
