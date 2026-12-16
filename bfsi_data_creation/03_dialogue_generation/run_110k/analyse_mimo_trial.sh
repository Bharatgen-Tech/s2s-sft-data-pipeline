#!/bin/bash
# Score the MiMo trial against gpt-oss on identical scripts and identical
# prompt_gen_v2 code, and APPEND the result to MIMO_vs_GPTOSS.md.
# Re-runnable: reads only files on /fsx, so it works after the node is freed.
set -uo pipefail
D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues
DOC="${DOC:-$D/MIMO_vs_GPTOSS.md}"

{
echo
echo "---"
echo
echo "# MiMo trial vs gpt-oss -- measured $(date -u '+%Y-%m-%d %H:%M UTC')"
echo
echo 'Same `20k` scenario scripts, same `prompt_gen_v2` (re-locked for ALL patterns),'
echo 'same judge. This replaces the 53-turn MiMo sample used earlier in this document.'
echo
echo '## MiMo server config (optimised)'
echo
echo '    --max-model-len 4096      (was 16384)'
echo '    --kv-cache-dtype fp8'
echo '    --max-num-seqs 64'
echo '    --max-tokens 1500         (must shrink to fit 4k context)'
echo '    --batch-size 64, --workers 128, TP8'
echo
echo '    vLLM reported: GPU KV cache 99,541 tokens, Maximum concurrency 24.30x'
echo '    (was 50,072 tokens / 3.06x at 16k context)'
echo '    Observed in flight: 64 -- max_num_seqs became the limit, not KV cache.'
echo
python3 - <<'PY'
import json, glob, collections
D='/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues/pilot'

def score(pat):
    beat=collections.Counter(); fact=collections.Counter(); n=0
    for f in glob.glob(pat):
        try: d=json.load(open(f))
        except Exception: continue
        t=d.get('turns') or []
        if not t: continue
        n+=1
        for x in t:
            beat[x.get('beat','?')]+=1; fact[x.get('fact','?')]+=1
    return n, sum(beat.values()), beat, fact

mn, mt, mb, mf = score(D+'/mimotrial/20k/_judge/*/*.json')
gn, gt, gb, gf = score(D+'/full110k/20k/_judge/*/*.json')

print('## Turn-level quality')
print()
print('| metric | MiMo V2.6 Pro | gpt-oss-120b |')
print('|---|---|---|')
print(f'| dialogues judged | {mn} | {gn} |')
print(f'| turns | {mt} | {gt} |')
for k in ('followed','partial','missed'):
    a = f'{100*mb.get(k,0)/mt:.1f}%' if mt else 'n/a'
    b = f'{100*gb.get(k,0)/gt:.1f}%' if gt else 'n/a'
    print(f'| beat {k} | {a} | {b} |')
for k in ('major','minor'):
    a = f'{100*mf.get(k,0)/mt:.1f}%' if mt else 'n/a'
    b = f'{100*gf.get(k,0)/gt:.1f}%' if gt else 'n/a'
    print(f'| fact {k} | {a} | {b} |')
print()

def rep(pat):
    t=collections.Counter()
    for f in glob.glob(pat):
        try: r=json.load(open(f))
        except Exception: continue
        for k in ('passed','failed','for_review','with_warnings'): t[k]+=r.get(k,0)
    return t

print('## Dialogue-level (finished shards only)')
print()
print('| model | n | passed | for_review | failed |')
print('|---|---|---|---|---|')
for lbl, pat in (('MiMo', D+'/mimotrial/20k/report_shard*.json'),
                 ('gpt-oss', D+'/full110k/20k/report_shard*.json')):
    t = rep(pat); d = t['passed']+t['failed']+t['for_review']
    if d:
        print(f"| {lbl} | {d} | {100*t['passed']/d:.1f}% | {100*t['for_review']/d:.1f}% | {100*t['failed']/d:.2f}% |")
    else:
        print(f'| {lbl} | 0 | - | - | - | (no finished shards)')
print()
PY
echo '## Throughput'
echo
echo '| | dialogues/min | note |'
echo '|---|---|---|'
echo '| MiMo, generic recipe (16k ctx) | 0.38 | 3 dialogues in 8 min, 3 concurrent |'
echo '| MiMo, optimised (4k + fp8) | ~8 | ~21x faster; 64 concurrent |'
echo '| gpt-oss-120b (24 shards, batch 200) | ~144 | avg since first write |'
echo
echo 'MiMo optimised is still ~18x slower than gpt-oss, so it remains unusable for'
echo 'the 110k bulk run -- but the 4k-context + fp8-KV change (suggested by the team,'
echo 'initially under-rated in this document) is worth ~21x and should be kept for any'
echo 'future MiMo work.'
} >> "$DOC"
echo "appended to $DOC"
tail -60 "$DOC"
