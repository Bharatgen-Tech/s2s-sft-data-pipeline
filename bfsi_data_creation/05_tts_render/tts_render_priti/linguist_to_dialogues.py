#!/usr/bin/env python3
"""Linguist-team dialogue files -> renderer input (s*.json).
Input : a folder with S0x/*.json (skips _failed/), each {"utterances":[{speaker,text,kind,emotion,speech_rate,pause_ms}]}.  S2 = agent (speaks first), S1 = customer.
Output: <out>/sNNN.json (+ source_map.json). The renderer reads the S1 voice from "advisor" and the S2 voice from "customer" (naming is historical): here advisor := S1 (customer), customer := S2 (agent).
Speaker gender/age are not in the files. Guess: agent name from 'this is NAME from', gender from a first-name list; customer gender from 'sir'/'madam' in the agent's lines or a self-introduced name; otherwise a hash.
Override with --personas file.json: {"S02/BFSI-xxxx": {"S1": {"name":..,"gender":"male","age":45}, "S2": {...}}}.
Usage: python linguist_to_dialogues.py <in_dir> <out_dir> [--personas p.json] [--start-id 1]"""
import sys, re, json, glob, os, hashlib, argparse
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--personas"); ap.add_argument("--start-id", type=int, default=1); a = ap.parse_args()
FEM = set("ananya meera kavya nisha ritu asha shobha priya pooja neha sneha divya anjali sunita rekha lakshmi sita radha geeta anita deepa swati nandini aarti shweta kiran ishita tanvi sakshi simran".split())
MAL = set("rahul amit raj vijay suresh ramesh arun rohit sanjay manoj anil vikram deepak ravi kiran arjun karthik prakash mohan ajay sunil naveen harish vinod".split())
def h(k): return int(hashlib.md5(k.encode()).hexdigest(), 16)
P = json.load(open(a.personas)) if a.personas else {}
files = sorted(glob.glob(f"{a.src}/S*/*.json")); os.makedirs(a.out, exist_ok=True); smap = {}; bad = []
for n, f in enumerate(files):
  try:
      key = "/".join(f.split("/")[-2:])[:-5]; u = json.load(open(f))["utterances"]; ov = P.get(key, {})
      agent_lines = " ".join(x["text"] for x in u if x["speaker"] == "S2").lower(); cust_lines = " ".join(x["text"] for x in u if x["speaker"] == "S1")
      m = re.search(r"this is (\w+) from", u[0]["text"]); an = m.group(1) if m else "Agent"
      ag = "female" if an.lower() in FEM else "male" if an.lower() in MAL else ("female", "male")[h(key + "a") % 2]
      ci = re.search(r"(?:my name is|this is|I am|I'm) ([A-Z]\w+)", cust_lines); cn = ci.group(1) if ci else "Customer"
      cg = "male" if re.search(r"\bsir\b", agent_lines) else "female" if re.search(r"\b(madam|ma'am)\b", agent_lines) else "female" if cn.lower() in FEM else "male" if cn.lower() in MAL else ("male", "female")[h(key + "c") % 2]
      s2 = ov.get("S2") or dict(name=an, gender=ag, age=28 + h(key + "A") % 22); s1 = ov.get("S1") or dict(name=cn, gender=cg, age=30 + h(key + "C") % 31)
      sid = a.start_id + n
      json.dump(dict(ok=True, id=sid, policy_id=key, intent=key.split("/")[0], arc="linguist", advisor=s1, customer=s2,
                     roles={"S1": "customer", "S2": "agent"}, source_file=f, utterances=[dict(speaker=x["speaker"], text=x["text"], emotion=x.get("emotion", "neutral"), kind=x.get("kind", "turn"), pause_ms=x.get("pause_ms", 300), speech_rate=x.get("speech_rate"), duration_scale=x.get("duration_scale"), gain_db=x.get("gain_db"), turn=x.get("turn")) for x in u]),
                open(f"{a.out}/s{sid:03d}.json", "w"), ensure_ascii=False, indent=1)
      smap[f"s{sid:03d}"] = dict(source=key, S1=s1, S2=s2)
  except Exception as e:
    bad.append(key if "key" in dir() else f); print("SKIPPED", f, repr(e), file=sys.stderr, flush=True); (os.remove(f"{a.out}/s{a.start_id + n:03d}.json") if os.path.exists(f"{a.out}/s{a.start_id + n:03d}.json") else None)
json.dump(smap, open(f"{a.out}/source_map.json", "w"), indent=1); print(len(smap), "dialogues ->", a.out, f"({len(bad)} unreadable files skipped)" if bad else "")
for k, v in smap.items(): print(k, v["source"], "| S1 customer:", v["S1"]["name"], v["S1"]["gender"], v["S1"]["age"], "| S2 agent:", v["S2"]["name"], v["S2"]["gender"], v["S2"]["age"])
