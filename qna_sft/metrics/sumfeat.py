import pyarrow.parquet as pq, statistics as st, sys, json
from collections import Counter
t=pq.read_table(sys.argv[1]).to_pylist()
cols=['duration_s','mos','u22','snr','c50','speech','music','noise','syl','art','pause','npauses','f0','f0r','arousal','valence','spkmin','xcos_min','rate_dev','bits_per_char','mattr50','repetition_ratio','ev_transcript_error','ev_interactivity','ev_text_difficulty','ev_prosody_dependence','clip','lufs']
for role in ['q','a']:
    R=[r for r in t if r['segment_id'].endswith('_'+role)]; print('##',role,len(R))
    for c in cols:
        v=[r.get(c) for r in R if isinstance(r.get(c),(int,float)) and not isinstance(r.get(c),bool)]
        if v: print(f"  {c:22s} med {st.median(v):8.3f} min {min(v):8.3f} max {max(v):8.3f}")
for c in t[0]:
    if c.startswith('t_') or c in ('grade','transcript_grade','acoustic_tier','linguistic_tier','emo','spk_change','text_quality','register','dialog_act','format','emotion','sentiment','lang','excluded','usable_text'):
        print(c, dict(Counter((r['segment_id'][-1],str(r[c])) for r in t)))
low=[(r['segment_id'],round(r['u22'] or 0,2),round(r['snr'] or 0,1),round(r.get('rate_dev') or 0,2),round(r.get('spkmin') or 0,2)) for r in t]
print('per clip (id,u22,snr,rate_dev,spkmin):'); [print(' ',x) for x in sorted(low,key=lambda x:x[1])[:8]]
