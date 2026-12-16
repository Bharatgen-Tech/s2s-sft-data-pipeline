# S02 pilot: harder follow-up questions (draft for review, 2 Dec 2026)

Scenario S02, "How much will you pay if I am hospitalised?". Each question below is something a customer would
actually ask after the first answer. The customer wording is an example; the dialogue LLM rephrases it.
Every answer cell names the clause and page it comes from (converted wording, rag/policies_md). Nothing is
answered from memory or from fact cards. Clause text still has to be checked against the PDF page.

Answer types: **Yes** = covered / works in the customer's favour; **Limit** = covered with a cap, deduction or
cost share; **Not stated** = the wording does not address it.

Policies: ICICI = ICICI Lombard Arogya Sanjeevani; NIA = National Insurance National Mediclaim;
NEW = New India Mediclaim; IFFCO = IFFCO-Tokio Family Health Protector; NIVA = Niva Bupa ReAssure 2.0;
HDFC = HDFC ERGO my:Optima Secure.

## Questions

| # | Customer asks (example) | Clauses combined |
|---|---|---|
| Q1 | "What if the doctor discharges me a day earlier than planned? Do I get anything back for the days I didn't use?" | Room rent per day + hospitalisation definition |
| Q2 | "If I'm admitted in the morning and sent home the same night, does that count?" | Hospitalisation = minimum 24 consecutive hours, except listed procedures |
| Q3 | "If I take a private room that costs more than my limit, I just pay the difference, right?" | Room rent limit + proportionate deduction on other expenses |
| Q4 | "Does that room limit also cut my surgeon's fee and operation theatre charges?" | Associated medical expenses |
| Q5 | "If I need two days in ICU, does that come out of the same room limit?" | Separate ICU limit |
| Q6 | "What if the hospital charges the same for every room type? Does the cut still apply?" | Exception for hospitals without differential billing |
| Q7 | "Is there a total cap on room charges for one illness, even if I stay longer?" | Per-illness room-charges cap |
| Q8 | "Even if everything is within the limits, do I have to pay part of the bill myself?" | Co-payment |
| Q9 | "Does it matter which city the hospital is in?" | City-based room rent limits |
| Q10 | "If I choose a shared room to save money, do I get anything for that?" | Shared accommodation benefit |

## Answers per policy

| # | ICICI | NIA | NEW | IFFCO | NIVA | HDFC |
|---|---|---|---|---|---|---|
| Q1 | Not stated. Pays room rent per day up to 2% of SI, max Rs 5,000 (p3); nothing on unused days | Not stated (3.1, p5) | Not stated (3.1(a), p10) | Not stated (1, p13) | Not stated | Not stated (1.1.a, p11) |
| Q2 | Limit: 3.21 min 24 consecutive hours, except specified procedures (p2) | Limit: 2.21 same rule (p3) | Limit: 2.18, procedures in Annexure I (p4) | Limit: 18, same rule (p4) | Limit: 2.1.17 (p3) | Limit: Def. 19 (p5) |
| Q3 | Limit: all other hospital expenses except medicines cut in the same proportion (p3, point 2) | Not stated (no proportionate clause found) | Limit: 3.2 proportionate deduction on associated medical expenses (p10) | Limit: associated expenses restricted; proportion not below 40% of claim (p14) | Limit: higher room than eligible category in Schedule, pro-rated Associated Medical Expenses (claims section d, p25) | Limit: only if the room exceeds the category in the Schedule; default "At Actuals" (p11, p12) |
| Q4 | Limit: yes, "all other expenses ... except cost of medicines" (p3) | Not stated | Limit: 3.1(c) and 3.2, surgeon, anaesthetist, OT (p10) | Limit: items 2 and 3, except pharmacy, consumables, implants, diagnostics (p14) | Limit: room rent, nursing, practitioners' fees, OT charges (p25) | Limit: Def. 5 lists consultation, OT, anaesthesia, blood, oxygen (p8) |
| Q5 | Limit: separate ICU limit, 5% of SI, max Rs 10,000/day (p3) | Limit: ICU 2% of SI, max Rs 20,000/day (p5) | Limit: ICU 2% of SI/day, 3.1(b) (p10) | Yes: deduction "shall also not apply for ICU charges" (p14); ICU cap by city (p13) | Yes: ICU "always paid up to Base Sum Insured" (4.21, p14) | Yes: ICU "At Actuals" unless Schedule says otherwise (p11) |
| Q6 | Not stated | Not stated | Yes: deduction not applied for such hospitals (p10) | Yes: deduction not applied (p14) | Not stated | Yes: condition not applicable (p12) |
| Q7 | Not stated | Limit: room charges max 25% of SI for any one illness (p5, p17) | Not stated | Not stated | Not stated | Not stated |
| Q8 | Limit: 5% co-payment on every claim (9.3, p6-7) | Limit only if chosen: optional 20% co-pay (6.17.7, p15) | Limit only if chosen: voluntary 20% co-pay (3.16, p13) | Limit only if chosen: 10, 20 or 25% per Schedule (p30) | Limit only if chosen: 4.19 (p14) | Not stated in the base cover |
| Q9 | Not stated | Not stated | Not stated | Limit: class "A" cities 1.50% of SI/day, other cities 1.25%, below Rs 7 lakh SI (p13) | Not stated | Not stated |
| Q10 | Not stated | Not stated | Not stated | Not stated | Yes: Shared Accommodation Cash per 24 hours (p12) | Not stated |

## Where the questions go in the plans

The follow-up must suit the plan's emotion path, so the answer type decides the plan:

| Answer type | Plan | Why |
|---|---|---|
| Yes | S02-P1: customer's follow-up after the good news; agent answers A1; customer becomes happy | Favourable answer keeps the arc going down |
| Limit | S02-P3: customer, relieved, asks the follow-up; agent answers B1 or B3; customer becomes anxious | The cap is the "second fact" of the rebound |
| Not stated | None of the S02 plans has a "not in the document" act (B4) | See question 2 below |

So each (question, policy) pair goes only where its answer fits. For example Q5 with NIVA fits P1, and Q5 with ICICI fits P3.
