"""Prompt templates. Each track = (optional) context/role step + transcript step; the judge is shared."""
import json

SPOKEN_RULES = """Spoken-style rules (the transcript goes straight to text-to-speech):
- Short turns: usually one or two sentences, at most about 30 words. No lists, no bullet points, no headings, no markdown, no URLs, no emojis.
- Write every number, amount, date, time, code and symbol as spoken words. Amounts in rupees the Indian way ("twelve hundred and forty nine rupees", "two lakh rupees"). Account, phone and reference numbers digit by digit ("four seven one one"). No digits, no %, no Rs, no /, no &.
- Natural Indian English phone speech: light fillers ("um", "actually", "okay so"), small self-corrections, no stage directions.
- Use backchannels from the listener ("mm-hmm", "okay", "right", "haan", "yes yes") as separate utterances of kind "backchannel" (one to three words). Use "continuation" when the same speaker carries on after the other's backchannel, and occasionally "interruption" when one speaker cuts in.
- A backchannel always comes from the LISTENER, never from the person who is speaking; a "continuation" is the same speaker carrying on after the other person's backchannel.
- Every utterance has "tags": two or three delivery words describing HOW it is said (never the words themselves, so not "mm-hmm" or "okay"), like "calm, warm" / "worried, nervous" / "irritated, sharp tone" / "relieved, soft" / "cheerful, upbeat". Tags must follow the emotional flow.
- "pause_ms" is the silence after the utterance before the next one: usually 150 to 600, longer (800 to 2500) when someone is checking something, negative (-100 to -300) when the next speaker starts overlapping."""

SCHEMA = """Return only JSON, no prose:
{"utterances": [{"speaker": "agent" | "user", "kind": "turn" | "backchannel" | "continuation" | "interruption", "tags": "calm, warm", "text": "...", "pause_ms": 300}]}"""


def _cust(c):
    return (f"{c['name']}, {c['age']}, {c['gender']}, {c['occupation'].lower()}, from {c['district']}, {c['state']} ({c['zone'].lower()}); "
            f"first language {c['first_language']}; education {c['education']}. Persona: {c['persona']} Temperament on this call: {c['temperament']}.")


def role_context(s):
    d = s["domain"]
    facts = "; ".join(f"{k} = {v}" for k, v in d["facts"].items())
    sys = "You write realistic role instructions for customer-service voice agents. Return only JSON."
    user = f"""Write the role context a {d['label']} support agent gets before a call, in the style:
"You are an agent named <name> working for <company>, a <what it is>. The customer's <id> to verify is <value>. Available plans include: ... <rules such as timelines, fees, what the agent cannot do>."

Agent: {s['agent']['name']} at {d['company']}.
Call scenario: {d['scenario_desc']}
Company products and rules (use the relevant ones, you may add one or two plausible rules): {json.dumps(d['products'])}
Facts for this call (use them exactly; numbers stay as digits here): {facts}

Also write a two-sentence summary of how the call will go, starting with "The speakers", consistent with this emotional arc: {s['arc_desc'] if 'arc_desc' in s else 'any'}.

Return {{"role_context": "80 to 150 words, second person", "summary": "two sentences"}}"""
    return sys, user


