"""Shared helpers: config loading, OpenAI-compatible LLM client, JSON parsing, jsonl IO."""
import json, os, re, time, random, urllib.request, urllib.error, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(ROOT, "configs")


def load_yaml(path):
    import yaml
    with open(path) as f:
        return yaml.safe_load(f)


def tracks():
    return load_yaml(f"{CFG}/tracks.yaml")


def assistant():
    return load_yaml(f"{CFG}/assistant.yaml")


def names():
    return load_yaml(f"{CFG}/names.yaml")


def domains():
    return {os.path.splitext(os.path.basename(p))[0]: load_yaml(p) for p in sorted(glob.glob(f"{CFG}/domains/*.yaml"))}


def read_jsonl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def write_jsonl(p, rows):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


class LLM:
    """Minimal client for a vLLM OpenAI-compatible server (gpt-oss-120b by default)."""

    def __init__(self, url, model, reasoning_effort="low", max_tokens=4000, timeout=300, retries=3):
        self.url = url.rstrip("/") + "/chat/completions"
        self.model, self.effort, self.max_tokens, self.timeout, self.retries = model, reasoning_effort, max_tokens, timeout, retries

    def chat(self, system, user, temperature=0.9, max_tokens=None, effort=None):
        body = {"model": self.model, "temperature": temperature, "max_tokens": max_tokens or self.max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if "gpt-oss" in self.model:
            body["reasoning_effort"] = effort or self.effort
        last = None
        for i in range(self.retries):
            try:
                req = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    out = json.load(r)
                msg = out["choices"][0]["message"]
                text = msg.get("content") or ""
                if not text.strip():
                    raise ValueError("empty content (reasoning used the whole token budget?)")
                return text, out.get("usage", {})
            except (urllib.error.URLError, ValueError, KeyError, TimeoutError) as e:
                last = e
                time.sleep(2 * (i + 1) + random.random())
        raise RuntimeError(f"LLM call failed after {self.retries} tries: {last}")

    def chat_json(self, system, user, **kw):
        text, usage = self.chat(system, user, **kw)
        return parse_json(text), usage


def parse_json(text):
    """Parse the first JSON object in a model reply (tolerates ```json fences and leading prose)."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        s, e = t.find("{"), t.rfind("}")
        if s >= 0 and e > s:
            return json.loads(t[s:e + 1])
        raise
