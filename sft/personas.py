"""Build a compact customer-persona pool from Nemotron-Personas-India parquet files.

  PYTHONPATH=/nvme/dhruv.patil_personas/pylib python3 -m sft.personas \
      --parquet '/nvme/dhruv.patil_personas/nemotron_india/data/en_IN-*.parquet' --out personas/pool_en_IN.jsonl

Keeps the fields the prompts use; the persona text starts with the person's name ("Bhai Shekh, a ...").
Per-domain filtering (age, education, urban weight) happens at seeding time (sft/seed.py).
"""
import argparse, glob, json, os, re

KEEP = ["uuid", "persona", "professional_persona", "linguistic_background", "sex", "age", "marital_status",
        "education_level", "occupation", "first_language", "second_language", "zone", "state", "district"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", required=True, help="glob of parquet files")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    import pyarrow.parquet as pq
    n = 0
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        for p in sorted(glob.glob(a.parquet)):
            for r in pq.read_table(p, columns=KEEP).to_pylist():
                name = r["persona"].split(",")[0].strip()
                if not name or len(name.split()) > 4 or re.search(r"\d", name):
                    continue
                r["name"] = name
                r["linguistic_background"] = (r.get("linguistic_background") or "")[:400]
                r["professional_persona"] = (r.get("professional_persona") or "")[:400]
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                n += 1
                if a.limit and n >= a.limit:
                    break
            if a.limit and n >= a.limit:
                break
    print(f"wrote {n} personas -> {a.out}")


if __name__ == "__main__":
    main()
