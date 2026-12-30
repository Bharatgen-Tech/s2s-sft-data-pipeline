"""Emotion tags at bad news (29 Dec). In 10 of 23 talks where a family death is mentioned the listener's reply was tagged neutral/calm, so the voice would sound flat.
fix_emotions(U): the person sharing news of a family death / serious accident sounds sad, the first reply sounds concerned. Only flat tags are changed. Free, code only."""
import re
FAM = r"(?:father|mother|papa|mummy|mom|dad|brother|sister|husband|wife|son|daughter|uncle|aunt|aunty|grand\w+|nani|nana|dadi|dada|cousin|nephew|niece|baby|child|friend|parents?|in-law)"
DEATH = re.compile(rf"\b(?:my|our|his|her|their)\s+(?:\w+\s+){{0,2}}?{FAM}\b(?:\s+\S+){{0,5}}?\s(?:passed away|died|is no more|has expired|expired (?:last|yesterday|this|on|in|suddenly)|was killed)\b|\b(?:lost|after losing) (?:my|our|his|her) (?:\w+ )?{FAM}\b(?! (?:card|number|phone|documents?|bag))", re.I)
HURT = re.compile(rf"\b(?:my|our)\s+(?:\w+\s+)?{FAM}\b(?:\s+\S+){{0,5}}?\s(?:met with an accident|had an accident|is in (?:the )?icu|is critical|had a (?:heart attack|stroke)|has cancer)\b", re.I)
FLAT = {"neutral", "calm", "curious", "informative", "professional", "helpful", "polite", "confident", "firm", "advisory", "matter-of-fact", "casual", "friendly", "happy", "cheerful", "routine", "serious", "formal"}
def fix_emotions(U):
    n = 0
    for i, u in enumerate(U):
        d = DEATH.search(u["text"]); h = None if d else HURT.search(u["text"])
        if not (d or h): continue
        if u.get("emotion", "neutral") in FLAT | ({"worried", "anxious"} if d else set()): u["emotion"] = "sad" if d else "worried"; n += 1
        for v in U[i + 1:i + 3]:
            if v["spk"] != u["spk"]:
                if v.get("emotion", "neutral") in FLAT: v["emotion"] = "concerned"; n += 1
                break
    return n