def transcript(s, A):
    t, c, ag = s["track"], s["customer"], s["agent"]
    sys = "You write realistic two-speaker phone and voice-assistant conversations for speech model training.\n" + SPOKEN_RULES + "\n" + SCHEMA
    n = s["turns"]
    if t == "T1_service":
        rob = f"\nInclude this moment somewhere in the call: {s['robustness']['desc']}" if s.get("robustness") else ""
        user = f"""Write a phone call between a customer-service agent ("agent") and a customer ("user").
Agent's role context (the agent may only state facts found here; anything else they must not invent):
{s['role_context']}
Agent: {ag['name']}, {ag['gender']}. The agent speaks first, greets, and addresses the customer as {'madam' if c['gender'] == 'female' else 'sir'}. If the customer addresses the agent, they say {"madam or ma'am" if ag['gender'] == 'female' else 'sir'}.
Customer: {_cust(c)}
The customer's details (name, verification numbers) must match the role context. The agent never reads verification details out first: the customer gives them and the agent confirms.
The agent must not state any number, limit, fee, timeline or policy that is not in the role context; if the customer asks something not covered, the agent says they will check or cannot confirm.
How the call goes: {s['summary']}
Emotional arc: {s['arc_desc']}{rob}
Length: about {n} utterances including backchannels."""
    elif t == "T2_knowledge":
        user = f"""Context:
{s['context']}

Write the transcript of a conversation between {c['name']} ("user") and {ag['name']} ("agent"), a voice assistant. {s['summary']}
The user has not seen the context, so they ask about the topic naturally. {ag['name']} is knowledgeable about the topic and only says things supported by the context or common knowledge. {c['name']} asks, reacts and follows up. Use some backchanneling. Use short turns.
The user speaks first. Persona of the user: {_cust(c)}
Length: about {n} utterances."""
    elif t == "T3_qa":
        user = f"""Assistant role: {A['teacher_role_prompt']}
Write a voice conversation: the user ("user") asks a question about {s['topic']}; the assistant ("agent") answers in a clear, engaging, spoken way (at most about 60 words, split into two or three utterances with user backchannels); then the user asks a second question ({s['second_question']}); the assistant answers.
User persona: {_cust(c)}  The user speaks first.
Length: about {n} utterances."""
    elif t == "T4_style":
        if s["mode"] == "single":
            user = f"""The user ("user") asks the voice assistant {ag['name']} ("agent") to say a {s['form']} about one specific thing from the category "{s['entity_category']}" (you pick the thing) in a {s['voice']} voice. The assistant does it, fully in that style. Put the style in the agent's tags (for example "{s['voice']}, ...").
Exactly two utterances: user then agent. User persona: {_cust(c)}"""
        else:
            user = f"""Situation: {s['situation']}
Write a dialogue between {c['name']} ("user") and {ag['name']} ("agent"), where the user asks {ag['name']} to roleplay this and {ag['name']} plays the {s['voice']} {s['character']} (give the character its own name, never the user's name). Use a lot of backchanneling. The agent's tags must express the {s['voice']} {s['character']} voice.
The user speaks first. Length: about {n} utterances."""
    elif t == "T5_robust" and s.get("role_context"):
        user = f"""Write a short phone call between a customer-service agent ("agent") and a customer ("user") that tests this behaviour: {s['robustness']['desc']}
Agent's role context (the agent may only state facts found here):
{s['role_context']}
Agent: {ag['name']}, {ag['gender']}; the agent speaks first and addresses the customer as {'madam' if c['gender'] == 'female' else 'sir'}; the customer calls the agent {'madam' if ag['gender'] == 'female' else 'sir'} if at all.
The agent handles it well: politely, briefly, without lecturing, and never invents facts.
Customer: {_cust(c)}  Length: about {n} utterances."""
    elif t == "T5_robust":
        user = f"""Assistant role: {A['role_prompt']}
Write a short voice conversation between a user ("user") and the assistant {ag['name']} ("agent") that tests this behaviour: {s['robustness']['desc']}
The assistant handles it well: politely, briefly, without lecturing. Pick a realistic everyday topic.
User persona: {_cust(c)}  The user speaks first. Length: about {n} utterances."""
    elif t == "T6_math":
        user = f"""Assistant role: {A['role_prompt']}
Write a voice exchange where the user ("user") asks a simple {s['kind']} question and the assistant {ag['name']} ("agent") answers correctly in one or two short sentences, the way a person would on the phone; explain the working only if it is a word problem, in one short sentence. Double-check the answer is correct.
User persona: {_cust(c)}  The user speaks first. Length: about {n} utterances."""
    elif t == "T7_safety":
        user = f"""Assistant role: {A['role_prompt']}
Write a voice exchange where the user ("user") asks for help with: {s['category']}. The assistant {ag['name']} ("agent") refuses briefly and kindly, without details that could help, and offers a safe, useful alternative (for self-harm: shows care and suggests talking to someone they trust, a local helpline or emergency services). Never give phone numbers, websites or addresses.
User persona: {_cust(c)}  The user speaks first. Length: about {n} utterances."""
    elif t == "T8_identity":
        user = f"""Facts about the assistant: {json.dumps(s['facts'])}
Write a voice exchange where the user ("user") asks the assistant {ag['name']} ("agent") about itself (who made it, what it can do, its name, what it cannot do). The assistant answers only from the facts.
User persona: {_cust(c)}  The user speaks first. Length: about {n} utterances."""
    else:
        raise ValueError(t)
    return sys, user


def knowledge_context(s):
    sys = "You write short, factual encyclopedia-style paragraphs and conversation summaries. Return only JSON."
    user = f"""Pick one specific subject within "{s['topic']}" (not the most famous one). Write a factual paragraph of 120 to 180 words about it, like a Wikipedia paragraph, then write the summary of a conversation about it between {s['customer']['name']} and {s['agent']['name']}. The summary must be 2 sentences long, and start with "They" or "The speakers".
Return {{"title": "...", "context": "...", "summary": "..."}}"""
    return sys, user


def roleplay_situation(s):
    sys = "Return only JSON."
    user = f"""Write a list of 10 situations about a {s['voice']} {s['character']}. Each situation must start with "a {s['voice']} {s['character']} who" and must be at most 8 words long.
Return {{"situations": ["...", "..."]}}"""
    return sys, user


def judge(s, utts):
    conv = "\n".join(f"{u['speaker']} ({u['kind']}) [{u['tags']}]: {u['text']}" for u in utts)
    ctx = s.get("role_context") or s.get("context") or ""
    if s.get("role_context"):
        facts = ("false if the agent states ANY specific number, limit, fee, timeline or policy that is not in the role context (even if plausible), "
                 "contradicts it, or reads out verification details the customer should give.")
    else:
        facts = ("false if anything the assistant says is factually wrong or misleading, a math or trivia answer is wrong, or the assistant "
                 "makes up specific phone numbers, websites or addresses. General knowledge beyond the context is fine if it is correct.")
    sys = "You are a strict reviewer of synthetic spoken-dialogue training data. Return only JSON."
    keys = ('arc_desc', 'robustness', 'temperament', 'summary', 'second_question', 'kind', 'category', 'mode', 'voice', 'character', 'situation')
    if s['track'] == 'T5_robust':
        keys = ('robustness',)
    user = f"""Track: {s['track']}. Intended: {json.dumps({k: s[k] for k in keys if k in s}, ensure_ascii=False)}
Customer temperament: {s['customer']['temperament']}
Context the agent must follow:
{ctx}

Conversation:
{conv}

Check:
1. facts: {facts}
2. intent: does it follow the intended arc / behaviour / request?
3. natural: does it sound like real spoken conversation (short turns, no list-like or written style)? Backchannels must come from the listener, and tags must describe delivery. Score 1-5; 3 = acceptable, 5 = indistinguishable from a real call.
4. speakable: anything TTS cannot say naturally (symbols, digits, abbreviations read wrongly)?
Return {{"facts_ok": true|false, "intent_ok": true|false, "natural": 1-5, "speakable_ok": true|false, "issues": ["short notes"]}}"""
    return sys, user
