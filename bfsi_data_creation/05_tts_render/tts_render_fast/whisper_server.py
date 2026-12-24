"""Whisper word-timing service for the BFSI voice step (24 Dec 2026, Dhruv).

    python3 whisper_server.py <port> [gpus=0,1,...] [workers per GPU]

Serves faster-whisper small.en in float32 on the given GPUs. choose_takes.py and comma_rule.py call it (through
whisper_client.py) instead of loading openai-whisper on the CPU in every process. Same model and the same decoding as
their openai-whisper calls: greedy (beam 1), temperature 0, their initial prompt, word timestamps, no VAD. On 60 real takes
the words and word times were identical to openai-whisper small.en (fp32).

POST /words?prompt=<text>&cond=<0|1>   body: float32 mono samples at 16 kHz   ->   [[word, start, end], ...]
GET  /health                                                                     ->   ok
"""
import json, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import numpy as np
from faster_whisper import WhisperModel

PORT = int(sys.argv[1])
GPUS = [int(g) for g in (sys.argv[2] if len(sys.argv) > 2 else "0").split(",")]
PER = int(sys.argv[3]) if len(sys.argv) > 3 else 2
M = WhisperModel("small.en", device="cuda", device_index=GPUS, compute_type="float32", num_workers=PER * len(GPUS), cpu_threads=4)   # 4 CPU threads: CPU-side work only, words unchanged
stats = {"n": 0, "sec": 0.0, "t0": time.time()}
lock = threading.Lock()


def words(x, prompt, cond):
    seg, _ = M.transcribe(x, language="en", beam_size=1, best_of=1, temperature=0.0, word_timestamps=True,
                          condition_on_previous_text=cond, initial_prompt=prompt, vad_filter=False)
    return [[w.word, float(w.start), float(w.end)] for s in seg for w in s.words]


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code, body):
        b = body.encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/health") or self.path.startswith("/v1/models"):        # /v1/models: lb.py health check
            el = time.time() - stats["t0"]
            return self._send(200, json.dumps({"ok": True, "gpus": GPUS, "done": stats["n"], "per_s": round(stats["n"] / max(el, 1), 1)}))
        self._send(404, "{}")

    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path != "/words":
            return self._send(404, "{}")
        n = int(self.headers.get("Content-Length", 0)); x = np.frombuffer(self.rfile.read(n), dtype=np.float32).copy()
        try:
            w = words(x, q.get("prompt", [""])[0] or None, q.get("cond", ["1"])[0] == "1")
        except Exception as e:
            return self._send(500, json.dumps({"error": str(e)}))
        with lock:
            stats["n"] += 1; stats["sec"] += len(x) / 16000
        self._send(200, json.dumps(w))


words(np.zeros(16000, np.float32), "warm up", False)
srv = ThreadingHTTPServer(("0.0.0.0", PORT), H); srv.daemon_threads = True
print(f"whisper service on :{PORT}, GPUs {GPUS}, {PER} workers per GPU", flush=True)
srv.serve_forever()
