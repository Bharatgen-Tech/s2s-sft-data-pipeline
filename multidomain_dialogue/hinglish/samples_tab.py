import json,soundfile as sf
M=json.load(open("hiaudio2/meta.json")); S=json.load(open("rubtab/demo/new_samples.json")); S=[x for x in S if x["g"]!="hing"]
for i,m in enumerate(M):
    x,sr=sf.read("hiaudio2/audio/%s/dialogue_stereo.wav"%m["k"]); a="demo/new_hing_%02d.mp3"%i; sf.write("rubtab/"+a,x,sr,format="MP3")
    S.append(dict(g="hing",title=m["domain"]+" · "+m["lang"],sub=m["situation"]+" — seed: "+m["source"],secs=round(len(x)/sr),cuts=sum(u["interrupts"] for u in m["utt"]),audio=a,
      lines=[dict(s=u["speaker"],v=u["voice"],e=u.get("energy",3),t=u["text_tagged"],c=bool(u["interrupts"]),b=[]) for u in m["utt"]]))
json.dump(S,open("rubtab/demo/new_samples.json","w"),ensure_ascii=False); print("hing",[x["secs"] for x in S if x["g"]=="hing"])
