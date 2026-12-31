import pyarrow.parquet as pq,collections,json,re,sys
cols=['speaker_id','gender','age_group','state','district','area','language','scenario','duration','snr','c50','cer','utmos_mos','nisqa_mos_pred','speaking_rate','utterance_pitch_mean','new_path','text','split']
T=pq.read_table('/fsx/speech_data/DATA2/parquet_files/extra/indicvoices-r_final.parquet',columns=cols).to_pylist()
def f(x):
    try: return float(re.search(r"-?[0-9]+\.?[0-9]*(?:[eE]-?[0-9]+)?",str(x)).group(0))
    except: return None
best={}
for r in T:
    d,s,c,u,n=f(r['duration']),f(r['snr']),f(r['cer']),f(r['utmos_mos']),f(r['nisqa_mos_pred'])
    if None in (d,s,c,u) or not(4<=d<=12) or c>0.05 or s<30 or not(50<=len(r['text'])<=170): continue
    sc=u+(n or 0)/2
    k=r['speaker_id']
    if k not in best or sc>best[k][0]: best[k]=(sc,r)
print("speakers with a clean clip",len(best))
by=collections.Counter((r['language'],r['gender']) for _,r in best.values())
L=collections.Counter(r['language'] for _,r in best.values()); print(L.most_common(25))
print("hindi",by[('hindi','male')],by[('hindi','female')])
json.dump([dict(r,score=round(sc,2)) for sc,r in best.values()],open(sys.argv[1],"w"),ensure_ascii=False)
