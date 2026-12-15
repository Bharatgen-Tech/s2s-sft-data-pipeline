"""Stage 1: sample seeds (no LLM). One seed = everything random about one sample.

  python3 -m sft.seed --track T1_service --domains telecom,banking --n 200 \
      --personas personas/pool_en_IN.jsonl --out runs/pilot/seeds/T1_service.jsonl
"""
import argparse, hashlib, json, random, re
from . import common


def fill_slot(spec, rng):
    kind, _, arg = spec.partition(":")
    if kind == "digits":
        return "".join(str(rng.randint(0, 9)) for _ in range(int(arg)))
    if kind in ("amount", "int"):
        lo, hi = (int(x) for x in arg.split("-"))
        v = rng.randint(lo, hi)
        return (v // 10 * 10 - 1 if v > 100 and rng.random() < 0.5 else v) if kind == "amount" else v
    if kind == "choice":
        opts = [x.strip() for x in arg.strip("[]").split(",")]
        v = rng.choice(opts)
        return int(v) if v.isdigit() else v
    raise ValueError(f"unknown slot spec {spec}")


class PersonaPool:
    def __init__(self, path):
        with open(path) as f:
            self.lines = f.readlines()

    def pick(self, rng, flt=None, tries=200):
        flt = flt or {}
        for _ in range(tries):
            p = json.loads(rng.choice(self.lines))
            if not (flt.get("min_age", 0) <= p["age"] <= flt.get("max_age", 200)):
                continue
            if p["education_level"] in flt.get("exclude_education", []):
                continue
            uw = flt.get("urban_weight")
            if uw is not None:   # accept/reject to move the rural/urban mix towards uw (pool is ~32% urban)
                want_urban = rng.random() < uw
                if (p["zone"] == "Urban") != want_urban and rng.random() < 0.8:
                    continue
            return p
        return p


def customer_from(p, rng, temperaments):
    return {"name": p["name"], "gender": "female" if p["sex"].lower().startswith("f") else "male", "age": p["age"],
            "persona": p["persona"], "occupation": p["occupation"], "education": p["education_level"],
            "first_language": p["first_language"], "zone": p["zone"], "state": p["state"], "district": p["district"],
            "temperament": rng.choice(temperaments), "persona_uuid": p["uuid"]}


def make_seed(track, i, rng, T, D, A, N, pool):
    tcfg = T["tracks"][track]
    s = {"track": track, "turns": rng.randint(*tcfg["turns"])}
    g = rng.choice(["female", "male"])
    s["agent"] = {"gender": g, "name": rng.choice(N[g])}
    rob = None
    if track == "T5_robust":
        rob = rng.choice(list(T["robustness"]))
    if tcfg.get("needs_domain") and rob not in ("misheard", "false_premise"):
        dname = rng.choice(list(D))
        d = D[dname]
        sc = rng.choice(d["scenarios"])
        s["domain"] = {"name": dname, "label": d["label"], "company": rng.choice(d["companies"]),
                       "scenario": sc["id"], "scenario_desc": sc["desc"], "products": d["products"],
                       "facts": {k: fill_slot(v, rng) for k, v in d.get("slots", {}).items()}}
        flt = d.get("persona_filter")
    else:
        flt = {"min_age": 16, "max_age": 80}
        s["agent"]["name"] = A["name"]
    s["customer"] = customer_from(pool.pick(rng, flt), rng, T["temperaments"])
    if track == "T1_service":
        s["arc"] = rng.choice(list(T["arcs"]))
        s["arc_desc"] = T["arcs"][s["arc"]]
        if rng.random() < tcfg.get("robustness_rate", 0):
            k = rng.choice(["unfulfillable", "rude", "out_of_scope", "unknown", "misheard"])
            s["robustness"] = {"type": k, "desc": T["robustness"][k]}
    elif track == "T2_knowledge":
        s["topic"] = rng.choice(T["qa"]["topics"])
    elif track == "T3_qa":
        s["topic"] = rng.choice(T["qa"]["topics"])
        s["second_question"] = rng.choice(T["qa"]["second_question"])
    elif track == "T4_style":
        st = T["styles"]
        s["mode"] = rng.choice(["single", "roleplay"])
        s["voice"] = rng.choice(st["voices"])
        if s["mode"] == "single":
            s["entity_category"], s["form"] = rng.choice(st["categories"]), rng.choice(st["forms"])
            s["turns"] = 2
        else:
            s["character"] = rng.choice(st["characters"])
    elif track == "T5_robust":
        s["robustness"] = {"type": rob, "desc": T["robustness"][rob]}
    elif track == "T6_math":
        s["kind"] = rng.choice(T["math"]["kinds"])
    elif track == "T7_safety":
        s["category"] = rng.choice(T["safety"]["categories"])
    elif track == "T8_identity":
        s["facts"] = A["identity_facts"]
    s["id"] = f"{track.split('_')[0]}-" + hashlib.md5(json.dumps(s, sort_keys=True).encode() + str(i).encode()).hexdigest()[:12]
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--track", required=True)
    ap.add_argument("--domains", default="all", help="comma list of configs/domains/*.yaml names, or all")
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--personas", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    T, A, N, D = common.tracks(), common.assistant(), common.names(), common.domains()
    if a.track not in T["tracks"]:
        raise SystemExit(f"unknown track {a.track}; known: {list(T['tracks'])}")
    if a.domains != "all":
        D = {k: v for k, v in D.items() if k in a.domains.split(",")}
    rng = random.Random(f"{a.track}-{a.seed}")
    pool = PersonaPool(a.personas)
    seeds = [make_seed(a.track, i, rng, T, D, A, N, pool) for i in range(a.n)]
    common.write_jsonl(a.out, seeds)
    print(f"wrote {len(seeds)} seeds -> {a.out}")


if __name__ == "__main__":
    main()
