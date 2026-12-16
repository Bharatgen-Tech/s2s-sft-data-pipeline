#!/usr/bin/env python3
"""Inventory of the converted policy documents (rag/policies_md) for policy selection.

One row per document: insurer, product, document kind, product type, pages, matching fact card,
and, for every section key the 9 active scenarios need, the pages where a candidate clause
heading/phrase appears. These are LOCATOR hits only (keyword search), used to pick policies.
They are not excerpts: clause text is copied verbatim from the .md / PDF in the extraction step.

Outputs (in --out): inventory.csv, inventory.md
"""
import argparse, csv, json, pathlib, re

RAG = pathlib.Path("/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/insurance-bot-data/rag")

# Active scope (Priti, 2 Dec 2026): S03, S07, S09 are out.
SCENARIO_SECTIONS = {
    "S01": ["accident_definition", "exclusions"],
    "S02": ["sum_insured", "room_rent_and_sub_limits"],
    "S04": ["pre_existing_disease", "waiting_period"],
    "S05": ["claim_procedure", "claim_documents_and_deadlines"],
    "S06": ["coverage"],
    "S08": ["grace_period", "lapse_and_revival"],
    "S10": ["nominee"],
    "S11": ["free_look_and_refund"],
}
SCENARIO_TYPES = {"S01": "Personal accident", "S02": "Health", "S04": "Health", "S05": "Personal accident",
                  "S06": "PAIR", "S08": None, "S10": None, "S11": None}

# Locator phrases per section key (case-insensitive). Deliberately specific, to find the clause itself.
LOCATORS = {
    "accident_definition": r"\baccident(al)?\b\s*(:|means|is\s+a\s+sudden|shall\s+mean)",
    "exclusions": r"\b(general|permanent|standard|specific)?\s*exclusions?\b",
    "sum_insured": r"\bsum\s+insured\b\s*(:|means|shall\s+mean)",
    "room_rent_and_sub_limits": r"\broom\s+rent\b",
    "pre_existing_disease": r"\bpre[-\s]?existing\s+diseases?\b",
    "waiting_period": r"\bwaiting\s+period\b",
    "claim_procedure": r"\b(claim\s+procedure|procedure\s+for\s+(availing|claim)|notification\s+of\s+claim|intimation\s+of\s+claim)\b",
    "claim_documents_and_deadlines": r"\b(documents?\s+to\s+be\s+submitted|claim\s+documents|submission\s+of\s+(claim\s+)?documents|list\s+of\s+documents)\b",
    "coverage": r"\b(scope\s+of\s+cover|benefits?\s+covered|coverage|what\s+is\s+covered|in[-\s]?patient\s+(hospitali[sz]ation|care|treatment))\b",
    "grace_period": r"\bgrace\s+period\b",
    "lapse_and_revival": r"\b(break\s+in\s+(the\s+)?policy|revival|reinstate?ment|lapse)\b",
    "nominee": r"\bnominat(ion|e)|\bnominee\b",
    "free_look_and_refund": r"\bfree[-\s]?look\b",
}
PAGE = re.compile(r"<!-- page (\d+) -->")


def pages_of(md):
    out, cur = {}, 0
    for part in PAGE.split(md)[1:]:
        if part.isdigit():
            cur = int(part)
        else:
            out[cur] = part
    return out


def doc_kind(stem):
    k = stem.rsplit("__", 1)[-1]
    return k if k in {"wordings", "brochure", "cis", "prospectus"} else "other"


def product_type(card, name):
    t = (card or {}).get("policy_type")
    if t == "personal_accident" or re.search(r"personal-accident|saral-suraksha", name):
        return "Personal accident"
    return "Health"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md-dir", default=str(RAG / "policies_md"))
    ap.add_argument("--cards", default=str(RAG / "extracted"))
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent.parent / "inventory"))
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)

    rows = []
    for f in sorted(pathlib.Path(a.md_dir).glob("*.md")):
        name = f.stem
        insurer, rest = name.split("__", 1)
        product = rest.rsplit("__", 1)[0]
        card_path = pathlib.Path(a.cards) / f"{name}.json"
        card = json.loads(card_path.read_text()) if card_path.exists() else None
        md = f.read_text(encoding="utf-8")
        P = pages_of(md)
        row = {"doc": name, "insurer": insurer, "product": product, "kind": doc_kind(name),
               "type": product_type(card, name), "card_type": (card or {}).get("policy_type") or "",
               "pages": len(P), "fact_card": "yes" if card else "no"}
        for key, pat in LOCATORS.items():
            rx = re.compile(pat, re.I)
            hits = [n for n, t in P.items() if rx.search(t)]
            row[key] = ",".join(map(str, hits[:6])) + ("+" if len(hits) > 6 else "")
        # scenarios this single document could serve (all its section keys located)
        ok = []
        for sid, keys in SCENARIO_SECTIONS.items():
            ty = SCENARIO_TYPES[sid]
            if ty not in (None, "PAIR") and ty != row["type"]:
                continue
            if all(row[k] for k in keys):
                ok.append(sid)
        ok.append("S12")
        row["scenarios"] = " ".join(ok)
        rows.append(row)

    cols = list(rows[0].keys())
    with open(out / "inventory.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(rows)
    with open(out / "inventory.md", "w", encoding="utf-8") as fh:
        short = ["doc", "kind", "type", "pages", "fact_card", "scenarios"]
        fh.write("| " + " | ".join(short) + " |\n|" + "---|" * len(short) + "\n")
        for r in rows:
            fh.write("| " + " | ".join(str(r[c]) for c in short) + " |\n")
    print(len(rows), "documents ->", out)


if __name__ == "__main__":
    main()
