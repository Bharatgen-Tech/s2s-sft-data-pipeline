# 31 Dec user: questions read flat, feelings read flat. Punctuation-only LLM pass per talk: ? for questions, ! for strong feeling, … for trailing off / hesitation.
# Words must stay identical (checked); otherwise the line keeps its original text with the rule-based question fix.
import json,re,sys
sys.path.insert(0,"/nvme/dhruv.patil_text_data/multidomain_night/code"); sys.path.insert(0,"/tmp/claude-2015/s/055105423159/scratchpad/matched")
import express_pass as X
from qfix import fix
SYS="""You fix punctuation in a spoken dialogue so a text-to-speech voice reads each line with the right feeling. Change ONLY punctuation marks; never add, remove, reorder or respell a word, never touch [sound tags] or the em dash at a cut-off.
- A line or sentence that asks something ends with "?" (also tag questions: "…, na?", "…, right?").
- Strong feeling ends with "!": surprise, delight, alarm, anger, pleading, relief, a shout, an exclamation like "Arre!", "Oh no!", "Wow!", "Haan!".
- Sadness, worry, hesitation or a thought trailing off may use "…" (at most one per line), e.g. "The claim got rejected… because of one mistake."
- A spoken afterthought gets a comma where it starts, so the voice takes a small breath there: the main bit first, then the added phrase. "क्या हुआ, इतनी सीरियस आवाज़ में?" "Where were you, the whole evening?" "मैं तो बोल रहा था, कल से।" Only at a real afterthought or breath point (one every 8 to 12 words at most), never a comma every few words.
- Calm statements keep "." Do not put "!" on every line: only where the feeling is strong; most lines stay as they are.
Return JSON {"lines": ["line 1 text", "line 2 text", ...]} with exactly the same number of lines."""
W=lambda t:re.sub(r"[^\w\s\[\]—-]|_","",t).lower().split()
def emopunct(U):
    user="\n".join(f"{i+1}. ({u.get('voice') or u.get('emotion','')}) {u['text']}" for i,u in enumerate(U))
    out=[fix(u["text"]) for u in U]
    try:
        L=X.ask(SYS,user+"\n\nReturn the lines without the numbers and without the (feeling) notes.",.3)["lines"]
        if len(L)==len(U):
            for i,(a,b) in enumerate(zip(U,L)):
                b=re.sub(r"^\d+\.\s*","",b).strip()
                if W(b)==W(a["text"]) and b: out[i]=fix(b)
    except Exception as e: print("emopunct err",str(e)[:80],file=sys.stderr)
    return out
if __name__=="__main__":
    U=[dict(text="हाँ बोल ना, क्या हुआ इतनी सीरियस आवाज़ में?",voice="Curious, upbeat, friendly warmth"),dict(text="The hospital claim got rejected because of a mistake.",voice="worried, direct, voice tight with bad news"),dict(text="What mistake.",voice="alarmed"),dict(text="Arre we finally got the tickets.",voice="excited, delighted"),dict(text="Okay I will call them tomorrow then.",voice="tired, resigned")]
    for a,b in zip(U,emopunct(U)): print(a["text"]," -> ",b)
