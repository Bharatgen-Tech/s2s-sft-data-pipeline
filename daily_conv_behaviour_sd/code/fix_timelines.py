"""Move Drama 3 voice directions out of timeline.json turn text in S3 (idempotent: only files that still contain a tag are rewritten)."""
import boto3, json, re, sys
from concurrent.futures import ThreadPoolExecutor
B, P = "bg-speech-data", "admin/Daily_conv-Behaviour_SD/"
s3 = boto3.client("s3"); TAG = re.compile(r"\[([^\]]*accent[^\]]*)\]")
def fix(k):
    t = json.loads(s3.get_object(Bucket=B, Key=k)["Body"].read()); n = 0
    for e in t["timeline"]:
        tags = TAG.findall(e.get("text", ""))
        if tags:
            e.setdefault("direction", tags[0]); e["text"] = re.sub(r"\s*(?:/\s*)?\[[^\]]*accent[^\]]*\]\s*", " ", e["text"]).strip(); n += 1
    if n: s3.put_object(Bucket=B, Key=k, Body=json.dumps(t, indent=1, ensure_ascii=False).encode(), ContentType="application/json")
    return n > 0
keys = [o["Key"] for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=P) for o in pg.get("Contents", []) if o["Key"].endswith("/timeline.json")]
with ThreadPoolExecutor(64) as ex: r = list(ex.map(fix, keys))
print(f"checked {len(keys)}, fixed {sum(r)}")
