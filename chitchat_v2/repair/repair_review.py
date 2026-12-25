"""Repair pass for chit-chat dialogues the writer left as "review" (24 Dec 2026, user: "can we correct the wordings etc.", "ok").
Reuses gen_chat2.py's own code unchanged: its helpers, write_turn (one turn rewritten with the editor's notes, turn checks, up to 4 tries)
and its judge loop. First the turns named by the writer's LAST judge (in <id>.log) are always rewritten with those notes (a
re-judge alone sometimes passes the same text: 167 of the first run "passed" with no change), then the judge loop runs
(judge -> rewrite only the turns it names -> judge, 3 judge calls at most). Structure (cut-offs, laughs, backchannel
plan) stays as the plan made it.
Keeps the old dialogue as <id>.review1.json; rewrites <id>.json and src/<id>.json; log in <id>.repair.log.
Usage: python repair_review.py <dialogue.json> <in.json> <bsd_source.json> --url URL[,URL] --src SRCDIR [--gen gen_chat2.py]"""
import sys, os, json
dlg, inp, srcf = sys.argv[1:4]; out = os.path.dirname(dlg); k = os.path.basename(dlg)[:-5]
if os.path.exists(f"{out}/{k}.review1.json"): print(k, "skip"); sys.exit(0)
gen = sys.argv[sys.argv.index("--gen") + 1] if "--gen" in sys.argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_chat2.py")
code = open(gen).read()
def cut(a, b): i = code.index(a); return code[i:code.index(b, i)]
head = code[:code.index("# ---- plan")]
wt = cut("def write_turn(", "\nfor i in range(len(T)): write_turn(i)")
judge = cut('JUDGE = """', "\nU = []")
sys.argv = [sys.argv[0], inp, srcf, "/tmp"] + sys.argv[4:]    # the writer header opens <out>/<id>.log: point it away from the real log
g = {"__name__": "repair", "__file__": gen}; exec(head, g)
g["LOG"] = open(f"{out}/{k}.repair.log", "w")
D = json.load(open(dlg))
if D.get("writer_status") != "review": print(k, "not-review"); sys.exit(0)
P = json.load(open(f"{out}/{k}.plan.json")); T = P["turns"]
if len(T) != len(D["utterances"]): print(k, "mismatch"); sys.exit(0)
texts = [u["text"][len("[laughs] "):] if u["text"].startswith("[laughs] ") else u["text"] for u in D["utterances"]]
g.update(P=P, T=T, texts=texts, raw=[None] * len(T))
exec(wt, g)
# 1. rewrite the turns the writer's LAST judge named (from <id>.log), exactly as gen_chat2's judge loop does
import ast
last = None
for line in open(f"{out}/{k}.log", encoding="utf-8", errors="replace"):
    if line.startswith("judge "):
        try: last = ast.literal_eval(line.split(" ", 2)[2].strip())
        except Exception: pass
bad = {}
for p in (last or {}).get("problems") or []:
    try: n = int(p.get("turn")) - 1
    except Exception: continue
    if 0 <= n < len(T): bad.setdefault(n, []).append(p.get("problem", ""))
if not bad: print(k, "no-notes"); sys.exit(0)
g["LOG"].write(f"repair: rewriting turns {[n + 1 for n in sorted(bad)]} from the writer's last judge\n"); g["LOG"].flush()
for n in sorted(bad):
    later = texts[n + 1:]
    g["write_turn"](n, "AN EDITOR FOUND THESE PROBLEMS in your earlier version of this turn, fix them: " + "; ".join(bad[n]) +
                    (f"\nThe conversation continues after your turn with: {T[n+1]['speaker']}: {later[0]}" if later else ""))
# 2. then gen_chat2's own judge loop: judge -> fix the turns it names -> judge (3 judge calls at most)
exec(judge, g)
texts, status, place_bc = g["texts"], g["status"], g["place_bc"]
U = []
for i, t in enumerate(T):
    U.append(dict(sp=t["speaker"], emo=f"{t['emotion']}|{t['level']}", interrupt=bool(i and T[i - 1].get("cut")),
                  text=("[laughs] " if t.get("laugh") else "") + texts[i], bc=place_bc(texts[i], t)))
os.replace(dlg, f"{out}/{k}.review1.json")
D["utterances"] = U; D["writer"] = D.get("writer", "gen_chat2") + " + repair pass"; D["writer_status"] = status
json.dump(D, open(dlg, "w"), ensure_ascii=False, indent=1)
SRCDIR = g["SRCDIR"]
json.dump(dict(narrative=P.get("situation"), utterances=[dict(uttr_idx=i, speaker=u["sp"], tts_text=u["text"], backchannels=[],
          start_time=sum(len(x["text"].split()) / 2.6 + 0.4 for x in U[:i]), end_time=sum(len(x["text"].split()) / 2.6 + 0.4 for x in U[:i]) + len(u["text"].split()) / 2.6)
          for i, u in enumerate(U)]), open(f"{SRCDIR}/{k}.json", "w"), ensure_ascii=False, indent=1)
print(k, status, len(U))
