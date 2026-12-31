import json,base64,urllib.request,subprocess,concurrent.futures as cf
L=json.load(open("/d/voices3/sample_pick.json"))
T={"hing":"[Warm, lively, natural Hinglish] यार, ऑफिस की मीटिंग फिर से पोस्टपोन हो गई, अब वीकेंड पे भी कॉल आएगा क्या?"}
T0={"en":"[Warm, lively, natural Indian English accent] Honestly, I didn't expect the train to be this late. Shall we just grab some chai at the station and wait?",
   "hi":"[Warm, lively, natural conversational Hindi] अरे सुनो, कल शाम को मम्मी के घर चलें? बहुत दिन हो गए, वो भी याद कर रही थीं।"}
def one(v):
    for k,t in T.items():
        b=json.dumps({"model":"fishaudio/drama-3","input":t,"voice":"default","ref_audio":"data:audio/wav;base64,"+base64.b64encode(open(v["audio_path"],"rb").read()).decode(),"ref_text":v["ref_text"],"response_format":"wav","max_new_tokens":900}).encode()
        w=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8023/v1/audio/speech",b,{"Content-Type":"application/json"}),timeout=300).read()
        n=v["voice_id"]; open(f"/d/voices3/s/{n}_{k}.wav","wb").write(w)
        pass  # (["ffmpeg","-loglevel","error","-y","-i",f"/d/voices3/s/{n}_{k}.wav","-b:a","64k",f"/d/voices3/s/{n}_{k}.mp3"])
    pass
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one,L))
print("ok")
