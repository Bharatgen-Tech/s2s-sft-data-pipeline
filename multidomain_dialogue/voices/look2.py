import pyarrow.parquet as pq,sys
for f in sys.argv[1:]:
    t=pq.ParquetFile(f); s=t.schema_arrow; print("\n==",f.split("/")[-1],t.metadata.num_rows,"rows",t.metadata.num_row_groups,"groups")
    print([(n,str(s.field(n).type)[:20]) for n in s.names])
    cols=[n for n in s.names if "binary" not in str(s.field(n).type) and "struct" not in str(s.field(n).type)]
    r=t.read_row_group(0,columns=cols).slice(0,2).to_pylist()
    for x in r: print({k:str(v)[:100] for k,v in x.items()})
