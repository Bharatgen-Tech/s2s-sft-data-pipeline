"""LLM judge for generated dialogues (4 Dec 2026). Used by generate_dialogues.py (second stage) and eval_dialogues.py.

The judge sees the script (beats with the clause text) and the dialogue, never which model wrote it, and returns
per turn:  beat  followed / partial / missed      fact  ok / minor / major / na
and per dialogue: follow-up answered correctly, summary consistent, non-responsive turns, contradictions, invented facts.

problems() turns a verdict into errors (the dialogue is regenerated) and warnings (kept, listed in the report).
Turns whose plan act is a deliberate mistake (C1-C4) are not held against the dialogue: the judge sometimes marks
them as errors even though the beat asks for the mistake.
"""
import json, re

MISTAKE_ACTS = ("C1", "C2", "C3", "C4")
TAGS = re.compile(r"\[[^\]]*\]\s*")       # inline emotion tags

SYSTEM = ("You are a strict reviewer of scripted insurance phone-call dialogues. You compare a dialogue with the "
          "script it was written from and with the policy clause text quoted in that script. You judge only what "
          "is written; you do not reward style or length.")

RULES = """For EVERY turn of the dialogue, judge:
- "beat": "followed" if the turn does what its beat in the script says; "partial" if it does part of it or adds
  something the beat does not ask for; "missed" if it does something else.
  "missed" is only for a turn that fails its main move (for example answers when it should only ask, or ignores
  what the other speaker said). A turn that makes its main move but leaves out a listed detail is "partial".
  Words in quotes inside a beat are examples of the kind of thing to say, not required wording: a turn that does
  the same job in other words is "followed" (the dialogue is meant to vary its acknowledgements).
  Acknowledgement wording is never a reason for "partial" or "missed", even where the beat says "opens by naming
  it: ..." with an example: any short acknowledgement of the customer's feeling counts.
  Customer turns are judged on their main move and feeling. A missing listed detail (repeating a fact again,
  phrasing it as a question, "sir" or "ma'am", the exact rhetorical question, asking for a senior) makes the turn
  "partial", not "missed".
  A beat that says "makes a deliberate mistake" is followed when the turn makes that mistake.
  A beat that says the customer gets something wrong is followed when the customer gets it wrong.
  A turn that ends in "..." was cut off by the other speaker on purpose: it is "followed" if it says the main point
  of its beat before the cut. A customer turn that cuts in is judged on what it reacts to.
- "fact": for turns that state anything about the policy: "ok" if it agrees with the clause text in the script;
  "minor" if it is imprecise or slightly overstated; "major" if it is wrong, contradicts the clause, or states a
  rule, figure or condition that is not in the clause text. If the clause text does not mention a point, saying it is
  covered, not covered, paid, not paid or makes no difference is "major": not mentioned does not mean "no". A rule, deadline or
  document that the clause ties to one case only (death, loss of a limb, an increase in cover, one of two policies),
  stated as if it applied here when it does not, is "major". An
  assistant turn that agrees with a customer's statement the clause text does not support is also "major". Use "na" for turns with no policy content (greetings,
  thanks, the policy number, a deliberate mistake the beat asks for).
- "note": a few words of evidence for any value other than "followed" / "ok" / "na"; otherwise "".

Then judge the whole dialogue:
- "followup_correct": "yes" / "partly" / "no" / "na": is the customer's follow-up question answered correctly from the clause?
- "summary_consistent": "yes" / "partly" / "no": does the customer's summary near the end match what the assistant said and the clause?
- "non_responsive_turns": list of turn numbers that do not respond to the turn before them.
- "contradictions": list of short descriptions of places where the dialogue contradicts itself.
- "invented": list of short descriptions of policy facts stated that are not in the clause text.
- "illogical": list of {"turn": n, "why": "..."} for turns that do not make sense after what was actually said
  before them, whatever the script asks: correcting something the other person got right, reacting to news or a
  figure that was never given, disappointment or relief that does not fit what was said, ignoring a question just
  asked, confirming the customer's summary by talking about a different point, asking again something already answered, or a close that does not fit the call. Planned mistakes (a wrong
  figure in the customer's summary, wrong ID digits, the assistant's planned slip) are not illogical in themselves;
  judge whether the turns around them respond to them sensibly. Use [] when every turn follows.

Return JSON only:
{"turns": [{"turn": 1, "beat": "...", "fact": "...", "note": ""}, ...], "followup_correct": "...",
 "summary_consistent": "...", "non_responsive_turns": [], "contradictions": [], "invented": [], "illogical": []}"""


