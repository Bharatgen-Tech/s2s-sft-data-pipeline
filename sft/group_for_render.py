"""Stage 3a: group generated dialogues by (agent gender, customer gender) so each group is rendered with
gender-matched voice pools. Writes symlinks <run>/render_in/<AG><CG>/<id>.json (AG/CG = F or M).

  python3 -m sft.group_for_render --run /nvme/dhruv.patil_sft/runs/pilot
"""
import argparse, glob, json, os, collections


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    src, dst = f"{a.run}/text/dialogues", f"{a.run}/render_in"
    done = {os.path.basename(os.path.dirname(p)) for p in glob.glob(f"{a.run}/audio/*/dialogue.wav")}
    cnt = collections.Counter()
    for p in sorted(glob.glob(f"{src}/*.json")):
        i = os.path.splitext(os.path.basename(p))[0]
        if i in done:
            continue
        m = json.load(open(f"{a.run}/text/meta/{i}.json"))
        g = ("F" if m["seed"]["agent"]["gender"] == "female" else "M") + ("F" if m["seed"]["customer"]["gender"] == "female" else "M")
        os.makedirs(f"{dst}/{g}", exist_ok=True)
        link = f"{dst}/{g}/{i}.json"
        if not os.path.exists(link):
            os.symlink(os.path.abspath(p), link)
        cnt[g] += 1
    print(json.dumps(cnt))


if __name__ == "__main__":
    main()
