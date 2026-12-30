import json,base64,io,urllib.request,numpy as np,soundfile as sf,concurrent.futures as cf
from scipy.signal import resample_poly
V="/d/voices2/"; O="/d/rubtab/demo/voices/"; import os,sys
L=json.load(open(V+"voices.json")); L=[x for x in L if x["ref"].startswith("/d/")] if "--online" in sys.argv else L
LINES={"en":"Arre, wait, are you serious? They gave us the whole day off tomorrow? Then let's go to Lonavala na, before it gets crowded!",
       "hi":"अरे सुनो ना! कल पूरे दिन की छुट्टी मिल गई है; चलो लोनावला चलते हैं, भीड़ होने से पहले!",
       "hing":"यार, सच बोलूँ तो मुझे लगा था मीटिंग कैंसल हो जाएगी; पर बॉस ने फिर से कॉल कर दिया!"}
DIR={"en":"[Excited, warm, lively, high energy, natural Indian English accent, spontaneous]","hi":"[Excited, warm, lively, high energy, natural everyday spoken Hindi, spontaneous]","hing":"[Annoyed but laughing, lively, natural everyday spoken Hinglish, spontaneous]"}
def ref(v):
    w,sr=sf.read(v["ref"]); w=w.mean(1) if w.ndim>1 else w
    b=io.BytesIO(); sf.write(b,w,sr,format="WAV"); sf.write(O+f"{v['id']}_ref.mp3",w,sr,format="MP3"); return "data:audio/wav;base64,"+base64.b64encode(b.getvalue()).decode(),len(w)/sr
def one(v):
    try:
        r,d=ref(v); v["ref_secs"]=round(d,1)
        for k,t in LINES.items():
            b=json.dumps({"model":"fishaudio/drama-3","input":DIR[k]+" "+t,"voice":"default","ref_audio":r,"ref_text":v["ref_text"],"response_format":"wav","max_new_tokens":900}).encode()
            w,sr=sf.read(io.BytesIO(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8023/v1/audio/speech",b,{"Content-Type":"application/json"}),timeout=300).read()))
            sf.write(O+f"{v['id']}_{k}.mp3",w.mean(1) if w.ndim>1 else w,sr,format="MP3")
        v["ok"]=True
    except Exception as e: v["err"]=str(e)[:100]
    return v
with cf.ThreadPoolExecutor(3) as ex: L=list(ex.map(one,L))
json.dump([{k:x[k] for k in x if k!="ref"} for x in L],open(O+("voices_online.json" if "--online" in sys.argv else "voices.json"),"w"),ensure_ascii=False); print("done",sum("ok" in x for x in L),[x["id"]+":"+x["err"] for x in L if "err" in x])