def strip_target(beat):
    """Drop the acoustic-target bracket after the speaker name; the judge does not need it."""
    i = beat.find(" (")
    if i < 0:
        return beat
    d = 0
    for k in range(i + 1, len(beat)):
        d += beat[k] == "("
        d -= beat[k] == ")"
        if d == 0:
            return beat[:i] + beat[k + 1:]
    return beat


MARKS = re.compile(r"\s*\{\s*(bc|cut|pause)[^}]*\}\s*", re.I)


def spoken(x):
    """Turn text for the judge: no tags; backchannels and the lookup pause left out; a cut-off turn ends in "...". """
    x = TAGS.sub("", x)
    x = re.sub(r"\s*\{\s*cut\s*\}\s*$", "...", x.strip())
    return re.sub(r"\s{2,}", " ", MARKS.sub(" ", x)).strip()


def messages(script, rec, texts):
    names = {"Customer": rec["customer_name"], "Agent": rec["agent_name"]}
    # the tag instructions ("Tags: open with ...") are checked in code, and the judge sees the text without tags
    # 7 Dec 2026: the "Delivery:" part (backchannels, cut-ins, lookup pause, length) is checked in code, not by the judge
    raw_beats = [b for ph in script["narrative_flow"].values() for b in ph["dialogue_beats"]]
    beats = [re.sub(r" (Delivery|Tags?): .*$", "", strip_target(b)) for b in raw_beats]
    # 9 Dec 2026: the planned summary mistake is made concrete (or dropped, when the assistant said no figure) at run
    # time; the judge must see the beat the dialogue was written from, not the generic one in the script
    import split_turns as S
    mt = S.mistake_turns(rec["turns"]) or ()
    # 10 Dec 2026: turns on a point the wording does not mention are reworded at run time too (split_turns.gap_beat)
    extra = [i for i, b in enumerate(raw_beats) if i < len(rec["turns"]) and i not in mt
             and S.gap_beat(rec["turns"], i, S.beat_text(raw_beats, i)) != S.beat_text(raw_beats, i)]
    for i in (*mt, *extra):
        if i is not None and i < len(beats):
            b, _ = S.planned_beat(rec["turns"], i, texts, S.beat_text(raw_beats, i))
            if not b.startswith(names[rec["turns"][i]["speaker"]]):
                b = f"{names[rec['turns'][i]['speaker']]} {b[0].lower()}{b[1:]}"
            beats[i] = f"Turn {i + 1}: {b}"
    # inline emotion tags ("[calm, warm] ...") are left out: the judge checks content, not delivery
    dlg = [f"{i}. {names[t['speaker']]}: {spoken(x)}" for i, (t, x) in enumerate(zip(rec["turns"], texts), 1)]
    if len(texts) != len(rec["turns"]):
        dlg.append(f"(the dialogue has {len(texts)} turns; the script has {len(rec['turns'])})")
    user = "\n".join(["SCENE", script["scene"], "",
                      "SCRIPT BEATS (one per turn, with the clause text the assistant must rely on):", *beats, "",
                      "DIALOGUE:", *dlg, "", *(["ALSO REMEMBER", rec["_note"], "What this note allows is never a fact error.", ""] if rec.get("_note") else []), RULES])
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def parse(raw):
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", raw, re.S)
    for cand in (raw, m.group(0) if m else None):
        if cand:
            try:
                d = json.loads(cand)
                if isinstance(d, dict) and isinstance(d.get("turns"), list):
                    return d
            except json.JSONDecodeError:
                pass
    return None


