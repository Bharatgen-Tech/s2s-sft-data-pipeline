"""Build the data files for the BFSI insurance dialogue mapping dashboard (draft mapping, 1 Dec 2026)."""
import json, os
OUT = os.path.dirname(os.path.abspath(__file__))

SCEN = [
 # id, policy, question, answered_from, patterns, detail, answer(A1), good(A2), steps(A3), bad(code,text), mistake(C1), followup
 ("S01","Personal accident","Does a fall at home count as an accident?","Definition of accident","P1,P2,P4,P7",
  "gives the last four digits of {id_name}","reads the definition of accident: sudden, external, violent and visible means","confirms a fall at home is covered under that definition",
  "explains how to report the injury within the deadline in the quoted clauses",("B1","reads the exclusion: falls caused by intoxication or a pre-existing condition are not covered"),
  "answers about the premium amount instead of the accident definition","asks whether a sprain counts or only a fracture"),
 ("S02","Health","How much will you pay if I am hospitalised?","Sum insured, room-rent and sub-limits","P1,P2,P3,P7",
  "gives the last four digits of {id_name}","reads the sum insured of five lakh rupees","confirms hospital stay is covered up to five lakh rupees",
  "suggests checking the room category and sum insured printed in the Policy Schedule before admission",("B1","reads the room-rent sub-limit of one percent of the sum insured per day"),
  "answers about the renewal date instead of the claim limit","asks whether ICU charges are also covered"),
 ("S03","Endowment","The agent said I get double my money after ten years. Is that true?","Maturity benefit, guaranteed vs non-guaranteed","P6,P2,P5",
  "gives the last four digits of {id_name}","reads the guaranteed maturity benefit and the non-guaranteed bonus","(not used)",
  "explains where the guaranteed and illustrated values are printed and how to raise a mis-selling complaint",("B2","says the policy does not guarantee double the money; only the sum assured plus declared bonuses"),
  "answers about the premium payment term instead of the maturity value","asks how much is guaranteed in rupees"),
 ("S04","Health","Is my diabetes covered?","Pre-existing disease clause, waiting period","P2,P1,P4,P3,P7",
  "says when the policy started","reads the pre-existing disease clause","confirms diabetes is covered as a pre-existing disease once the waiting period in the clause has been served, and says how long that period is",
  "explains that the waiting period counts from the start of the first policy, so renewing on time keeps the time already served; renewing does not shorten the period",("B1","reads the waiting period: pre-existing diabetes is covered only after thirty-six months"),
  "answers about maternity cover instead of diabetes","asks whether insulin and check-ups are included"),
 ("S05","Personal accident","My father had an accident; what do we do now?","Claim procedure, documents, deadlines","P5,P1,P3",
  "gives the last four digits of {id_name} and the date of the accident","reads the claim procedure","confirms the accident is covered under the policy",
  "lists the steps: inform within seven days, claim form, hospital records, FIR if needed",("B1","reads the claim deadline and documents (such as the FIR for road accidents) as printed in the quoted clauses"),
  "asks for the father's date of birth again after it was given","asks whether hospital bills already paid can be claimed"),
 ("S06","Two policies (health + accident)","Which policy covers this hospital bill?","Both coverage sections","P1,P4,P2,P7",
  "names both policies","reads which policy covers hospitalisation and which covers accidental injury","confirms the health policy covers the bill and the accident policy adds a daily cash benefit",
  "explains which claim to file first",("B1","reads that neither policy covers outpatient bills"),
  "mixes up the two policies and quotes the accident policy for hospitalisation","asks whether both claims can be filed together"),
 ("S07","Term or endowment","Can I claim tax benefit on this?","Tax section printed in the policy","P1,P2",
  "gives the last four digits of {id_name}","reads the tax benefit section printed in the policy","confirms the policy document states the premium is eligible for tax benefit",
  "suggests checking the exact claim with a tax adviser",("B4","says the policy does not state the tax treatment of the maturity amount"),
  "answers about the nominee instead of tax","asks whether the maturity amount is also tax free"),
 ("S08","Any","I missed my premium date; is my policy gone?","Grace period, lapse and revival","P1,P3,P7",
  "gives the last four digits of {id_name} and the missed date","reads the grace period as printed in the quoted clauses","confirms the policy is still active within the grace period",
  "explains how to pay the premium now",("B1","reads that after the grace period revival needs a health declaration"),
  "answers about the claim process instead of the premium","asks whether a late fee applies"),
 ("S09","Term","Till when am I covered?","Policy term, maturity date","P1,P4",
  "gives the last four digits of {id_name}","reads the policy term and the end date","confirms cover runs till the date printed",
  "explains how to extend if allowed",("B1","reads that the cover ends at age sixty-five"),
  "answers with the premium payment term instead of the cover term","asks whether cover continues if a premium is late"),
 ("S10","Any","Who is my nominee and can I change it?","Nominee section, change process","P1,P4,P7",
  "gives the last four digits of {id_name}","reads the nominee name","confirms the nominee and that it can be changed",
  "explains the nominee change form",("B1","reads what the quoted clauses say a nominee change needs"),
  "answers about the premium due date instead of the nominee","asks whether two nominees are allowed"),
 ("S11","Any, recently bought","I want to cancel and get my money back","Free-look period, refund terms","P5,P3,P6,P7",
  "gives the purchase date","reads the free-look period as printed in the quoted clauses","confirms the policy is within the free-look period and can be cancelled",
  "explains how to submit the cancellation request",("B3","reads that stamp duty and medical test costs are deducted from the refund"),
  "answers about surrender value instead of free-look cancellation","asks how many days the refund takes"),
 ("S12","Any","Will the company definitely pay my claim?","Not answerable from the document","P6,P5,P4,P7",
  "gives the last four digits of {id_name}","reads the claim terms and exclusions","(not used)",
  "explains what the policy requires for a claim and how to contact the insurer",("B2","says no claim payment can be promised in advance; it depends on the claim terms"),
  "answers about premium due dates instead of claims","asks what documents make a claim stronger"),
]

