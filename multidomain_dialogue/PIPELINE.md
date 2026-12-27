# Multi-domain Indian duplex dialogue pipeline (judged, 27 Dec 2026)

Code: this folder; lists and research in docs/. Run folder (outputs, not on fsx): /nvme/dhruv.patil_text_data/multidomain_night on node 9.

| Level | What | Input -> Output | Model / where |
|---|---|---|---|
| 0 Grounding | real Indian situations + verified facts | research -> situations_v2.json (2,165 situations, 14 domains; BFSI, QnA skipped in run), grounding.json, vetted_facts.json | once |
| 1 Scenarios | ~45 causes per situation, vetted; emotion arc, shape, turns, genders, persona seed, service vs chat | situations -> scenarios/<domain>.jsonl, 110k rows/domain (generate_scenarios.py) | gpt-oss-120b |
| 2 Card | persona fits role (age, job, region, village names for farmers), relationship, phone/in person, language setting, ID check only if needed (~14%), cut-in plan, backchannel level, first speaker | scenario row -> card (gen_dom.py) | code |
| 3 Plan | setting + relevant verified facts | card -> plan | gpt-oss-120b |
| 4 Write | whole dialogue at once, emotion per turn, cut-ins as dash-broken lines, real brands, follows checklist_rules.txt | card+plan+facts -> turns (judge.py compose2) | Qwen3.5-397B-A17B-FP8, reasoning |
| 5 Judge | 7 axes (naturalness, facts, logic, roles, Indian realism, emotion, situation fit), issues with turn+fix; pass = no major issue; one rewrite + re-judge if failed | dialogue -> verdict (judge.py) | same Qwen, reasoning |
| 6 Hard rules | unasked ID digits, name used before said, arre/yaar to stranger, spoken phone numbers, "who's this" between friends | code |
| 7 Timing | backchannels in pauses (~3-4/min), turn timeline, cut-in overlaps | -> out_judged/<domain>/dom1_<id>.json (status pass/fail) | code |
| 8 Audio | age/gender/accent voice (58+ older voice), emotion direction, stereo mix | pass dialogues -> wav/mp3 + timeline (to_render_md.py -> bsd_pipeline) | Drama 3 |

Orchestration: overnight.py (servers, 12 generators, free-node grab: judge if >=450 GB disk via start_judge_node.sh, else gpt-oss); watch.py (20-min watchdog: judge health, crash/pass/mix, revokes unjudged passes); corpus_audit.py (repeated phrases, openings, names, mix across the pool).
Target mix: ~60% service/expert calls, ~40% everyday chats (~10% of chats in person). Target 2,000 h per domain.
Lists: situations_list.md / .tsv (all situations by domain), Dialogue realism checklist.md (64 rules, 40 sources; 60 used in checklist_rules.txt), sample_scenarios_*.jsonl (first 200 rows per domain).
