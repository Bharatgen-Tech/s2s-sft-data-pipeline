"""Client for whisper_server.py (24 Dec 2026, Dhruv). Used by choose_takes.py and comma_rule.py when WHISPER_URL is set,
e.g. WHISPER_URL=http://127.0.0.1:8090 (several comma-separated URLs are tried in turn). Without WHISPER_URL they load
openai-whisper on the CPU as before."""
import json, os, random, time, urllib.parse, urllib.request
import numpy as np

URLS = [u.strip().rstrip("/") for u in os.environ.get("WHISPER_URL", "").split(",") if u.strip()]


def enabled():
    return bool(URLS)


def words(x16k, prompt, cond):
    """x16k: float32 mono at 16 kHz -> [[word, start, end], ...] (word keeps Whisper's leading space, as openai-whisper)."""
    body = np.ascontiguousarray(x16k, dtype=np.float32).tobytes()
    q = urllib.parse.urlencode({"prompt": prompt or "", "cond": "1" if cond else "0"})
    err = None
    for attempt in range(8):
        u = random.choice(URLS)
        try:
            req = urllib.request.Request(f"{u}/words?{q}", body, {"Content-Type": "application/octet-stream"})
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except Exception as e:
            err = e; time.sleep(1 + attempt)
    raise RuntimeError(f"whisper service failed: {err}")
