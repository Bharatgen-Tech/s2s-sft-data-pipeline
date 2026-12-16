#!/usr/bin/env python3
"""Convert policy PDFs to Markdown, one .md per PDF, with a page marker before each page.

Script version of pdf_to_md.ipynb.

Page markers (<!-- page N -->) keep the PDF page number next to every clause, which the
policy extraction step needs for the human check against the PDF.
Pages with almost no text layer are listed as likely scanned (they need OCR).
Output names are <insurer folder>__<pdf name>.md (same as the fact-card policy_id), so PDFs with
the same name under different insurers (e.g. arogya-sanjeevani__wordings.pdf) do not overwrite each other.

Needs: pymupdf4llm (pip install pymupdf4llm). Optional: rapidocr for scanned pages.

Usage:
  python3 pdf_to_md.py                      # all policy PDFs, skip ones already converted
  python3 pdf_to_md.py --force              # reconvert everything
  python3 pdf_to_md.py --only star-health   # only PDFs whose <insurer>__<name> contains this text
"""
import argparse, json, pathlib, re, sys, time

ROOT = pathlib.Path("/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/insurance-bot-data/rag")
PDF_DIR = ROOT / "corpus"          # searched recursively
OUT_DIR = ROOT / "policies_md"
SKIP_DIRS = {"regulatory"}         # IRDAI circulars etc.: out of scope for policy excerpts


def out_name(pdf_path):
    stem = re.sub(r"^[0-9a-f]{8}-", "", pdf_path.stem)          # drop upload prefix if any
    return f"{pdf_path.parent.name}__{stem}"                     # insurer folder prefix


def convert(pdf_path, out_dir, min_chars=50):
    import pymupdf, pymupdf4llm
    name = out_name(pdf_path)
    doc = pymupdf.open(pdf_path)
    pages = pymupdf4llm.to_markdown(doc, page_chunks=True, show_progress=False)
    parts, low_text = [f"# {name}\n\nSource: {pdf_path.parent.name}/{pdf_path.name}, {len(doc)} pages\n"], []
    for i, p in enumerate(pages, 1):
        text = p["text"].strip()
        if len(text) < min_chars:
            low_text.append(i)
        parts.append(f"\n<!-- page {i} -->\n\n{text}\n")
    out = out_dir / f"{name}.md"
    tmp = out.with_suffix(".md.part")                            # no half-written .md if interrupted
    tmp.write_text("".join(parts), encoding="utf-8")
    tmp.replace(out)
    return out, len(doc), low_text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf-dir", default=str(PDF_DIR))
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    ap.add_argument("--force", action="store_true", help="reconvert PDFs that already have an .md")
    ap.add_argument("--only", help="convert only PDFs whose output name contains this text")
    a = ap.parse_args()

    pdf_dir, out_dir = pathlib.Path(a.pdf_dir), pathlib.Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(p for p in pdf_dir.rglob("*.pdf") if p.parent.name not in SKIP_DIRS)
    if a.only:
        pdfs = [p for p in pdfs if a.only in out_name(p)]
    print(f"{len(pdfs)} PDFs found (regulatory skipped)", flush=True)

    report = []
    for k, pdf in enumerate(pdfs, 1):
        label = f"{pdf.parent.name}/{pdf.name}"
        if not a.force and (out_dir / f"{out_name(pdf)}.md").exists():
            report.append({"pdf": label, "pages": None, "low_text_pages": [], "status": "skipped (exists)"})
            continue
        t = time.time()
        try:
            out, n, low = convert(pdf, out_dir)
            report.append({"pdf": label, "pages": n, "low_text_pages": low, "status": "ok"})
            msg = f"{n} pages, ok" + (f", low text on pages {low}" if low else "")
        except Exception as e:
            report.append({"pdf": label, "pages": 0, "low_text_pages": [], "status": f"failed: {e}"})
            msg = f"failed: {e}"
        print(f"[{k}/{len(pdfs)}] {label}: {msg} ({time.time() - t:.0f}s)", flush=True)

    (out_dir / "_conversion_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    ok = sum(r["status"] == "ok" for r in report)
    sk = sum(r["status"].startswith("skipped") for r in report)
    bad = [r for r in report if r["status"].startswith("failed")]
    low = [r for r in report if r["low_text_pages"]]
    print(f"\nconverted {ok}, skipped {sk}, failed {len(bad)}, with low-text pages {len(low)}")
    print(f"report: {out_dir / '_conversion_report.json'}")


if __name__ == "__main__":
    sys.exit(main() or 0)
