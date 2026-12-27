"""gpt-oss QA analyst: reads failures + a few passing dialogues and returns a short list of root causes and fixes, so Claude doesn't read raw data.
Usage: python analyst.py DIR --url URL [--n_ok 6]"""
import json, glob, sys, re, random, argparse, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("--url", required=True); ap.add_argument("--n_ok", type=int, default=6); a = ap.parse_args()
D = [json.load(open(f)) for f in sorted(glob.glob(f"{a.dir}/*.json"))]; R = random.Random(0)
fails = [dict(id=d["id"], domain=d["card"]["domain"], problems=[f"t{r.get('turn')} {r.get('type')}: {r.get('issue')}" for r in d["review"]] + [p for u in d["utterances"] for p in u.get("problems", [])]) for d in D if d["status"] != "pass"]
fmt = lambda d: f"[{d['id']} {d['card']['domain']} | {d['card']['situation']} | behaviour {d['card']['caller_behaviour']} | outcome {d['card']['outcome']} | barge {d['card']['barge_in']}]\n" + "\n".join(
    f"{u['speaker']}{' (cuts in)' if u['interrupts'] else ''}: {u['text']}" for u in d["utterances"])
oks = R.sample([d for d in D if d["status"] == "pass"], min(a.n_ok, sum(d["status"] == "pass" for d in D)))
PROMPT = """You are the QA lead for a synthetic Indian-English phone-conversation dataset (written by an LLM: a director plans beats and private cards, then each turn
is written separately; cut-ins are made by code). Below are (1) the problems found in failed dialogues and (2) some dialogues that passed all checks.
Find ROOT CAUSES, not single cases. Also judge the passing dialogues as a strict listener would: unnatural phrasing, robotic agents, repeated patterns, unrealistic
callers, bad cut-ins, wrong honorifics, things real Indian callers or agents would never say.
Return at most 12 short lines: each "CAUSE: ... | FIX: <a concrete change to the prompt, rules or sampling>", most important first. Then one line "PASSING QUALITY: x/10" with a 10-word reason."""
body = json.dumps(dict(model="openai/gpt-oss-120b", messages=[{"role": "system", "content": PROMPT}, {"role": "user", "content": "FAILED:\n" + json.dumps(fails, ensure_ascii=False) + "\n\nPASSED:\n" + "\n\n".join(map(fmt, oks))}],
                       reasoning_effort="high", max_tokens=12000, temperature=0.3)).encode()
print(json.load(urllib.request.urlopen(urllib.request.Request(a.url, body, {"Content-Type": "application/json"}), timeout=900))["choices"][0]["message"]["content"])
