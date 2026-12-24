"""Make BFSI_v3/scripts/tts_render_fast from Priti's tts_render (24 Dec 2026). Only the Whisper calls change: with
WHISPER_URL set they go to whisper_server.py (faster-whisper on the GPU, same model and decoding); without it, as before."""
import os, shutil, sys
SRC, DST, EXTRA = sys.argv[1], sys.argv[2], sys.argv[3]
if os.path.exists(DST):
    shutil.rmtree(DST)
shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("_archive", "__pycache__", "original", "refs_cache"))
os.symlink(os.path.join(SRC, "refs_cache"), os.path.join(DST, "refs_cache"))       # shared reference cache, as in her folder
for f in ("whisper_client.py", "whisper_server.py"):
    shutil.copy(os.path.join(EXTRA, f), DST)


def sub(path, old, new):
    p = os.path.join(DST, path); s = open(p).read()
    assert s.count(old) == 1, (path, old[:60], s.count(old))
    open(p, "w").write(s.replace(old, new))


TAG = "  # 24 Dec 2026 (Dhruv): with WHISPER_URL the words come from whisper_server.py on the GPU (same model and decoding)"
sub("choose_takes.py",
    'def init():\n    global W\n',
    'def init():\n    global W\n    import whisper_client\n    if whisper_client.enabled(): return' + TAG + '\n')
sub("choose_takes.py",
    '    s = W.transcribe(resample_poly(x, 2, 3 * sr // 24000).astype(np.float32), language="en", temperature=0.0, fp16=False, word_timestamps=True, condition_on_previous_text=False, initial_prompt=y)["segments"]',
    '    import whisper_client; xx = resample_poly(x, 2, 3 * sr // 24000).astype(np.float32)\n'
    '    if whisper_client.enabled(): s = [{"words": [{"word": a, "start": b, "end": c} for a, b, c in whisper_client.words(xx, y, False)]}]' + TAG + '\n'
    '    else: s = W.transcribe(xx, language="en", temperature=0.0, fp16=False, word_timestamps=True, condition_on_previous_text=False, initial_prompt=y)["segments"]')
sub("comma_rule.py",
    '        r = _model().transcribe(resample_poly(x, 2, 3 * sr // 24000).astype(np.float32), language="en", temperature=0.0, fp16=False, word_timestamps=True, initial_prompt=" ".join(ws))\n'
    '        words = [[w["word"], float(w["start"]), float(w["end"])] for g in r["segments"] for w in g["words"]]',
    '        import whisper_client; xx = resample_poly(x, 2, 3 * sr // 24000).astype(np.float32)\n'
    '        if whisper_client.enabled(): words = whisper_client.words(xx, " ".join(ws), True)' + TAG + '\n'
    '        else:\n'
    '            r = _model().transcribe(xx, language="en", temperature=0.0, fp16=False, word_timestamps=True, initial_prompt=" ".join(ws))\n'
    '            words = [[w["word"], float(w["start"]), float(w["end"])] for g in r["segments"] for w in g["words"]]')
open(os.path.join(DST, "README_FAST.md"), "w").write(
    "# tts_render_fast (24 Dec 2026)\n\nA copy of Priti's `tts_render` (BFSI/scripts/tts_render, 22 Dec release). Takes (PAUSE_TAKES), scoring, prosody "
    "rules and everything else are unchanged.\n\nOnly change: `choose_takes.py` and `comma_rule.py` get Whisper word times from "
    "`whisper_server.py` (faster-whisper small.en, float32, on the GPUs) when `WHISPER_URL` is set, instead of loading openai-whisper "
    "on the CPU in every process. Same model and decoding (greedy, temperature 0, same prompt, word timestamps). On 60 real takes the "
    "words and word times were identical. Without `WHISPER_URL` the original CPU path runs.\n")
print("patched", DST)
