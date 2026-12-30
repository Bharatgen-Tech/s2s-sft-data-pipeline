"""Pick a few dialogues from the pool (one per situation, favouring cut-ins, backchannels and bargaining) and write render15 inputs:
scripts/<k>.json (speakers+voices, utterances with our own backchannels) and src/<k>.json (turn times from our timeline).
Usage: python to_render.py POOL_JSONL RENDER_DIR N"""
import json, sys, os, random, collections
sys.path.insert(0, "/nvme/dhruv.patil_text_data/render15/code")
pool, RD, N = sys.argv[1], sys.argv[2], int(sys.argv[3]); R = random.Random(3)
os.makedirs(f"{RD}/scripts", exist_ok=True); os.makedirs(f"{RD}/src", exist_ok=True)
p = open("/nvme/dhruv.patil_text_data/render15/code/bsd_pipeline.py").read(); random.seed(25)
PACE = json.load(open("/nvme/dhruv.patil_text_data/render15/code/pace_all.json"))
import re, threading
exec(p[p.index("REGION_ACC"):p.index("def make_script")])
D = [json.loads(l) for l in open(pool)]
REG = [json.loads(l) for l in open("/nvme/dhruv.patil_text_data/sft_qna_pipeline/render/voice_registry.jsonl")]
AUSED = collections.Counter()
def age_voice(g, age, avoid):   # 27 Dec: older people get a real older voice (user liked the 60+ reference, clip D)
    band = "60+" if age and age >= 58 else "45-60" if age and age >= 45 else None
    if not band: return None
    c = [v for v in REG if v["gender"] == g and v["age_group"] == band and v["voice_id"] != avoid] or [v for v in REG if v["gender"] == g and v["age_group"] in ("60+", "45-60") and v["voice_id"] != avoid]
    if not c: return None
    v = min(c, key=lambda v: (AUSED[v["voice_id"]], R.random())); AUSED[v["voice_id"]] += 1
    return dict(id=v["voice_id"], wps=2.3 if band == "60+" else 2.5, acc=v["accent"], old=band == "60+")
def interest(d):
    U = d["utterances"]; return (sum(u["interrupts"] for u in U) > 0) + (sum(len(u.get("backchannels", [])) for u in U) >= 2) + (d["card"]["interaction_type"] == "negotiation") + d["quality_score"] / 10 + (6 <= len(U) <= 14)
by = collections.defaultdict(list)
for d in D: by[d["card"]["situation"]].append(d)
pick = []
for s in sorted(by, key=lambda _: R.random()):
    c = sorted(by[s], key=lambda d: -interest(d) - R.random() * .5)[:1]; pick += c
pick = pick[:N]
for j, d in enumerate(pick):
    k = f"93{j:04d}{int(d['id'][-7:]):07d}"[:11]; c = d["card"]
    cn, an = c["caller"]["name"], c["agent"]["name"]; nm = {"S1": cn, "S2": an}
    v1 = age_voice(c["caller"]["gender"], c["caller"].get("age"), None) or pick_voice(c["caller"]["gender"], c["caller"].get("region", ""), None)
    if not c.get("peer_known") and not re.search(r"doctor|advocate|lawyer|officer|principal|counsellor|secretary|manager|expert", c["agent"].get("role", ""), re.I) and (c["agent"].get("age") or 0) > 45: c["agent"]["age"] = None   # 28 Dec: no old voice for call-centre staff
    v2 = age_voice(c["agent"]["gender"], c["agent"].get("age"), v1["id"]) or pick_voice(c["agent"]["gender"], R.choice(list(REGION_ACC)), v1["id"])
    OLD = {cn: v1.get("old"), an: v2.get("old")}
    spk = {cn: dict(was="seeker", gender=c["caller"]["gender"], voice=v1["id"], wps=v1["wps"], accent=v1["acc"]),
           an: dict(was="helper", gender=c["agent"]["gender"], voice=v2["id"], wps=v2["wps"], accent=v2["acc"])}
    HOT = {"angry", "frustrated", "impatient", "anxious", "worried", "relieved", "grateful", "sceptical", "confused", "surprised", "annoyed", "upset", "excited", "happy"}
    def lvl(u, e):   # caller carries the emotion (strong cards peak at high on angry/frustrated); agent stays low-medium
        if u["spk"] == "S2": return "medium" if e in ("warm", "reassuring", "apologetic", "empathetic", "happy") else "low"
        if e not in HOT: return "low" if c.get("intensity") == "mild" else "medium"
        return "high" if c.get("intensity") == "strong" and e in ("angry", "frustrated", "impatient") else "medium"
    U = []
    for u in d["utterances"]:
        w = u["text"].split()
        bc = [dict(text=b["text"], emo="neutral", after=" ".join(w[max(0, b["word_index"] - 4):b["word_index"]]).rstrip(",")) for b in u.get("backchannels", [])]
        U.append(dict(sp=nm[u["spk"]], emo=(f"{u.get('emotion') or 'neutral'}, slow and unhurried, an older person's voice|medium" if OLD.get(nm[u["spk"]]) else f"{u.get('emotion') or 'neutral'}|{lvl(u, u.get('emotion') or 'neutral')}"), interrupt=bool(u["interrupts"]), text=u["text"], bc=bc))
    T = [e for e in d["timeline"] if e["kind"] == "turn"]
    src = dict(narrative=d["plan"]["setting"], utterances=[dict(uttr_idx=i, speaker=nm[u["spk"]], tts_text=u["text"], start_time=t["start"], end_time=t["end"], backchannels=[])
                                                        for i, (u, t) in enumerate(zip(d["utterances"], T))])
    json.dump(src, open(f"{RD}/src/{k}.json", "w"), ensure_ascii=False)
    S = dict(source=f"/w/src/{k}.json", narrative=d["plan"]["setting"], code_switch=c["code_switch"], city=None, speakers=spk, utterances=U, relationship="professional", professional=an,
             pool_id=d["id"], situation=c["situation"], card={x: c.get(x) for x in ("domain", "interaction_type", "caller_behaviour", "outcome", "emotion_arc", "barge_in", "backchannel", "code_switch", "relationship", "medium")}, quality_score=d["quality_score"])
    json.dump(S, open(f"{RD}/scripts/{k}.json", "w"), indent=1, ensure_ascii=False); print(k, d["id"], c["situation"])
