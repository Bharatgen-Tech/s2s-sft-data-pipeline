#!/usr/bin/env python3
"""Copy policy clauses verbatim from the converted wordings into policies.json for the generator.

Reads an extraction spec (policies/extract_spec_*.json): for each section, the page and a start anchor
(and optionally an end anchor, inclusive). The text between them is copied from
rag/policies_md/<md>.md. Only Markdown formatting is removed (bold/underline markers, <br>, <mark>,
table pipes, list dashes, extra spaces); no words are added, dropped or changed.
Every section keeps its page so the human check can compare it with the PDF page.

Usage: python3 tools/extract_clauses.py policies/policies.json policies/extract_spec_S02.json [more specs ...]
       Specs are merged by policy_id (sections added together), so each scenario can have its own spec.
"""
import json, pathlib, re, sys

MD_DIR = pathlib.Path("/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/insurance-bot-data/rag/policies_md")
PAGE = re.compile(r"<!-- page (\d+) -->")


def pages(md_name):
    text = (MD_DIR / f"{md_name}.md").read_text(encoding="utf-8")
    parts = PAGE.split(text)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}


def find(hay, needle, start=0):
    m = re.search(re.escape(needle), hay[start:], re.I)
    return (start + m.start(), start + m.end()) if m else (-1, -1)


def cut(page_text, start, end=None):
    s, _ = find(page_text, start)
    if s < 0:
        raise ValueError(f"start anchor not found: {start!r}")
    if end:
        _, e = find(page_text, end, s)
        if e < 0:
            raise ValueError(f"end anchor not found after start: {end!r}")
        return page_text[s:e]
    m = re.search(r"\n\s*\n", page_text[s:])           # to end of paragraph
    return page_text[s:s + m.start()] if m else page_text[s:]


def clean(t):
    t = t.replace("Policy Wording", "\n") if t.rstrip().endswith("Policy Wording") else t
    t = re.sub(r"<br\s*/?>", " ", t)
    t = re.sub(r"</?(mark|u|sup|sub)>", "", t)
    t = t.replace("**", "").replace("__", "")
    t = re.sub(r"(?<!\w)_(?=\S)|(?<=\S)_(?!\w)", "", t)  # _italic_ markers
    t = re.sub(r"^\s*#+\s*", "", t, flags=re.M)
    t = re.sub(r"^\s*[-●]\s+", "", t, flags=re.M)         # list bullets
    t = re.sub(r"\|\s*\|?", " ", t)                       # table pipes
    t = re.sub(r"(\s*-{3,})+\s*", " ", t)                 # table rules
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\s*\n\s*", "\n", t).strip()
    return t


def main(out_path, *spec_paths):
    merged = {}
    for sp in spec_paths:
        for p in json.loads(pathlib.Path(sp).read_text(encoding="utf-8"))["policies"]:
            if p["policy_id"] in merged:
                merged[p["policy_id"]]["sections"].update(p["sections"])
            else:
                merged[p["policy_id"]] = json.loads(json.dumps(p))
    out, errors = [], []
    for p in merged.values():
        P = pages(p["md"])
        rec = {k: v for k, v in p.items() if k != "sections"}
        rec["sections"] = {}
        for key, sec in p["sections"].items():
            texts, pgs = [], []
            for part in sec["parts"]:
                try:
                    texts.append(clean(cut(P[part["page"]], part["start"], part.get("end"))))
                    pgs.append(part["page"])
                except (ValueError, KeyError) as e:
                    errors.append(f"{p['policy_id']} {key} p{part['page']}: {e}")
            if texts:
                joined = texts[0]
                for nxt in texts[1:]:                       # continue mid-sentence parts with a space
                    joined += (" " if not joined.rstrip().endswith((".", ";", ":")) and nxt[:1].islower() else "\n") + nxt
                rec["sections"][key] = {"clause": sec["clause"], "text": joined,
                                        "page": ",".join(str(x) for x in sorted(set(pgs))),
                                        "checked_against_pdf": False}
        out.append(rec)
    pathlib.Path(out_path).write_text(json.dumps({"policies": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(out)} policies, {sum(len(r['sections']) for r in out)} sections -> {out_path}")
    if errors:
        print("ERRORS:\n" + "\n".join(errors))
        return 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]) or 0)
