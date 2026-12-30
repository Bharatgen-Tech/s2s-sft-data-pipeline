"""Expressivity of the TEXT (30 Dec, user: 'almost all conv look very monotonous and no expressivity'). Usage: express_check.py [glob] ; default: newest 6000 passes"""
import json,glob,re,os,sys,collections,random
from multiprocessing import Pool
RX={"exclamation mark":r"!","interjection (oh no, wow, arre, uff, god)":r"\b(oh no|oh god|my god|oh wow|wow|arre|arey|uff|oho|haye|ugh|hey|yay|seriously|no way|what the|damn|omg|hai ram|baap re|kya baat)\b","laugh":r"\[laughs?\]|\bha ?ha","sigh/gasp":r"\[(sighs?|gasps?)\]","word repeated for force (no no, very very)":r"\b(\w+)[, ]+\1\b","strong word (terrible, love, hate, fed up, best)":r"\b(terrible|horrible|awful|disgust\w*|hate|love|amazing|awesome|fantastic|fed up|sick of|ridiculous|nonsense|useless|shameless|pathetic|best|worst|crazy|mad|unbelievable|shocked|scared to death)\b","exaggeration or comparison":r"\b(like a \w+|as if|thousand times|hundred times|whole (?:life|world|day|night)|forever|never ever|every single|half dead)\b","teasing/joking":r"\b(joking|kidding|drama queen|joke|funny|laugh\w*|tease|silly|idiot|stupid|genius|hero)\b","rhetorical/outburst question":r"\b(are you (?:serious|mad|kidding|joking)|how can (?:you|they|it)|what is this|who does that|why (?:always|every time) me)\b"}
RX={k:re.compile(v,re.I) for k,v in RX.items()}
def rd(f):
    try: d=json.load(open(f))
    except Exception: return None
    if d.get("status")!="pass": return None
    U=d["utterances"]; T=" \n ".join(u["text"] for u in U); return bool(d["card"].get("peer_known")),{k:len(r.findall(T)) for k,r in RX.items()},len(U),sum(u["emotion"] in("neutral","calm","reassuring","curious","informative","helpful","professional") for u in U)
if __name__=="__main__":
    F=glob.glob(sys.argv[1]) if len(sys.argv)>1 else []
    if not F:
        for dm in os.scandir("/nvme/dhruv.patil_text_data/multidomain_night/out_judged"):
            F+=[e.path for e in os.scandir(dm.path) if e.name.endswith(".json")] if dm.is_dir() else []
        random.seed(1); F=random.sample(F,24000)
    with Pool(24) as p: R=[x for x in p.imap_unordered(rd,F,100) if x]
    for peer in (True,False):
        X=[r for r in R if r[0]==peer]; n=max(1,len(X)); print(("CHATS" if peer else "SERVICE CALLS"),len(X),"| turns tagged neutral/calm/helpful:",f"{100*sum(x[3] for x in X)//max(1,sum(x[2] for x in X))}%")
        for k in RX: print(f"   {k:50s} in {100*sum(x[1][k]>0 for x in X)/n:5.1f}% of talks, {sum(x[1][k] for x in X)/n:.2f} per talk")
