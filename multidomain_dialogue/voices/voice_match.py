# 31 Dec: pick a voice for a persona from registry v3 by gender, age group, home state (-> language/accent), rural/urban; never reuse within a talk; least-used first
import json,re,random,collections
REG=__import__("os").environ.get("VREG","/fsx/speech_data/team_folders/dhruv.patil/sft-data/voices_v2/voice_registry_v3.jsonl")
STATE_LANG={"uttar pradesh":["hindi","urdu"],"bihar":["maithili","hindi"],"jharkhand":["hindi","maithili"],"madhya pradesh":["hindi"],"rajasthan":["hindi"],"delhi":["hindi","punjabi","urdu"],"haryana":["hindi","punjabi"],"uttarakhand":["hindi"],"chhattisgarh":["hindi"],"himachal pradesh":["hindi","dogri"],
 "punjab":["punjabi"],"jammu":["dogri"],"kashmir":["dogri","urdu"],"maharashtra":["marathi"],"goa":["konkani","marathi"],"gujarat":["gujarati"],"west bengal":["bengali"],"odisha":["odia"],"assam":["assamese"],"sikkim":["nepali"],
 "tamil nadu":["tamil"],"kerala":["malayalam"],"karnataka":["kannada"],"andhra pradesh":["telugu"],"telangana":["telugu","urdu"]}
CITY_STATE={"lucknow":"uttar pradesh","kanpur":"uttar pradesh","varanasi":"uttar pradesh","agra":"uttar pradesh","prayagraj":"uttar pradesh","noida":"uttar pradesh","meerut":"uttar pradesh","patna":"bihar","gaya":"bihar","ranchi":"jharkhand","bhopal":"madhya pradesh","indore":"madhya pradesh","jaipur":"rajasthan","jodhpur":"rajasthan","udaipur":"rajasthan","delhi":"delhi","new delhi":"delhi","gurgaon":"haryana","gurugram":"haryana","faridabad":"haryana","dehradun":"uttarakhand","raipur":"chhattisgarh","shimla":"himachal pradesh",
 "chandigarh":"punjab","ludhiana":"punjab","amritsar":"punjab","jalandhar":"punjab","jammu":"jammu","srinagar":"kashmir","mumbai":"maharashtra","pune":"maharashtra","nagpur":"maharashtra","nashik":"maharashtra","panaji":"goa","ahmedabad":"gujarat","surat":"gujarat","vadodara":"gujarat","rajkot":"gujarat","kolkata":"west bengal","siliguri":"west bengal","bhubaneswar":"odisha","cuttack":"odisha","guwahati":"assam","gangtok":"sikkim",
 "chennai":"tamil nadu","coimbatore":"tamil nadu","madurai":"tamil nadu","kochi":"kerala","thiruvananthapuram":"kerala","kozhikode":"kerala","bengaluru":"karnataka","bangalore":"karnataka","mysuru":"karnataka","mysore":"karnataka","hyderabad":"telangana","warangal":"telangana","visakhapatnam":"andhra pradesh","vijayawada":"andhra pradesh"}
REGION_LANG={"north":["hindi","punjabi","urdu","dogri"],"south":["tamil","telugu","kannada","malayalam"],"east":["bengali","odia","maithili","assamese"],"west":["marathi","gujarati","konkani"],"central":["hindi"],"northeast":["assamese","nepali"]}
def age_group(a):
    try: a=int(a)
    except: return None
    return "18-30" if a<30 else "30-45" if a<45 else "45-60" if a<60 else "60+"
AG=["18-30","30-45","45-60","60+"]
class Matcher:
    def __init__(s,seed=0,hindi_talk=False):
        s.V=[json.loads(l) for l in open(REG)]; s.use=collections.Counter(); s.R=random.Random(seed); s.hindi=hindi_talk
    def langs(s,text,region=None):
        t=(text or "").lower()
        for st,l in STATE_LANG.items():
            if st in t: return l,st
        for c,st in CITY_STATE.items():
            if re.search(r"\b"+c+r"\b",t): return STATE_LANG[st],st
        return REGION_LANG.get((region or "").lower(),[]),None
    def pick(s,gender,age=None,place="",region=None,rural=None,exclude=(),like=None):
        L,st=s.langs(place,region); ag=age_group(age)
        if not L and like: L=[like]   # no place known: same language as the other speaker (family, friends, local agent)
        if s.hindi: L=[x for x in L if x in("hindi","urdu","maithili","dogri","punjabi")] or ["hindi","urdu","maithili"]
        def score(v):
            sc=0
            if v.get("accent") in L: sc+=4-L.index(v["accent"])*0.5
            if st and v.get("state","").lower()==st: sc+=1.5
            if ag and v.get("age_group") in AG:
                d=abs(AG.index(v["age_group"])-AG.index(ag)); sc+=[3,1,-1,-3][d]
            if rural is not None and v.get("area"): sc+=1 if (v["area"]=="rural")==rural else 0
            return sc+min(v.get("react",5),12)/12-s.use[v["voice_id"]]*2+s.R.random()*0.3
        C=[v for v in s.V if v["gender"]==gender and v["voice_id"] not in exclude]
        v=max(C,key=score); s.use[v["voice_id"]]+=1
        return v,dict(want_age=ag,want_langs=L,state=st,rural=rural)
