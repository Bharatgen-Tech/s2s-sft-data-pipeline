import sys, json, glob, os
sys.path.insert(0, "/fsx/speech_data/team_folders/vansh.pundir/e2e/duplex-investigate")
from duplex_metrics import conv_metrics
import re
rows = []
for tl in sorted(glob.glob("/nvme/dhruv.patil_text_data/samples_for_team/fill9/*/*/*/timeline.json") + glob.glob("/nvme/dhruv.patil_text_data/samples_for_team/mcq5/*/*/*/timeline.json")):
    j = json.load(open(tl)); U = [dict(spk=u["speaker"], s=u["start"], e=u["end"], text=re.sub(r"\[[^\]]*\]", "", u["text"]).strip(), label=None) for u in j["timeline"]]
    m, ftos, pauses, _ = conv_metrics(U, j["duration_s"]); m["ftos"] = ftos; m["id"] = tl.split("/")[-2]; m["set"] = tl.split("/")[-5]; rows.append(m)
json.dump(rows, open("dm_15.json", "w"), indent=1, default=float)
print(len(rows)); print(sorted(rows[0].keys()))