# Core customer emotion path per plan (expanded to the 15-turn plans by lengthen_path). Shortened 2 Dec 2026 (Priti): average 8 turns; only the
# two-twist patterns (P3 rebound, P4 agent mistakes) run longer (11 turns, cap 14).
# Dropped: the separate policy-number exchange (folded into the opening) and the separate
# understanding check (folded into the last answer), plus the no-trigger repeat turns they carried.
# 7 Dec 2026 (Priti: "follow the emotion transition dashboard"): paths restored to BFSI Dialogue Mapping_narrowed.html;
# where a dashboard plan breaks the dashboard's own act table it follows the act table (A7 apology alone holds, so P4 stays
# frustrated until the correct answer). "angry" (decided 7 Dec) appears only in P8. check_paths() below enforces the rules.
PATHS = {
 ("S01","P1"):"curious,happy,satisfied",
 ("S01","P2"):"curious,disappointed,disappointed",
 ("S01","P4"):"curious,confused,frustrated,frustrated,neutral",
 ("S02","P1"):"worried,relieved,happy",
 ("S02","P2"):"worried,anxious,worried",
 ("S02","P3"):"worried,relieved,anxious,worried,neutral",
 ("S02","P2b"):"worried,neutral,disappointed",
 ("S03","P6"):"confused,disappointed,disappointed",
 ("S03","P2"):"neutral,disappointed,disappointed",
 ("S03","P5"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,neutral",
 ("S04","P2"):"neutral,anxious,worried",
 ("S04","P1"):"worried,relieved,happy",
 ("S04","P4"):"neutral,confused,frustrated,frustrated,neutral",
 ("S05","P5"):"anxious,worried,relieved",
 ("S05","P1"):"worried,relieved,relieved",
 ("S05","P3"):"worried,relieved,anxious,worried,neutral",
 ("S06","P1"):"confused,satisfied,satisfied",
 ("S06","P4"):"confused,confused,frustrated,frustrated,neutral",
 ("S06","P2"):"confused,disappointed,disappointed",
 ("S07","P1"):"curious,happy,satisfied",
 ("S07","P2"):"curious,confused,neutral",
 ("S08","P1"):"worried,relieved,happy",
 ("S08","P3"):"worried,relieved,worried,worried,neutral",
 ("S09","P1"):"neutral,satisfied,satisfied",
 ("S09","P4"):"neutral,confused,frustrated,frustrated,neutral",
 ("S10","P1"):"worried,satisfied,satisfied",
 ("S10","P4"):"neutral,confused,frustrated,frustrated,neutral",
 ("S11","P5"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,neutral",
 ("S11","P3"):"neutral,relieved,frustrated,disappointed,disappointed",   # 8 Dec 2026 (Priti): ends disappointed, keeps the call short
 ("S11","P6"):"neutral,frustrated,disappointed",
 ("S12","P6"):"worried,frustrated,disappointed",
 ("S12","P5"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,neutral",
 ("S12","P4"):"neutral,confused,frustrated,frustrated,neutral",
 ("S04","P3"):"worried,relieved,anxious,worried,neutral",
 ("S04","P2b"):"worried,neutral,disappointed",
 # P7 plain enquiry (Priti, 2 Dec 2026): no twist; ends satisfied or plainly neutral
 ("S01","P7"):"curious,curious,satisfied",
 ("S02","P7"):"neutral,curious,satisfied",
 ("S04","P7"):"neutral,curious,neutral",
 ("S06","P7"):"neutral,curious,satisfied",
 ("S08","P7"):"neutral,neutral,satisfied",
 ("S10","P7"):"neutral,curious,neutral",
 ("S11","P7"):"neutral,neutral,neutral",
 ("S12","P7"):"neutral,curious,neutral",
 # P8 escalation (Priti, 7 Dec 2026): bad news -> push-back -> anger -> empathy -> what can be done; every scenario
 ("S01","P8"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,disappointed",
 ("S02","P8"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,disappointed",
 ("S04","P8"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,disappointed",
 ("S05","P8"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,disappointed",
 ("S06","P8"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,disappointed",
 ("S08","P8"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,disappointed",
 ("S10","P8"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,disappointed",
 ("S11","P8"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,disappointed",
 ("S12","P8"):"anxious,frustrated,frustrated,angry,frustrated,frustrated,anxious,worried,disappointed",
}
P8_SCENARIOS = {"S01","S02","S04","S05","S06","S08","S10","S11","S12"}

AGENT_TAG = {"GREET":"calm","A1":"calm","A2":"reassuring","A3":"reassuring","A4":"calm","A5":"empathetic","A6":"empathetic","A7":"empathetic",
             "B1":"empathetic","B2":"empathetic","B3":"empathetic","B4":"empathetic","C1":"calm","C2":"calm","C3":"calm","C4":"calm","CHECK":"calm","CLOSE":"calm"}

HEATED_P5 = {"S03", "S11", "S12"}      # 8 Dec 2026: these calm-down calls follow the heated arc (open anxious, never frustrated)


def shape(p, sid):
    return "P8" if p == "P5" and sid in HEATED_P5 else p


def skeleton(p, s):
    sid, pol, q, src, pats, detail, a1, a2, a3, (bcode, btxt), c1, fu = s
    orig_p = p
    p = shape(p, sid)
    # Shortened 2 Dec 2026: the customer gives the identifying detail in the opening turn (no separate
    # A4 exchange), and the understanding check rides on the last answer (no separate CHECK exchange).
    # P1, P2, P5, P6 = 7 turns; P3, P4 (two twists) = 11 turns.
    G = ("GREET","Greets the customer, names the insurance policy assistant and invites the question")
    CL = ("CLOSE","Thanks the customer and closes the call")
    ask = "Asks: " + q
    ask_give = ask + "; in the same turn, " + detail
    chk = ", and checks understanding"
    if p == "P1":
        ag = [G, ("A2" if a2 != "(not used)" else "A1", (a2 if a2 != "(not used)" else a1).capitalize()), ("A1", a1.capitalize() + chk), CL]
        cu = [ask_give, "Reacts to the answer; " + fu, "Takes in the detail and confirms understanding"]
    elif p == "P2":
        ag = [G, (bcode, btxt.capitalize()), ("A5", "Acknowledges the concern, then " + a3 + chk), CL]
        cu = [ask_give, "Reacts to the unwelcome fact", "Listens to the next steps and accepts the answer"]
    elif p == "P3":
        ag = [G, ("A2", a2.capitalize()), (bcode, btxt.capitalize()), ("A5", "Acknowledges that this changes things"), ("A1", a1.capitalize() + chk), CL]
        cu = [ask_give, "Relieved by the good news", "Reacts to the second fact, cutting in as soon as it lands", "Still affected, but lets the assistant go on", "Accepts the full picture"]
    elif p == "P4":
        ag = [G, ("C2", "Asks again for a detail the customer already gave"), ("C1", c1.capitalize()), ("A7", "Apologises for the mix-up and only repeats the customer's real question back to check it, as a question; does not answer it yet (the answer comes in the next assistant turn) (opens by naming it: \"I understand your frustration, sir\")"), ("A1", a1.capitalize() + chk), CL]
        cu = [ask_give, "Repeats the detail, irritated at being asked again (\"I just told you\")", "Cuts in to point out the agent got it wrong and repeats the real question", "Still annoyed, confirms that is the question, briefly (for example \"Yes, that is what I asked\")", "Takes in the answer and confirms understanding"]
    elif p == "P5":
        ag = [G, ("A5", "Acknowledges the customer's state before anything else, then asks for the one detail it needs"), ("A3" if sid in ("S05",) else "A1", (a3 if sid in ("S05",) else a1).capitalize() + chk), CL]
        cu = [ask + " (upset)", "Still shaken; " + detail, "Takes in the answer and confirms understanding"]
    elif p == "P6":
        ag = [G, (bcode, btxt.capitalize()), ("A3", a3.capitalize() + chk), CL]
        cu = [ask_give, "Reacts to the honest answer", "Listens to what can be done and accepts it without a promise"]
    elif p == "P7":
        # Plain enquiry: clear answers only, no unwelcome fact, no mistake; the customer never rises.
        ag = [G, ("A1", a1.capitalize()), ("A1", "Answers the follow-up from the excerpt" + chk), CL]
        cu = [ask_give, "Takes in the answer; " + fu, "Takes in the detail and confirms understanding"]
    elif p == "P8":
        # Escalation (Priti, 7 Dec 2026; rebuilt 8 Dec 2026 from question_bank/complaint_escalation_language_research_2026-12-08.md):
        # one move per customer turn (repair, then insistence, then one controlled angry turn), the agent's plain
        # restatement of the rule is the trigger, then specific acknowledgement, a venting plateau, a second
        # acknowledgement, and only then what can be done. Repeat the fact, never the adjective.
        senior = "; may end by asking politely to speak to a senior (\"Please connect me to someone senior, sir\")" if orig_p == "P8" else ""
        senior_ag = "; if the customer asked for a senior, says it understands why, without promising a callback or any process" if orig_p == "P8" else ""
        ag = [G, (bcode, btxt.capitalize()),
              (bcode, "Opens by naming the customer's frustration (\"I understand your frustration, sir\"), then says again, briefly and calmly, that the rule applies as written; gives no new reason"),
              (bcode, "Holds to the clause a second time, politely and without agreeing (\"I understand your concern, sir, but the clause applies as written\"); gives no new reason"),
              ("A5", "Acknowledges the frustration specifically, naming the reasonable part of what the customer just said (for example \"I understand your frustration, sir, especially since you have paid every year\"), without arguing" + senior_ag),
              ("A5", "Acknowledges that again, briefly and warmly (\"That is completely understandable, sir\"), and adds nothing new"),
              ("A3", a3.capitalize()),
              ("A5", "Acknowledges the worry (\"I understand this is worrying, sir\") and answers it from the quoted clause, adding no new fact"),
              ("A3", "Answers the clarifying question from the quoted clause in short plain sentences, then sums up calmly what the customer can do now, adding no new fact" + chk), CL]
        cu = [ask_give,
              "Cuts in, in two short parts: first only the assistant's own key words or figure from this call, said back as a short question of two to five words (never a word the assistant did not say); then, as a separate sentence, one concrete fact about themselves (how long they have paid, what they declared); no judgement words, keeps \"sir\" or \"ma'am\"",
              "Insists politely: \"But\" plus the same fact again, and asks the assistant to agree (\"That should count for something, no?\"); one move only, no judgement words",
              "Angry but controlled, cutting in on the second restatement: repeats the same fact a third time and asks one rhetorical question (\"Then what is the use of this policy?\"); keeps \"sir\" or \"ma'am\", at most one \"not fair\" or \"not right\", never \"I demand\", \"absurd\", \"unacceptable\" or \"ridiculous\"" + senior,
              "Lower now, venting: a short \"Yeah\" or \"Hmm\", then the same grievance as a quiet summary (for example \"I know it is not your fault, sir. I just feel I have been paying for no reason.\"); no question, no demand, trails off",
              "Still frustrated but practical: asks what they can do now (\"So what can I do now?\")",
              "Quieter now, the worry under the frustration shows: asks what this means for them if they really need the cover (for example \"But what if I really need it?\")",
              "Calmer but still worried: asks one clarifying question about the detail of the rule (for example what exactly it includes, or from when it applies)",
              "Accepts what can be done, without being happy about it"]
    elif p == "P2b":
        # "Not in the document" variant (Priti, 2 Dec 2026): the hard follow-up is one the excerpt does not answer.
        ag = [G, ("A1", a1.capitalize()), ("B4", "Says the excerpt does not cover this ({answer_hint}), and checks understanding"), CL]
        cu = [ask_give, "Takes in the answer; asks the follow-up question: {followup}", "Reacts to the missing answer"]

    # Harder follow-up questions from the question bank (question_bank/<scenario>.json). The generator fills
    # {followup} with a bank question and {answer_hint} with the clause pointer; the answer type picks the plan:
    # yes -> P1 (agent A1), limit -> P3 (agent B1 or B3, set per question), not_stated -> P2b (agent B4).
    if sid in QB_SCENARIOS and p == "P1":
        ag[2] = ("A1", "Answers the follow-up from the excerpt ({answer_hint})" + chk)
        cu[1] = "Reacts to the answer; asks the follow-up question: {followup}"
    if sid in QB_SCENARIOS and p == "P7":
        ag[2] = ("A1", "Answers the follow-up from the excerpt ({answer_hint})" + chk)
        cu[1] = "Takes in the answer; asks the follow-up question: {followup}"
    if sid in QB_SCENARIOS and p == "P3":
        ag[2] = ("B1", "Answers the follow-up from the excerpt ({answer_hint})")
        cu[1] = "Relieved by the good news; then asks the follow-up question: {followup}"
    return lengthen(p, ag, cu)


def lengthen(p, ag, cu):
    """Back to an average of about 15 turns (Priti, 3 Dec 2026). Adds, around the core of each pattern:
    a separate policy-number exchange (A4), a clarifying question (one-twist patterns only), an
    understanding check (CHECK) with the customer's own summary, and an 'anything else' close.
    One-twist patterns = 15 turns; two-twist P3/P4 = 17 turns."""
    core_ag, core_cu = ag[1:-1], cu[:]
    last = core_ag[-1]
    core_ag[-1] = (last[0], last[1].replace(", and checks understanding", ""))
    core_cu[-1] = core_cu[-1].replace(" and confirms understanding", "")
    # Extra question-and-answer exchanges: the customer asks at the end of their turn, the assistant answers next.
    exch = []
    if p == "P5":
        # P5 already asks for the detail inside the empathy turn; it gets a second clarifying exchange instead.
        head_ag, head_cu = [], [core_cu[0]]
        exch.append(("asks the assistant to repeat the key figure or period slowly",
                     ("A1", "Repeats the key figure or period from the quoted clause slowly")))
    else:
        head_ag = [("A4", "Says it will check (after a question \"Let me check that for you\", never \"Sure\"; after a request \"Sure, I can help with that\") and asks for the last four digits of {id_name}, once")]
        head_cu = [core_cu[0].split("; in the same turn, ")[0], "Gives the last four digits of {id_name}"]
    if p == "P2b":
        exch.append(("asks whether anything else in the policy covers this point",
                     ("A3", "Says the quoted clauses do not cover it and suggests asking the insurer to confirm in writing, without guessing")))
    elif p not in ("P3", "P4", "P8"):
        exch.append(("asks what a term or figure in the answer means for their own case",
                     ("A1", "Explains that term or figure in plain words, staying with the quoted clause")))
    mid_ag = []
    for ask_txt, ans in exch:
        core_cu[-1] = core_cu[-1] + ", then " + ask_txt
        mid_ag.append(ans)
        core_cu.append("Takes in the explanation briefly (a short \"Okay, I see\"), with no question")
    # core_cu now ends with the last "takes in" turn; the questions ride on the turns before each answer.
    tail_ag = [("CHECK", "Asks briefly whether that answers the question (\"Does that answer your question?\", \"Does that help?\"); never \"Is that clear?\", never quizzes the customer about the policy"),
               ("A1", "Confirms the summary matches the quoted clauses, corrects anything missed, and asks if there is anything else"),
               ("CLOSE", "Thanks the customer and closes the call")]
    tail_cu = ["Says yes and confirms by summing up the main point in their own words, briefly (\"So just to confirm, ...\")", "Says that is all and thanks the assistant"]
    new_ag = [ag[0]] + head_ag + core_ag + mid_ag + tail_ag
    new_cu = head_cu + core_cu[1:] + tail_cu
    assert len(new_ag) == len(new_cu) + 1
    return new_ag, new_cu


def lengthen_path(p, path):
    """Customer emotions for the lengthened plan: the policy-number turn holds the opening emotion (A4: no
    change); the added clarifying, summary and thank-you turns hold the last emotion of the core path."""
    head = [path[0]] if p == "P5" else [path[0], path[0]]
    extra = 1 if p not in ("P3", "P4", "P8") else 0
    if p == "P5":
        extra += 1
    out = head + path[1:] + [path[-1]] * (extra + 2)
    if p == "P5":          # dashboard: after empathy the customer stays at the lower step for one more turn before settling
        out[2] = path[1]
    return out


# Emotion transition rules (8 Dec 2026, Priti: plateaus, slow descent, no jumps, for every emotion).
RANK = {"neutral": 0, "curious": 0, "happy": 0, "satisfied": 0, "relieved": 0,
        "confused": 1, "worried": 1, "disappointed": 1, "anxious": 2, "frustrated": 3, "angry": 4}
CALM_SET = {k for k, v in RANK.items() if v == 0}
ALLOWED = {                                            # direct moves; anything else needs a step in between
    "neutral": {"curious", "satisfied", "relieved", "happy", "confused", "worried", "disappointed"},
    "curious": {"neutral", "satisfied", "happy", "confused", "disappointed", "worried"},
    "happy": {"satisfied", "neutral", "relieved", "worried", "confused"},
    "satisfied": {"neutral", "happy", "curious", "worried", "confused"},
    "relieved": {"happy", "satisfied", "neutral", "worried", "confused"},
    "confused": {"neutral", "curious", "satisfied", "frustrated", "disappointed"},
    "worried": {"neutral", "relieved", "satisfied", "anxious", "frustrated", "confused", "disappointed"},
    "anxious": {"worried", "frustrated"},
    "frustrated": {"angry", "anxious"},              # 8 Dec 2026 (Priti): down only via anxious, then worried, in every pattern
    "angry": {"frustrated"},
    "disappointed": {"neutral"},
}
HELPFUL = {"A1", "A2", "A3", "A5", "A6"}
HOLD = {"A4", "A7", "CHECK", "GREET", "CLOSE"}
PEAK = {"angry"}                                       # a peak is not held; it steps down to frustrated


def _calming(a, b):
    return RANK[b] < RANK[a] or (a == "worried" and b == "disappointed")   # worried -> disappointed is the last step down (8 Dec 2026)


def _run(path, i):
    """how many customer turns in a row, ending at i-1, had the same emotion"""
    n, k = 0, i - 1
    while k >= 0 and path[k] == path[i - 1]:
        n, k = n + 1, k - 1
    return n


def _passing(path, i):
    """the emotion ending at i-1 is a step on the way down (confused after frustrated): it needs no plateau of its own"""
    k = i - 1
    while k >= 0 and path[k] == path[i - 1]:
        k -= 1
    if path[i - 1] in ("anxious", "worried") and "frustrated" in path[:i - 1]:
        return True                     # a step on the way down from frustration: one turn (option A)
    return path[i - 1] == "confused" and k >= 0 and path[k] == "frustrated"


NAMING = {"frustrated": "\"I understand your frustration, sir\"", "anxious": "\"I understand this is worrying, sir\"",
          "worried": "\"I understand your concern, sir\"", "disappointed": "\"I understand this is not what you hoped for, sir\"",
          "confused": "\"I understand this is confusing, sir\""}


def smooth(ag, cu, path, heated=False):
    """Insert the missing steps. Customer turn i answers agent turn ag[i]; an inserted exchange is one customer turn
    and the agent turn that follows it."""
    ag, cu, path = list(ag), list(cu), list(path)

    def insert(i, emotion, what, act, agent_what):
        cu.insert(i, what); path.insert(i, emotion); ag.insert(i + 1, (act, agent_what))

    i = 1
    while i < len(path):
        a, b = path[i - 1], path[i]
        if a != b:
            if _calming(a, b) and a not in PEAK and _run(path, i) < 2 and not _passing(path, i):
                insert(i, a, f"Still {a}, listening, not yet ready to move on", "A5",
                       "Acknowledges how the customer feels, briefly, and adds nothing new (opens by naming it: " + NAMING.get(a, NAMING["frustrated"]) + ")")
                continue
            # 8 Dec 2026 (Priti): frustration comes down through anxious, then worried, each held for two turns; the
            # louder, tense voice gives way to a quieter, higher worried one before it settles low (pitch and loudness carry it)
            if a == "frustrated" and _calming(a, b) and b != "anxious":
                insert(i, "anxious", "Quieter now, the worry under the frustration shows: asks what this means for them if they really need the cover", "A5",
                       "Acknowledges the worry (\"I understand this is worrying, sir\") and answers from the quoted clause, adding no new fact")
                continue
            if a == "anxious" and _calming(a, b) and b != "worried":
                insert(i, "worried", "Calmer but still worried: asks one clarifying question about the rule's details", "A1",
                       "Answers that clarifying question directly from the quoted clause: first what it means for the customer's own case (yes, no, or what it depends on, as the clause says), then one or two short plain sentences; adds no new fact")
                continue
            if not _calming(a, b) and b not in ALLOWED[a]:
                mid = "worried" if b == "anxious" else "confused"
                insert(i, mid, "Taken aback and unsure, asks what that means", ag[i][0],
                       "Says the same point again in plainer words, adding no new fact")
                continue
        i += 1
    return ag, cu, path


def check_paths(turns):
    """Fail the build on any move that skips a step, comes down without a plateau, or has the wrong act before it."""
    bad, by = [], {}
    for t in turns:
        by.setdefault(t["plan"], []).append(t)
    for pid, T in by.items():
        acts, path, act = [], [], None
        for t in sorted(T, key=lambda x: x["turn"]):
            if t["speaker"] == "Agent":
                act = t["act"]
            else:
                acts.append(act); path.append(t["tag"])
        if path[0] in ("frustrated", "angry"):
            bad.append(f"{pid}: the call opens {path[0]}")
        for i in range(1, len(path)):
            a, b, act = path[i - 1], path[i], acts[i]
            if a == b:
                continue
            why = None
            if b not in ALLOWED[a]:
                why = "skips a step"
            elif act in HOLD:
                why = f"{act} should hold"
            elif _calming(a, b) and act not in HELPFUL:
                why = "calms without a helpful act"
            elif not _calming(a, b) and RANK[b] > RANK[a] and act[:1] not in "BC":
                why = "rises without a trigger"
            elif _calming(a, b) and a not in PEAK and _run(path, i) < 2 and not _passing(path, i):
                why = "comes down without a plateau"
            if why:
                bad.append(f"{pid}: {a} -> {b} after {act}: {why}")
    assert not bad, "emotion paths break the transition rules:\n" + "\n".join(bad)

QB_SCENARIOS = {"S02", "S04"}
FOLLOWUP_TYPE = {"P1": "yes", "P3": "limit", "P2b": "not_stated", "P7": "yes"}
# Extra plan variants: (scenario, plan pattern key, pattern it counts under for the mix)
VARIANTS = [("S02", "P2b", "P2"), ("S04", "P2b", "P2")]

turns = []
plans = []
todo = [(s, p, p) for s in SCEN for p in s[4].split(",")]
todo += [(s, "P8", "P8") for s in SCEN if s[0] in P8_SCENARIOS]
todo += [(s, key, pat) for s in SCEN for (vs, key, pat) in VARIANTS if s[0] == vs]
for s, p, pattern in todo:
        sid = s[0]
        path = lengthen_path(shape(p, sid), PATHS[(sid, p)].split(","))
        ag, cu = skeleton(p, s)
        assert len(cu) == len(path), (sid, p, len(cu), len(path))
        if shape(p, sid) == "P5":            # S05: stays anxious while giving the details, worried for two turns, then relieved
            path[1:4] = ["anxious", "worried", "worried"]
        ag, cu, path = smooth(ag, cu, path, heated=shape(p, sid) == "P8")
        # 8 Dec 2026 (Priti: only escalations may run to about 25 turns): a non-escalation call over 20 turns drops
        # the "Is that clear?" / "So just to confirm" exchange; the assistant then only asks if there is anything else
        if shape(p, sid) != "P8" and len(ag) + len(cu) > 20:
            k = next(j for j, x in enumerate(ag) if x[0] == "CHECK")
            del ag[k], cu[k], path[k]
            ag[k] = ("A1", "Asks if there is anything else")
            cu[k - 1] = cu[k - 1].rstrip(".") + "; says it plainly, with no new question"
        pid = f"{sid}-{p}"
        fu_type = FOLLOWUP_TYPE.get(p) if sid in QB_SCENARIOS else None
        plans.append({"plan": pid, "scenario": sid, "pattern": pattern, "start": path[0], "end": path[-1], "followup": fu_type})
        p = pattern
        n = 0
        for i in range(len(ag)):
            n += 1
            act, txt = ag[i]
            turns.append({"plan": pid, "scenario": sid, "pattern": p, "turn": n, "speaker": "Agent", "act": act, "tag": AGENT_TAG[act], "what": txt})
            if i < len(cu):
                n += 1
                turns.append({"plan": pid, "scenario": sid, "pattern": p, "turn": n, "speaker": "Customer", "act": "", "tag": path[i], "what": cu[i]})

check_paths(turns)
scenarios = [{"id": s[0], "policy": s[1], "question": s[2], "answered_from": s[3], "patterns": s[4].replace(",", ", ")} for s in SCEN]

EMO = json.load(open(os.path.join(OUT, "emotions_spec.json")))
emotions = EMO

ACTS = [
 ("A1","Helpful","Clear answer from the policy","Down, toward neutral or satisfied; a further benefit lifts relieved to happy","confused to neutral; curious to satisfied; relieved to happy"),
 ("A2","Helpful","Good news","Down one or two steps; good news beyond what was expected gives happy","worried to relieved; anxious to relieved; curious to happy"),
 ("A3","Helpful","Steps or next action","Down one step","anxious to worried; worried to relieved"),
 ("A4","Helpful","Asks for a needed detail, once","No change","holds"),
 ("A5","Helpful","Empathy or acknowledgement","Lowers high arousal one step; does not resolve alone","angry to frustrated; frustrated to worried or disappointed; anxious to worried"),
 ("A6","Helpful","Restates the concern","Lowers high arousal one step","angry to frustrated; frustrated to disappointed"),
 ("A7","Helpful","Apology alone","No change on its own; the customer comes down only with the correct answer (A1 or A3) that follows","holds"),
 ("B1","Unwelcome","Limit, exclusion, waiting period","Up one step; repeated to a customer who is already frustrated, gives angry","neutral to anxious; satisfied to disappointed; worried to anxious; relieved to worried or anxious; frustrated to angry"),
 ("B2","Unwelcome","Cannot promise","Up","confused to disappointed; worried to frustrated"),
 ("B3","Unwelcome","Deduction or charge","Up; can reverse relief","relieved to frustrated; neutral to frustrated; frustrated to angry"),
 ("B4","Unwelcome","Not in the document","Up slightly","curious to confused; neutral to disappointed"),
 ("C1","Agent mistake","Misunderstands the question","Up; after a first mistake gives frustrated","neutral to confused; confused to frustrated"),
 ("C2","Agent mistake","Asks again for a detail already given","Up","neutral to confused; curious to confused"),
 ("C3","Agent mistake","Jargon not explained","Up","neutral to confused"),
 ("C4","Agent mistake","Long lookup","Up","worried to anxious; confused to frustrated"),
]
acts = [{"code": a[0], "group": a[1], "act": a[2], "effect": a[3], "typical_move": a[4], "agent_tag": AGENT_TAG[a[0]]} for a in ACTS]

patterns = [
 {"id":"P1","name":"Steady resolve","shape":"Starts negative or curious, eases with answers","ends":"Satisfied or relieved","share_pct":22},
 {"id":"P2","name":"Bad-news drop","shape":"Fine until an unwelcome fact, partly recovers","ends":"Worried, disappointed or neutral","share_pct":13},
 {"id":"P3","name":"Rebound","shape":"Relieved, then a second fact undoes it, then settles","ends":"Neutral","share_pct":12},
 {"id":"P4","name":"Agent-caused agitation","shape":"Agent mistakes push the customer up, then the agent recovers","ends":"Neutral or satisfied","share_pct":8},
 {"id":"P5","name":"Calm-down","shape":"Starts anxious or upset; holds, then comes down step by step","ends":"Satisfied or neutral","share_pct":13},
 {"id":"P6","name":"Honest no","shape":"The answer stays unwelcome; polite close without false promise","ends":"Disappointed or neutral","share_pct":10},
 {"id":"P7","name":"Plain enquiry","shape":"Asks, gets clear answers, no twist","ends":"Satisfied or neutral","share_pct":12},
 {"id":"P8","name":"Escalation","shape":"Unwelcome fact, a repair question, polite insistence, one controlled angry turn, specific acknowledgement, a venting plateau, then what can be done (7 Dec 2026; arc rebuilt 8 Dec 2026 from the complaint-language research)","ends":"Disappointed or neutral","share_pct":10},
]

numbers = [
 {"type":"Mobile number","written":"98450 12345","spoken":"nine eight four five zero, one two three four five","rule":"Digit by digit in words, two groups of five; zero always 'zero'"},
 {"type":"Repeated digits","written":"98455 00012","spoken":"nine eight four five five, zero zero zero one two","rule":"Each digit in words; no 'double' or 'triple'"},
 {"type":"Policy number","written":"PA-2026-004781","spoken":"four seven eight one","rule":"Agent asks for the last four digits of the policy number, health card number or customer ID; the customer says just the four digits"},
 {"type":"Amount","written":"Rs 2,50,000","spoken":"two lakh fifty thousand rupees","rule":"Indian system: thousand, lakh, crore"},
 {"type":"Large amount","written":"Rs 1,00,00,000","spoken":"one crore rupees","rule":"Indian system"},
 {"type":"Percentage","written":"8.5%","spoken":"eight point five percent","rule":"'point' for decimals"},
 {"type":"Date","written":"15/03/2027","spoken":"fifteenth March, twenty twenty-seven","rule":"Day, then month"},
 {"type":"Duration","written":"30 days, 48 hrs","spoken":"thirty days, forty-eight hours","rule":"Units in full"},
 {"type":"Age","written":"65 yrs","spoken":"sixty-five years","rule":"Units in full"},
 {"type":"Clause","written":"Sec. 4.2","spoken":"section four point two","rule":"As printed in the policy"},
]

voices = [
 {"role":"Agent","persona":"Female 28-40 or male 30-45","attributes":"Calm, clear, medium pace, steady pitch, no background noise, Indian English","rule":"Same voice in every dialogue; agent tags only"},
 {"role":"Customer","persona":"Young professional, 25-35, metro city","attributes":"Indian English, faster pace allowed","rule":"Any voice except the agent's"},
 {"role":"Customer","persona":"Middle-aged policyholder, 40-55","attributes":"Indian English, medium pace","rule":"S03, S05, S08, S11"},
 {"role":"Customer","persona":"Senior citizen, 60-75","attributes":"Indian English, slower pace","rule":"S02, S04, S10"},
 {"role":"Customer","persona":"Family member calling for someone, 25-45","attributes":"Indian English","rule":"S05"},
]

decisions = [
 {"item":"Emotion set: 10 customer tags + 3 agent tags (suspicious dropped; impatient folded into frustrated; distressed folded into anxious)","status":"Decided","depends_on":"Priti"},
 {"item":"Separate 'angry' tag above frustrated","status":"Decided 7 Dec 2026: added (frustrated = irritation, angry = hot anger)","depends_on":"Priti"},
 {"item":"Pattern mix across the 110k dialogues (shares as in the Patterns tab)","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Policies: clauses come only from the policy corpus on Hugging Face","status":"Decided","depends_on":"Priti"},
 {"item":"Phone numbers in words, digit by digit","status":"Decided","depends_on":"-"},
 {"item":"Voices: Indian English only, no finer accent level","status":"Decided","depends_on":"-"},
 {"item":"Emotion paths: no call opens frustrated or angry; no jumps; an emotion holds for two customer turns before it comes down (anger is a single peak); heated calls run anxious, frustrated, angry, frustrated, frustrated, confused, then neutral or disappointed; checked at build time","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Angry and frustrated acoustics toned down: angry +2 to +4 dB, frustrated +1 to +2 dB","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Backchannels never overlap speech: only in the gap after a complete phrase, starting exactly where it ends; the speaker waits for them to finish. Frequency led by the customer's emotion (about 3-4 per call, none when angry); never repeated words; no 'Okay' during the lookup silence. The agent is no longer held to 15 words between sounds","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Interruptions are emotion led: the customer cuts in where the pattern plans it (P3, P4, P8) and at most once more when angry or frustrated; the assistant never cuts in","status":"Decided 7 Dec 2026","depends_on":"Priti"},
 {"item":"TTS tags: Fish Audio S3 named tags, one main tag per emotion and a bridge tag where the emotion changes (TTS tags tab)","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"When the customer is frustrated or angry, the agent's empathetic opening names it: \"I understand your frustration, sir\" (not just \"I understand\"). The customer never announces their own feeling","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Relief may sit marginally above neutral but is never surprise: no pitch jump at the start, no \"Wow\" or \"Really?\"","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Moves into relieved open with Fish's [sighing] and a written exhale (\"Haah,\"), then [relieved], instead of [hopeful], which has no acoustic study; relief is recognised best from a sigh (Kamiloglu et al. 2020, 2021). To be checked by ear on a few Fish S3 samples","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"[surprised] is not used as a bridge (highest-pitched emotion, often heard as happy, Pell et al. 2009); relieved to worried, neutral to worried, neutral to confused, curious and neutral to disappointed open with [uncertain]","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Disappointed deepened to the resignation values measured in real service calls (Laukka et al. 2011): -2 to -2.5 st, F0 range -20 to -25%, -3 to -4 dB, rate -20 to -25%, so the [resigned] bridge sits between frustrated or confused and disappointed","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Heated arc (P8 and the heated P5 of S03, S11, S12) rebuilt from the complaint-language research: repair question, polite insistence (\"But\" + the same fact), one controlled angry turn (the fact a third time + a rhetorical question), specific acknowledgement (\"I understand your frustration, sir, especially since you have paid every year\"), a venting plateau (\"I just feel I have been paying for no reason\"), a second acknowledgement, then what can be done; 23 turns","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Repeat the fact, not the adjective: customer turns never use \"absurd\", \"unacceptable\", \"ridiculous\", \"I demand\" and similar (checked in code); \"sir\"/\"ma'am\" kept through the angry turn","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"A polite request for a senior only in P8 (the escalated scripts), in the angry turn; the assistant acknowledges it without promising a callback or any process","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Frustrated and angry separated acoustically (frustration-vs-anger research): frustrated is slower (-5 to -10%), range not wider, creaky, never tense; angry is tense, range +15 to +20%, +3 to +4 dB, rate 0 to +10%; upset bridge slightly slower, not tense. Fish cues: frustrated [irritated, controlled], angry [angry, controlled]; never furious or shouting","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Backchannels start immediately after the offset of a complete phrase (after it, not at it; no set gap in ms) and the speaker goes on immediately after them, and come about once per 10-20 s of explanation, unevenly; assembly measures gaps from voiced frames","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"Frustration comes down only through anxious, then worried,, in every pattern (P4 included): frustrated -> anxious -> worried -> disappointed or neutral; loudness falls at each step. Heated calls 29 turns, P4 25, S11-P3 31","status":"Decided 8 Dec 2026","depends_on":"Priti"},
 {"item":"The assistant's acknowledgements vary within a call (\"I hear you\", \"I can see why this is frustrating\", \"That's a real worry, I know\", \"Anyone would feel the same\" ...): no wording twice in one call and \"I understand\" at most once; set per call in the scripts and checked in the dialogues","status":"Decided 9 Dec 2026","depends_on":"Priti"},
 {"item":"Is gpt-oss-120b writing the dialogues as well as expected? (compared on 10 scripts with hand-written ones)","status":"Open","depends_on":"Priti"},
]

turntaking = [
 {"behaviour":"Customer backchannel","where":"Only in the gap after a complete phrase of the agent's answer, never over speech, never mid-sentence; as often as the customer's mood makes them murmur: about one per 10-20 s of agent explanation (one per 25-50 words), unevenly spaced, so a 15-word answer gets one about a third to half of the time; the mood only caps it: at most 2 when worried, calm or confused (3 over 60 words), 1 when frustrated or disappointed, none when angry. A quiet listener (disappointed, worried, anxious, confused) is never louder than usual, never during short turns or the lookup silence. About 2-3 per call","form":"One word in the customer's mood, never repeated: calm 'mm-hmm', 'okay', 'right', 'I see'; worried 'hmm', 'oh', 'okay'; frustrated 'hmm', 'yes', 'right'; disappointed 'hmm', 'oh'. About one in five repeats the figure just said","timing":"No set time: starts immediately after the offset of the phrase (after it, never at it); the speaker goes on immediately after the backchannel ends. Assembly: VAD-trim each TTS clip so offsets are voiced ends, not file ends (8 Dec 2026)"},
 {"behaviour":"Assistant backchannel","where":"S05, S06, S11 only, in the gap after a complete phrase while the customer explains the problem","form":"'mm-hmm', 'yes', 'okay', 'right', 'I see'","timing":"As above"},
 {"behaviour":"Customer cuts in (planned)","where":"P3: as the second fact lands; P4: to point out the agent's mistake; P8: pushing back, then angry","form":"Opener by emotion: angry 'Wait,', 'Hold on,'; frustrated 'Sorry, but', 'One second,'; worried 'Oh, so', 'Wait, so'. The agent's turn stops a few words into a new sentence, after the main point is out","timing":"Overlap 350-450 ms (Behavior-SD 2025)"},
 {"behaviour":"Customer cuts in (extra)","where":"At most once per call, only when the customer is angry (90%) or frustrated (75%) after an agent answer; never in the last five turns, while giving ID digits, summing up or thanking","form":"As above","timing":"As above"},
 {"behaviour":"Assistant after a cut-in","where":"The next agent turn","form":"Lets the customer finish, answers what they said, does not restart the unfinished sentence","timing":"Normal gap"},
 {"behaviour":"Assistant cuts in","where":"Never","form":"-","timing":"-"},
 {"behaviour":"Gap between turns","where":"Any","form":"-","timing":"100-300 ms (Stivers et al. 2009; Heldner and Edlund 2010); longer before an empathetic answer"},
 {"behaviour":"Lookup silence","where":"First answer after the ID digits","form":"'Give me a minute, let me check' - silence - 'Okay, I have your policy here' (no 'Okay' from the customer inside the agent's turn, 8 Dec 2026)","timing":"2-4 s; in about one call in eight 5.5-7 s, drawing 'Hello? Are you still there?'; a second lookup after a wrong ID 1.25-2 s"},
]

# ---------------------------------------------------------------- TTS tags (8 Dec 2026, Priti): Fish Audio S3
# How our emotions reach the TTS. Kept as a process so another TTS can be mapped the same way later.
tts_process = [
 {"step":"1. List the TTS's own tags","detail":"Take the named emotion, tone and sound tags from the TTS documentation, with their syntax and placement rules. Fish Audio S3: square brackets, one emotion per sentence, at the start of the sentence; free text is accepted, but named tags are used so the voice follows them reliably (docs.fish.audio, Emotions and S3 Pro pages)."},
 {"step":"2. One main tag per emotion","detail":"For each of our emotions pick the TTS tag with the same meaning and arousal. If the TTS has none, use the nearest one and let the wording carry the rest (for example reassuring and neutral both use [calm]). Never pick a stronger step than our acoustics allow (angry is [angry, controlled] and frustrated is [irritated, controlled], never [furious] or [shouting])."},
 {"step":"3. Count the real emotion changes","detail":"Count every customer emotion change in the built plans (the 110k): which emotion follows which, and how often. Only changes that actually occur need a bridge."},
 {"step":"4. A bridge tag for each change","detail":"For each change pick a TTS tag that sits between the two emotions in pitch, loudness and rate. It opens the first turn in the new emotion and the main tag follows in the next sentence; later turns keep the main tag (the plateau). Small moves between neighbouring calm or positive states get no bridge."},
 {"step":"5. Acoustic rows for new tags","detail":"Every bridge tag gets a row in Emotions and acoustics from a short literature survey (8 Dec 2026), so a generated turn can be checked against it like any other emotion."},
 {"step":"6. Check","detail":"The dialogue check accepts only the planned tags, so no other tag reaches the TTS. When moving to another TTS, redo steps 1, 2 and 4 with its tags; steps 3 and 5 stay."},
]
tts_main = [
 {"emotion":"calm (agent)","tag":"[calm]","note":"Every plain agent turn"},
 {"emotion":"reassuring (agent)","tag":"[calm]","note":"Fish has no softer calm; the slower, softer delivery comes from the wording"},
 {"emotion":"empathetic (agent)","tag":"[empathetic] then [calm]","note":"Acknowledgement (A5, A6) and unwelcome facts (B acts): a short empathetic opening, then the answer in [calm]"},
 {"emotion":"neutral","tag":"[calm]","note":""},
 {"emotion":"curious","tag":"[curious]","note":""},
 {"emotion":"happy","tag":"[happy]","note":"Fish's middle step of happiness (satisfied, happy, delighted)"},
 {"emotion":"satisfied","tag":"[satisfied]","note":"Fish's mild step of happiness"},
 {"emotion":"relieved","tag":"[relieved]","note":"In Fish's examples, not its tag table; S3 accepts it as free text. Entered with [sighing] Haah, (relief is recognised best from a sigh); close to calm, never surprised"},
 {"emotion":"confused","tag":"[confused]","note":""},
 {"emotion":"worried","tag":"[worried]","note":""},
 {"emotion":"anxious","tag":"[anxious]","note":""},
 {"emotion":"frustrated","tag":"[irritated, controlled]","note":"Free-text cue (8 Dec 2026, research): plain [frustrated] was voiced like anger; frustration is measured, slower, not tense"},
 {"emotion":"angry","tag":"[angry, controlled]","note":"One peak turn, controlled (8 Dec 2026, research); never [furious], [shouting], [screaming] or \"extremely angry\""},
 {"emotion":"disappointed","tag":"[disappointed]","note":"Fish's mild step of sadness (disappointed, sad, depressed)"},
]
tts_bridges = [
 {"change":"frustrated to confused","calls":29333,"tags":"[doubtful] then [confused]"},
 {"change":"worried to relieved","calls":29156,"tags":"[sighing] Haah, ... then [relieved]"},
 {"change":"anxious to frustrated","calls":20533,"tags":"[upset] then [irritated, controlled]"},
 {"change":"frustrated to angry","calls":20533,"tags":"[irritated, controlled] then [angry, controlled]: anger builds inside the turn"},
 {"change":"angry to frustrated","calls":20533,"tags":"[upset] then [irritated, controlled]: voice coming down after empathy"},
 {"change":"confused to neutral","calls":18333,"tags":"[uncertain] then [calm]"},
 {"change":"confused to frustrated","calls":16940,"tags":"[upset] then [irritated, controlled]"},
 {"change":"anxious to worried","calls":16658,"tags":"[nervous] then [worried]"},
 {"change":"confused to disappointed","calls":14575,"tags":"[resigned] then [disappointed]"},
 {"change":"worried to neutral","calls":13739,"tags":"[relaxed] then [calm]"},
 {"change":"frustrated to disappointed","calls":13640,"tags":"[resigned] then [disappointed], after the two-turn frustration plateau"},
 {"change":"worried to anxious","calls":11891,"tags":"[scared] then [anxious]"},
 {"change":"neutral to confused","calls":10780,"tags":"[uncertain] then [confused] (after a mistake or a repeated question)"},
 {"change":"relieved to worried","calls":10560,"tags":"[uncertain] then [worried] (a second, unwelcome fact)"},
 {"change":"relieved to happy","calls":10372,"tags":"[delighted] then [happy]"},
 {"change":"neutral to curious","calls":8250,"tags":"[curious] only (small move)"},
 {"change":"worried to frustrated","calls":5500,"tags":"[upset] then [irritated, controlled]"},
 {"change":"curious to neutral","calls":4950,"tags":"[calm] only (small move)"},
 {"change":"curious to satisfied","calls":4950,"tags":"[satisfied] only (small move)"},
 {"change":"curious to disappointed","calls":3575,"tags":"[uncertain] then [disappointed]"},
 {"change":"worried to satisfied","calls":3457,"tags":"[relaxed] then [satisfied]"},
 {"change":"curious to happy","calls":3457,"tags":"[delighted] then [happy]"},
 {"change":"happy to satisfied","calls":3457,"tags":"[satisfied] only (small move)"},
 {"change":"confused to satisfied","calls":3457,"tags":"[relaxed] then [satisfied]"},
 {"change":"neutral to disappointed","calls":3179,"tags":"[uncertain] then [disappointed]"},
 {"change":"neutral to relieved","calls":2640,"tags":"[sighing] Haah, ... then [relieved]"},
 {"change":"relieved to confused","calls":2640,"tags":"[uncertain] then [confused]"},
 {"change":"disappointed to neutral","calls":2640,"tags":"[resigned] then [calm]"},
 {"change":"neutral to worried","calls":2184,"tags":"[uncertain] then [worried]"},
 {"change":"curious to confused","calls":1760,"tags":"[uncertain] then [confused]"},
 {"change":"neutral to satisfied","calls":1650,"tags":"[satisfied] only (small move)"},
]

for name, data in [("scenarios", scenarios), ("emotions", emotions), ("acts", acts), ("patterns", patterns), ("plans", plans),
                   ("turns", turns), ("numbers", numbers), ("voices", voices), ("decisions", decisions), ("turntaking", turntaking),
                   ("tts_process", tts_process), ("tts_main", tts_main), ("tts_bridges", tts_bridges)]:
    json.dump(data, open(os.path.join(OUT, name + ".json"), "w"), ensure_ascii=False, indent=0)
# the dashboard (BFSI Dialogue Mapping): the template with this data filled in
D = {"scenarios": scenarios, "emotions": emotions, "acts": acts, "patterns": patterns, "plans": plans, "turns": turns,
     "numbers": numbers, "voices": voices, "decisions": decisions, "turntaking": turntaking,
     "tts_process": tts_process, "tts_main": tts_main, "tts_bridges": tts_bridges}
tpl = open(os.path.join(OUT, "standalone_template.html"), encoding="utf-8").read()
open(os.path.join(OUT, "BFSI Dialogue Mapping.html"), "w", encoding="utf-8").write(
    tpl.replace("__DATA__", json.dumps(D, ensure_ascii=False).replace("</", "<\\/")))
print(len(plans), "plans,", len(turns), "turns")
