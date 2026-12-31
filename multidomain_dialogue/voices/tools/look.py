import pyarrow.parquet as pq, collections
for f in ["/fsx/speech_data/DATA2/parquet_files/extra/rasa_updated_v3.parquet","/fsx/speech_data/DATA2/parquet_files/extra/indicvoices-r_final.parquet"]:
    t=pq.ParquetFile(f); print("\n==",f.split("/")[-1],t.metadata.num_rows,"rows"); print(t.schema_arrow.names)
    b=next(t.iter_batches(batch_size=3)).to_pylist()
    for r in b[:2]: print({k:(str(v)[:120]) for k,v in r.items()})
