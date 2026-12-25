"""GPU Whisper large-v3 for barge.py (24 Dec 2026, Dhruv). barge.py loaded large-v3 on the CPU (int8, 4 threads) in every
dialogue process: ~93 at once on 192 cores left the GPUs idle. This serves the SAME model files with the same transcribe
defaults barge.py uses (only language="en" and word_timestamps are set: beam 5, temperature fallback, no VAD), int8 weights
like the CPU run (int8_float16 on the GPU).

    python3 asr_server.py <port> <gpu> [workers]
POST /transcribe?wt=0|1   body: float32 mono 16 kHz  ->  [{"text": ..., "words": [[word, start, end, prob], ...]}, ...]
GET  /v1/models           health check for lb.py
"""
import glob, json, os, sys, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import numpy as np
from faster_whisper import WhisperModel
PORT, GPU = int(sys.argv[1]), int(sys.argv[2]); PER = int(sys.argv[3]) if len(sys.argv) > 3 else 4
snap = os.environ.get("WHISPER_DIR") or sorted(glob.glob("/fsx/speech_data/team_folders/dhruv.patil/hf_cache/hub/models--Systran--faster-whisper-large-v3/snapshots/*"))[-1]
M = WhisperModel(snap, device="cuda", device_index=GPU, compute_type="int8_float16", num_workers=PER, cpu_threads=2)
def tr(x, wt):
    seg, _ = M.transcribe(x, language="en", word_timestamps=wt)
    return [{"text": s.text, "words": [[w.word, float(w.start), float(w.end), float(w.probability)] for w in (s.words or [])]} for s in seg]
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _send(self, code, body):
        b = body.encode(); self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith(("/v1/models", "/health")): return self._send(200, '{"ok": true}')
        self._send(404, "{}")
    def do_POST(self):
        u = urlparse(self.path)
        if u.path != "/transcribe": return self._send(404, "{}")
        x = np.frombuffer(self.rfile.read(int(self.headers.get("Content-Length", 0))), dtype=np.float32).copy()
        try: r = tr(x, parse_qs(u.query).get("wt", ["0"])[0] == "1")
        except Exception as e: return self._send(500, json.dumps({"error": str(e)}))
        self._send(200, json.dumps(r))
tr(np.zeros(16000, np.float32), True)
srv = ThreadingHTTPServer(("0.0.0.0", PORT), H); srv.daemon_threads = True
print(f"asr large-v3 on :{PORT} GPU {GPU}", flush=True); srv.serve_forever()
