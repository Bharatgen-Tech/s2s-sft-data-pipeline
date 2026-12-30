import json,sys
exec(open("/d/voicecheck/react.py").read().split("V=[json.loads")[0])
exec("def tts(v,d):\n    b=json.dumps({'model':'fishaudio/drama-3','input':d+' '+TXT,'voice':'default','ref_audio':'data:audio/wav;base64,'+base64.b64encode(open(v['ref'],'rb').read()).decode(),'ref_text':v['ref_text'],'response_format':'wav','max_new_tokens':600}).encode()\n    w,sr=sf.read(io.BytesIO(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8023/v1/audio/speech',b,{'Content-Type':'application/json'}),timeout=300).read())); return (w.mean(1) if w.ndim>1 else w),sr")
exec(open("/d/voicecheck/react.py").read().split("def feat")[1].split("with cf.")[0].join(["def feat",""]) if False else "")
src=open("/d/voicecheck/react.py").read(); exec("def feat"+src.split("def feat")[1].split("def one")[0])
L=[dict(x,ref=x["ref"].replace("/tmp/claude-2015/s/055105423159/scratchpad/","/d/")) for x in json.load(open("/d/voices2/cand.json"))]
def one(v):
    try:
        a=feat(*tts(v,D["calm"])); b=feat(*tts(v,D["hot"]))
        v.update(calm=a,hot=b,pitch_up_st=round(12*np.log2(b["f0"]/a["f0"]),2) if a["f0"] and b["f0"] else None,louder_db=round(b["db"]-a["db"],2)); return v
    except Exception as e: v["err"]=str(e)[:80]; return v
with cf.ThreadPoolExecutor(4) as ex: R=list(ex.map(one,L))
json.dump(R,open("/d/voices2/react2.json","w"),ensure_ascii=False); print("done",len(R))
