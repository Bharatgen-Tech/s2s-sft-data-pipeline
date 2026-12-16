#!/usr/bin/env python3
"""
Run Priti's generate_dialogues.py against a MiMo V2.6 Pro vLLM server.

Why this wrapper exists
-----------------------
generate_dialogues.py's APIBackend was written for gpt-oss-120b and hard-codes
three gpt-oss assumptions that break on MiMo. Rather than fork the 64 KB script
(which would drift from Priti's copy), this imports it and patches the three
spots at runtime, so her updates are picked up automatically.

  1. reasoning_effort is sent on every request (line ~610). Her own --help calls
     it "gpt-oss only". vLLM can reject it as an unknown field for MiMo.

  2. MiMo emits thinking tokens, which cannot satisfy a JSON schema. MiMo's
     chat template has a real off switch:
         {%- if enable_thinking is false -%}{{- '<think></think>' -}}
     so by default this wrapper sends chat_template_kwargs
     {"enable_thinking": false} and KEEPS the JSON schema -- the better of the
     two options. Only with MIMO_THINKING=on does it instead drop the schema,
     which is what her offline backend does at line ~581 and which her comment
     at line ~593 confirms is safe: "no structured output: the checks still
     catch bad counts".

     Note that is_reasoning_model() (line ~520) matches only
     model_type == "gpt_oss" or "gpt-oss" in the path, so MiMo (model_type
     "mimo_v2") is misdetected as a NON-reasoning model. We correct that too,
     for the offline backend's benefit.

  3. content is None is returned as "ERROR: empty answer", with her own comment
     "e.g. the thinking used up max_tokens". With thinking on and a 6000-token
     budget this happens often, so we fall back to reasoning_content and report
     budget exhaustion distinctly from a real failure.

Usage is identical to hers. One env var is added:

  MIMO_THINKING=off (default)  thinking disabled, JSON schema kept
  MIMO_THINKING=on             thinking enabled, JSON schema dropped

NOTE on --workers: this server reports "Maximum concurrency ... 3.06x", i.e. it
holds about 3 requests in flight. Anything above ~4 workers only builds a queue.
"""
import json
import os
import sys
import time
import urllib.request

PROMPT_GEN = os.environ.get("PROMPT_GEN", "/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release/prompt_gen_v2")  # v2 is LOCKED for P1/P7; wrapper patches in-process only
sys.path.insert(0, PROMPT_GEN)

import generate_dialogues as gd  # noqa: E402

THINKING = os.environ.get("MIMO_THINKING", "off").strip().lower() in ("on", "1", "true", "yes")

# ---------------------------------------------------------------- model probing


def _model_type(path):
    try:
        return json.load(open(os.path.join(path, "config.json"))).get("model_type", "")
    except (OSError, ValueError):
        return ""


def is_mimo(model):
    """MiMo served from a container path: config.json is not visible from here, so match the name too."""
    return _model_type(model).startswith("mimo") or "mimo" in os.path.basename(model.rstrip("/")).lower()


def is_gpt_oss(model):
    return _model_type(model) == "gpt_oss" or "gpt-oss" in model


# Patch 2a: teach the detector about MiMo, so the offline backend also drops the schema.
_orig_is_reasoning_model = gd.is_reasoning_model


def is_reasoning_model(path):
    return True if is_mimo(path) else _orig_is_reasoning_model(path)


gd.is_reasoning_model = is_reasoning_model

# ---------------------------------------------------------------- patched APIBackend

_BUDGET = "ERROR: thinking used the whole max_tokens budget (finish_reason %s); raise --max-tokens"


def _one(self, j, seed, effort=None, temperature=None, structured=True):
    """Same contract as gd.APIBackend._one, minus the gpt-oss-only assumptions."""
    model = self.a.model
    body = {"model": model, "messages": j["messages"], "temperature": temperature or self.a.temperature,
            "top_p": 0.9, "max_tokens": self.a.max_tokens, "seed": seed}

    # Patch 1: reasoning_effort is a gpt-oss field; never send it to other models.
    if is_gpt_oss(model):
        body["reasoning_effort"] = effort or self.a.reasoning_effort

    # Patch 2b: turn thinking off at the chat-template level (MiMo supports it),
    # which lets the JSON schema stay on. With thinking on, the schema must go.
    # Only MiMo behaviour changes here. gpt-oss keeps her original APIBackend
    # behaviour (schema always sent), so baselines stay comparable.
    drop_schema = False
    if is_mimo(model):
        if THINKING:
            drop_schema = True
        else:
            body["chat_template_kwargs"] = {"enable_thinking": False}
    if structured and not drop_schema:
        body["response_format"] = {"type": "json_schema",
                                   "json_schema": {"name": "dialogue",
                                                   "schema": gd.schema(len(j["rec"]["turns"]))}}

    req = urllib.request.Request(self.a.base_url.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "EMPTY")})
    err = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                c = json.load(r)["choices"][0]
                msg = c.get("message") or {}
                text = msg.get("content")
                # Patch 3: vLLM's --reasoning-parser splits thinking out into
                # reasoning_content; if content is empty the answer may still be there.
                if not text:
                    text = msg.get("reasoning_content") or msg.get("reasoning")
                if not text:
                    return _BUDGET % c.get("finish_reason")
                return text
        except Exception as e:                       # network or server error: wait and try again
            err = e
            time.sleep(2 * (attempt + 1))
    return "ERROR: " + str(err)


gd.APIBackend._one = _one


def main():
    model = None
    for k, v in enumerate(sys.argv):
        if v == "--model" and k + 1 < len(sys.argv):
            model = sys.argv[k + 1]
    if model and is_mimo(model):
        print("[mimo-wrapper] MiMo detected: reasoning_effort dropped; thinking %s; JSON schema %s"
              % ("ON" if THINKING else "OFF", "dropped" if THINKING else "kept"), flush=True)
    gd.main()


if __name__ == "__main__":
    main()
