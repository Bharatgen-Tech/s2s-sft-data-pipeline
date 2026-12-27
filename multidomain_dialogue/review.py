"""Second reader: a strict domain expert + dialogue editor. review(utterances, domain, setting, chat) -> list of serious problems ([] = pass)."""
import json, re
EXPERT = {"Telecom": "an Indian telecom operations expert", "Healthcare": "a senior Indian physician", "Agriculture": "an Indian agriculture extension officer", "Legal": "an Indian advocate",
          "News": "an Indian fact-checker", "Entertainment": "an Indian film and sports journalist"}
PROMPT = """You are EXPERT and a strict dialogue editor. Read the conversation and list only SERIOUS problems, each with the turn number:
- "unsafe": advice that could harm someone (starting, stopping or dosing prescription medicine without proper examination, missing an emergency sign, unsafe chemical use, advice that breaks the law).
- "wrong_fact": a statement about India, the law, a scheme, a product, medicine or technology that is false or invented (wrong scheme amounts, wrong procedure, impossible cause). Ordinary made-up personal details, prices in a normal range and unnamed shops or companies are fine.
- "illogical": the talk contradicts itself, a question is ignored, or a reply does not follow.
- "says_emotion": a speaker announces a feeling in an unnatural way ("I'm a bit relieved to know the limits", "I'm curious about the free case"). Natural lines ("I'm really worried about her") are fine once.
- "role_mixup": a speaker says something that belongs to the other person, or friends or family speak like customer care.
Do not list small style wishes. Return ONLY JSON: {"problems": [{"turn": int, "type": str, "issue": short text, "fix": short text}]}"""
def review(U, domain, setting, chat):
    txt = f"DOMAIN: {domain}\nSETTING: {setting}\n" + "\n".join(f"{i}. {u['speaker']} [{u['emotion']}]: {u['text']}" for i, u in enumerate(U))
    r = json.loads(re.search(r"\{.*\}", chat([{"role": "system", "content": PROMPT.replace("EXPERT", EXPERT.get(domain, "an Indian subject expert"))}, {"role": "user", "content": txt}]), re.S).group(0))
    return [p for p in r.get("problems", []) if isinstance(p, dict) and p.get("type") in ("unsafe", "wrong_fact", "illogical", "says_emotion", "role_mixup")]