ACK_ONLY = re.compile(r"acknowledg|phras|wording|I understand|I hear you|nam\w* (the )?(customer'?s? )?(frustration|feeling|worry|concern)|apolog", re.I)
OTHER_MISS = re.compile(r"\band\b|fact|clause|figure|question|senior|repeat|new (information|fact|detail)|added|answer|summary|digit", re.I)


FACT_SYSTEM = "You check insurance phone calls for wrong information. You trust only the policy wording you are given. Return JSON only."

FACT_RULES = """Check every line the ASSISTANT says, and every time it agrees with the customer, against the POLICY WORDING and SCENE.
List only clear problems a careful insurance trainer would not let pass:
- "wrong": contradicts the wording, or states a rule, figure, deadline, document or order that the wording does not give.
- "misapplied": true only in a case that is not this customer's (death, loss of a limb, only the increased amount, the other policy),
  but said as if it applied.
- "silent": the wording does not mention the point, but the assistant says yes, no, covered, not covered or no difference.
- "agreed": the assistant agrees with something the customer said that the wording does not support.
- "off_point": the assistant's reply does not deal with what the customer just said or asked.
- "clipped": an assistant line is written like a note, with words missing (not normal spoken English).
Do NOT list: details left out, simple inference or arithmetic, rounding, sympathy, greetings, turns that ask for or look up the policy number,
the sum insured given in the scene, or these planned-mistake turns: {skip}.
Return JSON only: {{"problems": [{{"turn": 1, "type": "...", "why": "a few words"}}]}} (an empty list if there are none)."""


def fact_messages(script, rec, texts):
    """10 Dec 2026: a second, separate check with only the policy wording and the call, without the script's beats (the main judge
    tends to accept whatever the beat asked for)."""
    import split_turns as S
    skip = {i + 1 for i in (S.mistake_turns(rec["turns"]) or ()) if i is not None and i % 2 == 1 and rec["turns"][i]["speaker"] == "Customer"}
    skip |= {i for i, t in enumerate(rec["turns"], 1) if t["act"] in MISTAKE_ACTS}
    dlg = [f"{i}. {'Customer' if t['speaker'] == 'Customer' else 'Assistant'}: {spoken(x)}" for i, (t, x) in enumerate(zip(rec["turns"], texts), 1)]
    user = "\n".join(["POLICY WORDING", rec["excerpt"].strip(), "", "SCENE", script["scene"], *(["", "ALSO REMEMBER", rec["_note"]] if rec.get("_note") else []), "", "CALL", *dlg, "",
                      FACT_RULES.format(skip=", ".join(map(str, sorted(skip))) or "none")])
    return [{"role": "system", "content": FACT_SYSTEM}, {"role": "user", "content": user}]


def parse_facts(raw):
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None
    return d["problems"] if isinstance(d, dict) and isinstance(d.get("problems"), list) else None


def fact_problems(found, rec):
    errs, warns = [], []
    acts = {i: t["act"] for i, t in enumerate(rec["turns"], 1)}
    found = [x for x in found if isinstance(x, dict) and isinstance(x.get("turn"), int) and 1 <= x["turn"] <= len(rec["turns"])]
    clipped = [x for x in found if x.get("type") == "clipped"]
    for x in found:
        n, ty = x.get("turn"), x.get("type")
        if acts.get(n) in MISTAKE_ACTS or not acts.get(n):          # planned slips; customer turns have no act
            continue
        t = rec["turns"][n - 1]
        if ty == "off_point" and (t.get("cut") or t["act"] in ("A5", "A7", "CHECK", "CLOSE", "GREET") or re.search("gives no new reason|acknowledges|Holds to the clause", t["what"])):
            ty = "off_point, as planned"         # 10 Dec 2026: the plan only acknowledges or repeats the rule here
        if ty == "clipped" and t.get("cut"):
            ty = "clipped, cut off as planned"
        line = f"turn {n}: fact check: {ty} ({(x.get('why') or '').strip()})"
        (errs if ty in ("wrong", "misapplied", "silent", "agreed", "off_point") or (ty == "clipped" and len(clipped) > 1) else warns).append(line)
    return errs, warns


