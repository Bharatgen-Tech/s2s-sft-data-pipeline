# Multi-domain Indian-English duplex dialogue text pipeline (v1, Dec 2026)

Text only (rendering is a separate job). No linguist and no hand-made phrase tables; quality is measured automatically.
Design and research: /fsx/dhruv.patil/reports/Indian duplex scenario sources and methods.md

## Files
- gen_dom.py: the writer. Card sampler (rubric labels, behaviour group, outcome, persona from Nemotron-Personas-India, region-matched name,
  domain-fitting IDs) -> cause by Verbalized Sampling -> director (agent role, setting, fact sheet grounded in vetted_facts.json, private cards, beats)
  -> turn-by-turn writer that sees only the current speaker's card -> code cut-ins, number-to-words, rule checks -> expert review + claim check
  (up to 3 rounds, only flagged turns rewritten) -> backchannel events after complete sentences -> JSON with status pass/fail.
- situations.json: the 167 situations of the duplex rubric page (14 domains, emotion arcs).
- vetted_facts.json: short, checked facts per domain; the director and both reviewers treat them as ground truth.
- scorecard.py: pass rate, failure reasons, realism (disfluency, positive turns, thanks endings, honorifics), diversity (distinct-2, top openings and agent starts,
  near-duplicate Jaccard), label coverage.
- analyst.py: gpt-oss reads failures + passing samples and returns a short root-cause / fix list (so iteration needs little human or Claude reading).
- pools.py, review.py: name pools and the expert reviewer (copied from render14/writer).

## Run
python gen_dom.py OUT_DIR --url http://<gpt-oss>/v1/chat/completions --domains "Telecom,Healthcare" --per 100 --workers 64 --seed 1
python scorecard.py OUT_DIR ; python analyst.py OUT_DIR --url ...
Needs pyarrow (from /nvme/dhruv.patil_personas/pylib) and the persona parquet in /nvme/dhruv.patil_personas/nemotron_india.
Outputs go to /nvme (samples: /nvme/dhruv.patil_text_data/dom_samples/v1..v8 on node 9).
