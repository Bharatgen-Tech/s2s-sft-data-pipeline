exec(open("/d/abtest/ab.py").read().split("for i,(d,en,x)")[0])
d,en=L[6][0],L[6][1]; H="natural everyday spoken Hindi, North Indian accent"
X={"E_no_commas":re.sub(r"\s*,\s*"," ",L[6][2]),
   "F_natural_phrases":"सुनो तो सही, पिछली बार मनाली में जो हमने स्नो में रात बिताई थी ना, जब जनरेटर बंद हो गया था और हम सबने मिलकर पुरानी कहानियाँ सुनी थीं, वो फीलिंग किसी बारिश में कहाँ से आएगी भला?"}
for k,x in X.items():
    for v in ("sies_M360","spont_066"):
        w,sr=tts(v,f"[{d}, {EN[en]}, {H}] {x}"); sf.write(f"/d/abtest/l6_{k}_{v}.mp3",w,sr,format="MP3"); print(k,v,stat(w,sr),flush=True)
x="हाँ ना! स्कीइंग करो, स्नोबॉल फाइट करो, वो एडवेंचर ही अलग है।"
for v in ("sies_M360","spont_066"):
    w,sr=tts(v,f"[Energetic, excited, loud, big smile in the voice, {EN[4]}, {H}] {re.sub(r'\s*,\s*',' ',x)}"); sf.write(f"/d/abtest/l2_G_{v}.mp3",w,sr,format="MP3"); print("l2 G",v,stat(w,sr),flush=True)
