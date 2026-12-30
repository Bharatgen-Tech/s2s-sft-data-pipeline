import base64,json,io,re,urllib.request,numpy as np,soundfile as sf
V={json.loads(l)["voice_id"]:json.loads(l) for l in open("/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/voice_registry.jsonl")}
L={2:("Energetic, medium pace, loud volume, enthusiastic tone",4,"हाँ ना! स्कीइंग करो, स्नोबॉल फाइट करो, वो एडवेंचर ही अलग है।"),
   6:("Storytelling, medium pace, warm tone, soft volume, nostalgic feel",2,"सुनो तो सही, पिछली बार मनाली में, जो हमने स्नो में, वो रात बिताई थी ना, जब जनरेटर बंद हो गया था, और हम सबने मिलकर, वो पुरानी कहानियाँ सुनी थीं, वो फीलिंग किसी बारिश में, कहाँ से आएगी भला?")}
EN={1:"very quiet and low",2:"soft, low energy",3:"normal energy",4:"high energy, animated, big rises and falls in pitch",5:"very high energy, loud, excited"}
ACC="natural everyday spoken Hindi, North Indian accent, clear full voice, spontaneous and lively"
def tts(voice,t):
    v=V[voice]; b=json.dumps({"model":"fishaudio/drama-3","input":t,"voice":"default","ref_audio":"data:audio/wav;base64,"+base64.b64encode(open(v["audio_path"],"rb").read()).decode(),"ref_text":v["ref_text"],"response_format":"wav","max_new_tokens":1000}).encode()
    w,sr=sf.read(io.BytesIO(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8023/v1/audio/speech",b,{"Content-Type":"application/json"}),timeout=600).read())); return (w.mean(1) if w.ndim>1 else w),sr
def stat(w,sr):
    n=int(.01*sr); m=len(w)//n; e=np.sqrt((w[:m*n].reshape(m,n)**2).mean(1))+1e-9; q=e<.08*e.max(); runs=[];c=0
    for x in q[5:-5]:
        if x: c+=1
        else:
            if c: runs.append(c)
            c=0
    db=20*np.log10(e[~q]); return dict(secs=round(len(w)/sr,1),pauses_250ms=sum(r>=25 for r in runs),longest_pause_s=round(max(runs or [0])/100,2),loud_spread_db=round(float(np.percentile(db,95)-np.percentile(db,5)),1))
def soft(x): return re.sub(r"\s*,\s*"," ",x) if len(x.split())<14 else re.sub(r"(?<=\S)\s*,\s*(?=(?:\S+\s+){0,3}\S+\s*,)"," ",x)
for i,(d,en,x) in L.items():
    var={"A_now":("sies_M360",f"[{d}, {ACC}] {x}"),
         "B_energy":("sies_M360",f"[{d}, {EN[en]}, natural everyday spoken Hindi, North Indian accent] {x}"),
         "C_energy_fewer_commas":("sies_M360",f"[{d}, {EN[en]}, natural everyday spoken Hindi, North Indian accent, one flowing breath across commas] {soft(x)}"),
         "D_C_spont_voice":("spont_066",f"[{d}, {EN[en]}, natural everyday spoken Hindi, North Indian accent, one flowing breath across commas] {soft(x)}")}
    for k,(v,t) in var.items():
        w,sr=tts(v,t); sf.write(f"/d/abtest/l{i}_{k}.mp3",w,sr,format="MP3"); print(i,k,stat(w,sr),"|",t[-90:],flush=True)