def problems(verdict, rec):
    """(errors, warnings) from a judge verdict. Errors: a major fact error or a missed beat on a normal turn, the
    follow-up answered wrongly, or a summary that does not match. Warnings: minor fact slips, invented facts and
    contradictions the judge lists (these lists also pick up the deliberate mistakes, so they do not fail)."""
    errs, warns = [], []
    acts = {i: t["act"] for i, t in enumerate(rec["turns"], 1)}
    # 7 Dec 2026: customer turns planned to get something wrong (summary, ID digits) are not held against it either
    planned_wrong = {i for i, t in enumerate(rec["turns"], 1) if t.get("wrong_summary") or t.get("wrong_digits")}
    cut = {i for i, t in enumerate(rec["turns"], 1) if t.get("cut")}
    for t in verdict.get("turns", []):
        n = t.get("turn")
        if acts.get(n) in MISTAKE_ACTS or n in planned_wrong:
            continue
        note = (t.get("note") or "").strip()
        if t.get("fact") == "major":
            errs.append(f"turn {n}: judge: fact error ({note})")
        elif t.get("fact") == "minor":
            warns.append(f"turn {n}: judge: imprecise ({note})")
        if t.get("beat") == "missed" and n not in cut:        # a cut-off turn may lose the end of its beat
            pt = rec["turns"][n - 1] if isinstance(n, int) and 1 <= n <= len(rec["turns"]) else {}
            # 10 Dec 2026: turns written by code, plain acknowledgements and missing details of an angry customer's line are no reason to reject
            soft = (pt.get("act") in ("A5", "CHECK", "CLOSE", "GREET") or
                    pt.get("speaker") == "Customer" and (not note or re.search(r"senior|repeat|continue|listen|phras", note, re.I)))
            if soft or ACK_ONLY.search(note) and not OTHER_MISS.search(note):
                # 9 Dec 2026: the wording of an acknowledgement is varied on purpose; it is never a reason to reject
                warns.append(f"turn {n}: judge: acknowledgement wording ({note})")
            else:
                errs.append(f"turn {n}: judge: beat missed ({note})")
    if verdict.get("followup_correct") == "no":
        errs.append("judge: follow-up question answered wrongly")
    if verdict.get("summary_consistent") == "no" and not any(t.get("wrong_summary") for t in rec["turns"]):
        # 7 Dec 2026: a planned customer mistake in the summary, corrected by the assistant, is not an error
        errs.append("judge: customer's summary does not match the call")
    for x in verdict.get("illogical") or []:            # 9 Dec 2026: logic across turns is its own check
        if isinstance(x, dict):
            n = x.get("turn")
            if acts.get(n) in MISTAKE_ACTS or n in planned_wrong:
                continue
            errs.append(f"turn {n}: judge: does not follow from what was said ({(x.get('why') or '').strip()})")
        elif isinstance(x, str) and x.strip():
            errs.append(f"judge: does not follow from what was said ({x.strip()})")
    for k in ("invented", "contradictions"):
        for x in verdict.get(k) or []:
            warns.append(f"judge: {k[:-1] if k == 'contradictions' else 'invented'}: {x}")
    if verdict.get("fact_check"):
        fe, fw = fact_problems(verdict["fact_check"], rec)
        errs, warns = errs + fe, warns + fw
    return errs, warns
