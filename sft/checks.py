"""Rule checks on a generated transcript (no LLM)."""
import re

KINDS = {"turn", "backchannel", "continuation", "interruption"}
BAD_CHARS = re.compile(r"[0-9#*_/\\|<>{}=+%$₹@~^&]|https?:|www\.|\.com\b")
MD = re.compile(r"^\s*([-•]|\d+[.)])\s", re.M)


def repair(utts):
    """Deterministic fixes instead of rejecting: a 'backchannel' by the speaker who is already talking, or a
    'continuation' by the other speaker, is relabelled as an ordinary turn. Returns the number of relabels."""
    n, last_main = 0, None
    for i, u in enumerate(utts):
        k = u.get("kind")
        if i and k == "backchannel" and u.get("speaker") == utts[i - 1].get("speaker"):
            u["kind"] = "turn"; n += 1
        elif k == "continuation" and last_main is not None and u.get("speaker") != last_main:
            u["kind"] = "turn"; n += 1
        if u.get("kind") != "backchannel":
            last_main = u.get("speaker")
    return n


def check(s, utts, track_cfg):
    issues = []
    if not utts:
        return ["no utterances"]
    sp = {u.get("speaker") for u in utts}
    if sp - {"agent", "user"}:
        issues.append(f"bad speaker names {sp - {'agent', 'user'}}")
    if len(sp & {"agent", "user"}) < 2:
        issues.append("only one speaker")
    first = utts[0].get("speaker")
    if s["track"] == "T1_service" and first != "agent":
        issues.append("agent must speak first in a service call")
    lo, hi = track_cfg["turns"]
    if not (max(2, lo // 2) <= len(utts) <= hi * 2):
        issues.append(f"{len(utts)} utterances, expected about {lo}-{hi}")
    last_main = None   # speaker of the last non-backchannel utterance
    for i, u in enumerate(utts):
        t = (u.get("text") or "").strip()
        k = u.get("kind")
        if i and k == "backchannel" and u.get("speaker") == utts[i - 1].get("speaker"):
            issues.append(f"utt {i}: backchannel by the same speaker who is talking")
        if k == "continuation" and last_main is not None and u.get("speaker") != last_main:
            issues.append(f"utt {i}: continuation by a different speaker")
        if k != "backchannel":
            last_main = u.get("speaker")
        tg = (u.get("tags") or "").lower().strip()
        if tg and tg.strip(" .!?") == t.lower().strip(" .!?"):
            issues.append(f"utt {i}: tags repeat the text instead of describing delivery")
        if not t:
            issues.append(f"utt {i}: empty text"); continue
        if u.get("kind") not in KINDS:
            issues.append(f"utt {i}: bad kind {u.get('kind')}")
        if not (u.get("tags") or "").strip():
            issues.append(f"utt {i}: no tags")
        m = BAD_CHARS.search(t)
        if m:
            issues.append(f"utt {i}: unspeakable '{m.group(0)}' in: {t[:60]}")
        if MD.search(t) or "**" in t:
            issues.append(f"utt {i}: markdown/list")
        if len(t.split()) > 60:
            issues.append(f"utt {i}: {len(t.split())} words (too long for one utterance)")
        if u.get("kind") == "backchannel" and len(t.split()) > 3:
            issues.append(f"utt {i}: backchannel longer than 3 words")
        try:
            p = int(u.get("pause_ms", 300))
            if not -1500 <= p <= 4000:
                issues.append(f"utt {i}: pause_ms {p} out of range")
        except (TypeError, ValueError):
            issues.append(f"utt {i}: pause_ms not a number")
    if s.get("domain"):
        ag = s["agent"]
        user_text = " ".join(u["text"].lower() for u in utts if u.get("speaker") == "user")
        if ag["gender"] == "female" and re.search(r"\bsir\b", user_text):
            issues.append("customer calls the female agent 'sir'")
        if ag["gender"] == "male" and re.search(r"\b(madam|ma'am|maam)\b", user_text):
            issues.append("customer calls the male agent 'madam'")
    if s.get("domain"):
        c = s["customer"]
        agent_text = " ".join(u["text"].lower() for u in utts if u.get("speaker") == "agent")
        want, wrong = ("madam", "sir") if c["gender"] == "female" else ("sir", "madam")
        if re.search(rf"\b{wrong}\b", agent_text) and not re.search(rf"\b{want}\b", agent_text):
            issues.append(f"agent calls a {c['gender']} customer '{wrong}'")
    return issues


def to_renderer(utts):
    """Pipeline transcript -> insurance_gen renderer format (S2 = agent, S1 = customer/user)."""
    out = []
    for i, u in enumerate(utts):
        tags = (u.get("tags") or "neutral").strip().strip("[]")
        out.append({"speaker": "S2" if u["speaker"] == "agent" else "S1", "text": f"[{tags}] {u['text'].strip()}",
                    "kind": u.get("kind", "turn"), "emotion": tags.split(",")[0].strip(), "pause_ms": int(u.get("pause_ms", 300)),
                    "turn": i + 1})
    return {"utterances": out}
