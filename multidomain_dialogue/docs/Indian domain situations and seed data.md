# Twelve domains yield 1,013 seedable Indian situations

The notes behind this report hold **1,013 situation rows across the 12 domains**. Each row is a sub-situation with a conversation type, the speakers, an emotion arc, a user group, a frequency signal and a source. About **two-thirds (673 rows, 66%) are ordinary conversations**: advice, planning, teaching, debate, storytelling, negotiation, gossip or info queries between family, friends, neighbours, colleagues and tradespeople. The rest are service, complaint or emergency calls. The weakness is evidence. Only **202 rows (20%) carry a sourced frequency or rank signal**. Another 40 rest on a cited fact but no share. **771 rows (76%) are design rows**: realistic but uncounted. Measured demand exists in a few places. The **Kisan Call Centre log**, analysed afresh on 1M rows, puts weather at 34.2% and plant protection at 20.0%, and shows scheme queries doubling to 22.6% since 2022. The **National Consumer Helpline's split of 5,11,198 e-commerce complaints in 2025** has non-delivery at 15.6% and wrong product at 14.8%. **eSanjeevani's teleconsults** are led by cold, fever and headache, and 70% of users are women. **I4C cyber-fraud counts** show 2.28 lakh stock-trading scam complaints in nine months. LocalCircles' 79k-response survey covers food-delivery problems. News, household life, food talk and fan talk have no frequency data at all. For seed text, only four sources are both real Indian text and cleared for commercial derivatives: the **KCC log (GODL-India)**, **IndicVoices (CC BY 4.0)**, a **CC BY 4.0 corpus of complaint tweets to Indian government accounts**, and **AirSewa data (OGL-India)**. Everything else is synthetic, exam-style, non-commercial or of unknown licence. Topics move on three clocks: administrative deadlines (ITR on 31 July, Life Certificate in November, admissions in June–July), weather (heat in April–June, vector-borne disease peaking in October, smog in November–January), and the September–November festival cluster. In that cluster, measured spikes include about 6 in 10 Diwali e-commerce buyers hitting return problems and a 50% rise in RailMadad cleanliness complaints.

## One row in five carries a measured signal

The inventory is wide enough to stop dialogues repeating. The problem is calibration. The table below counts, per domain, how many rows have a sourced share or rank ("signal"), how many cite a real fact without a share ("anchor only"), and how many are design rows. "Conversational" counts rows whose type is not service, complaint, emergency, urgent or fraud. It is a strict count, so it runs lower than the notes' own estimates for some domains. Healthcare, legal and the three regulated consumer domains also depend on an earlier evidence base: CPGRAMS grievance shares ([CPGRAMS Dec 2024](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/jan/doc2025131492301.pdf)), LocalCircles telecom shares ([LocalCircles](https://www.localcircles.com/a/press/page/mobile-services-consumer-experience)), DGCA monthly air complaints ([DGCA Oct 2025](https://files.tijorifinance.com/india/company/210/633/DGCA-OCT25.pdf)) and NALSA's Lok Adalat category list ([NALSA snapshot](https://cdnbbsr.s3waas.gov.in/s32e45f93088c7db59767efef516b306aa/uploads/2025/04/202504081609425284.pdf)). In the tables, "prior" points to that evidence base.

| domain | rows | sourced signal | anchor only | design | conversational rows | best frequency source |
|---|---|---|---|---|---|---|
| Healthcare | 90 | 25 | 0 | 65 | 57 (63%) | eSanjeevani diagnosis counts; Tele-MANAS |
| Travel & hospitality | 86 | 15 | 4 | 67 | 36 (42%) | DGCA categories; RailMadad heads; AirSewa volumes |
| Retail & e-commerce | 80 | 16 | 15 | 49 | 31 (39%) | NCH 2025 e-commerce sub-categories |
| Telecom | 74 | 13 | 5 | 56 | 30 (41%) | LocalCircles 2025; Chakshu and CEIR counts |
| Education | 72 | 7 | 4 | 61 | 49 (68%) | Anti-ragging helpline ratio; RTE allotment data |
| Government services | 90 | 15 | 0 | 75 | 28 (31%) | CPGRAMS in-department shares |
| Legal | 95 | 19 | 0 | 76 | 61 (64%) | NALSA 2023-24; I4C cyber-fraud counts |
| Agriculture | 78 | 61 | 0 | 17 | 61 (78%) | KCC 1M-row analysis |
| News & current affairs | 70 | 0 | 10 | 60 | 67 (96%) | none (Reuters DNR gives platforms only) |
| Daily life & household | 96 | 10 | 2 | 84 | 82 (85%) | 2026 LPG rules; LocalCircles domestic-help poll |
| Food & cooking | 92 | 8 | 0 | 84 | 86 (93%) | LocalCircles food-delivery survey; FSSAI counts |
| Entertainment & sports | 90 | 13 | 0 | 77 | 85 (94%) | FICCI-EY 2026 market sizes |
| **Total** | **1,013** | **202** | **40** | **771** | **673 (66%)** | |

**How to read the tables.** Each domain table has the columns `sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source`. Each `sub_situation` starts with a stable row ID (HC01, GV01 and so on) for joins and dedup. In `share_or_signal`, a plain value is the sourced share, rank or count. `anchor only, no share` means the situation rests on a cited fact with no frequency. **`DESIGN` marks a row with no measured frequency.** `DESIGN (cue: …)` keeps the seasonal or category cue the notes gave, which is still not a measured share. For the daily-life, food and entertainment tables, the notes' season tag is appended as `season=…`. Emotion arcs use `->`. Source keys are explained above each table, and `design` in the source column means no source. A few rows in the notes ran several arcs together (for example `hopeful->angry->escalating`); these are kept as they were. Every row in the notes is included.

**What 2,000 hours implies.** If a dialogue averages about 4 minutes (an assumption, not a sourced figure), 2,000 hours is about 30,000 dialogues per domain, or roughly 310–430 per situation row. Each row therefore needs to be crossed with persona, region, season, outcome and code-mix band, rather than repeated. Two measured facts also bear on length. eSanjeevani teleconsults average **about 1 minute 15 seconds** ([PMC12558045](https://pmc.ncbi.nlm.nih.gov/articles/PMC12558045)), so real service exchanges are often much shorter than a friends' conversation about the same topic. And the anti-ragging helpline's **~300 general enquiries a day against 3–4 serious complaints** ([FPJ](https://www.freepressjournal.in/education/fpj-exclusive-45-rise-in-ragging-cases-in-202324-ugc-pledges-safe-learning-environment)) shows how far routine queries outnumber distress calls, even on a distress helpline.

## Situation inventories for the twelve domains

### Healthcare: colds and fevers dominate, and women make 70% of teleconsults

Indian teleconsultation demand is mostly minor acute illness. eSanjeevani's OPD service, from April 2020 to September 2023, ranks **common cold (1,268,185), fever (1,060,580) and headache (653,923)** first, followed by backache, abdominal pain, myalgia, gastritis, vomiting, joint pain and toothache. In the 2023 health-and-wellness-centre data, **diabetes (~0.33M) and hypertension (~0.27M) entered the top ten**, which signals a chronic-care tail. Users skew female, **rising from 57.6% to 70.1%**, and **25–45-year-olds rose to 62.2%**. Children and over-60s are under-represented. The platform has logged over 163M consultations ([PMC12558045](https://pmc.ncbi.nlm.nih.gov/articles/PMC12558045)). Treat the exact counts as approximate and the ranks as firm, because the counts were partly reconstructed during extraction. Only about 56% of rural South Indian respondents were willing to use eSanjeevani, mainly because they did not know it, which supports "how does this work" family conversations ([PMC10795884](https://pmc.ncbi.nlm.nih.gov/articles/PMC10795884)). Mental health is a small share of general helplines: **1.8% of Karnataka 104's 2.3 crore calls** ([inkl/The Hindu](https://www.inkl.com/news/karnataka-s-health-helpline-averted-2-062-suicides-in-eight-years)). National Tele-MANAS press reports give 18–45-year-olds at about 72–74% of callers and suicide-related calls under 3%. Their complaint shares conflict: one report has sleep and sadness at 14% each, another has sadness 28.8%, sleep 27.6% and anxiety 20.4% ([Deccan Herald](https://www.deccanherald.com/amp/story/india%2Fdisturbed-sleep-mood-top-list-of-complaints-on-indias-mental-health-helpline-3228979); [Tribune](https://tribuneindia.com/news/sleep-disorder-stress-major-concerns-in-18-45-age-group)). Telangana reverses the national gender pattern, with two-thirds of callers women ([South First](https://thesouthfirst.com/health/two-out-of-three-mental-health-calls-in-telangana-come-from-women/)). PM-JAY queries go to 14555, and ABHA queries to a separate line, 14477 ([Lok Sabha AU3184](https://eparlib.sansad.in/bitstream/123456789/2980490/1/AU3184_Tos7cC.pdf)). The only PM-JAY grievance shares come from Gujarat: **~33% card issues, ~20% money demanded despite the card** ([APU Working Paper 26](http://publications.azimpremjiuniversity.edu.in/5872/1/Trivedi%20M%20and%20Chaudhary%20Y.%202024.%20%20APU%20Working%20Paper%20Series%2026.pdf)). Dengue had **about 2,33,519 cases and 297 deaths in 2024** and usually peaks in October ([PIB](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2167013); [ThePrint](https://theprint.in/health/india-sees-alarming-rise-in-dengue-cases-even-before-peak-season-steady-increase-over-past-4-years/2213823)). No national call-type breakdown exists for 104, 108 or 14555, and no eSanjeevani specialty mix is published.

Source keys: H1 = eSanjeevani diagnosis and user study ([PMC12558045](https://pmc.ncbi.nlm.nih.gov/articles/PMC12558045)); H2 = Karnataka 104 ([inkl/The Hindu](https://www.inkl.com/news/karnataka-s-health-helpline-averted-2-062-suicides-in-eight-years)); H3 = Tele-MANAS national press reports ([Deccan Herald](https://www.deccanherald.com/amp/story/india%2Fdisturbed-sleep-mood-top-list-of-complaints-on-indias-mental-health-helpline-3228979)), with ~2% addiction from the J&K data ([Daily Excelsior](https://www.dailyexcelsior.com/sadness-anxiety-lead-1-84-lakh-tele-manas-calls-in-jk/)); H4 = PM-JAY/ABHA helplines and grievance guideline ([Lok Sabha AU3184](https://eparlib.sansad.in/bitstream/123456789/2980490/1/AU3184_Tos7cC.pdf); [NHA OM 2021](https://nha.gov.in/img/resources/OM-Grievance-Redressal-Guideline-Dec-2021.pdf)), with the Gujarat shares from the APU paper above; H5 = dengue ([PIB](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2167013)); Scroll = specialist-referral mismatch ([Scroll](https://scroll.in/article/1076903/indias-landmark-telemedicine-initiative-needs-a-revamp-if-it-is-to-fulfil-its-potential)); PMC10795884 = rural willingness study.

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| HC01: Child has 3-day fever, parent asks whether paracetamol is enough or to come in | advice | parent–eSanjeevani doctor | worried->reassured | rural women | fever #2 diagnosis | H1 |
| HC02: Cold and cough that will not go away, asks about antibiotics; doctor declines | advice | patient–teleconsult doctor | impatient->grudging | urban | cold #1 diagnosis | H1 |
| HC03: Recurring headache from long screen hours, asks if a scan is needed | advice | IT worker–GP | anxious->calmer | urban young | headache #3 | H1 |
| HC04: Gastritis/acidity after festival fasting and feasting | advice | patient–HWC CHO via teleconsult | uncomfortable->relieved | women | gastritis top-5 | H1 |
| HC05: Lower backache in a farm labourer, asks about painkiller injection | advice | patient–doctor | tired->accepting | rural men | backache top-5 | H1 |
| HC06: Elderly woman with knee/joint pain, asks about oil massage vs tablets | advice | elderly–doctor (daughter on speaker) | resigned->hopeful | elderly | joint pain top-10 | H1 |
| HC07: Toothache, no dentist in the village, asks what to do tonight | advice | patient–teleconsult doctor | in pain->coping | rural | toothache #10 OPD | H1 |
| HC08: Diarrhoea in a toddler during monsoon, ORS mixing questions | advice | mother–ASHA | panicky->guided | rural women | diarrhoea top-10 HWC | H1 |
| HC09: Diabetes follow-up, sugar readings high after Diwali sweets | service | patient–doctor | sheepish->motivated | middle-aged | DM in top-10 v2 | H1 |
| HC10: BP medicine ran out, asks if the PHC can refill without a visit | service | patient–CHO | mildly worried->sorted | elderly | HTN in top-10 v2 | H1 |
| HC11: Weakness and dizziness in a pregnant woman, anaemia suspected | advice | pregnant woman–ANM/ASHA | scared->informed | rural women | weakness top-10 v2 | H1 |
| HC12: Specialist teleconsult referred to the wrong specialty (gynae gets knee pain) | service | spoke doctor–hub specialist | confused->redirected | rural | anecdotal | Scroll |
| HC13: First-time user does not know how to get the token/OTP for eSanjeevani | info_query | elderly–grandson at home | frustrated->done | elderly | unfamiliarity main barrier | PMC10795884 |
| HC14: Cannot sleep for weeks, sadness, calls Tele-MANAS | advice | caller–Tele-MANAS counsellor | low->slightly lighter | 18–45 | top complaint | H3 |
| HC15: Exam anxiety before boards/NEET, panic at night | advice | student–Tele-MANAS | panicky->steadier | teens | anxiety ~20% | H3 |
| HC16: Caller hints at self-harm, counsellor runs safety plan, warm transfer | emergency | caller–Tele-MANAS | hopeless->connected | any | <3% | H3 |
| HC17: Mother calls about son's alcohol use and violence | advice | parent–Tele-MANAS | ashamed->planning | women | addiction ~2% J&K | H3 |
| HC18: Postpartum low mood, husband's family dismissive | advice | new mother–counsellor | tearful->validated | women | DESIGN | design |
| HC19: Gig worker burnout, irregular sleep from night deliveries | advice | delivery rider–counsellor | flat->engaged | gig workers | DESIGN | design |
| HC20: Migrant worker in another state, homesick, cannot find a Hindi-speaking doctor | advice | worker–104 | isolated->referred | migrants | DESIGN | design |
| HC21: Karnataka 104 caller asks for the nearest govt hospital with a dialysis slot | info_query | caller–104 agent | stressed->informed | urban/rural | majority non-MH | H2 |
| HC22: PM-JAY: is my family eligible, how to check by ration card/mobile | info_query | caller–14555 | hopeful->informed | BPL | card ~33% (Gujarat) | H4 |
| HC23: PM-JAY: Ayushman card e-KYC fails, Aadhaar name mismatch | complaint | caller–14555 | annoyed->ticket raised | rural | card issues | H4 |
| HC24: PM-JAY: hospital asks for money for medicines despite card | complaint | patient's son–14555/DGNO | angry->escalated | BPL | ~20% (Gujarat) | H4 |
| HC25: PM-JAY: hospital says package not covered for knee replacement | complaint | relative–Arogya Mitra desk | desperate->partly helped | elderly | DESIGN | H4 |
| HC26: PM-JAY: adding newborn/new wife to family card | service | caller–14555 | neutral->done | young families | FAQ topic | H4 |
| HC27: PM-JAY 70+ senior Vay Vandana card enrolment question | info_query | elderly's son–14555 | curious->clear | elderly | DESIGN | design |
| HC28: ABHA ID creation and linking records; routed to 14477 | info_query | user–ABHA helpline | confused->done | urban | separate line | H4 |
| HC29: Private cashless claim stuck at the TPA, discharge delayed for hours | complaint | relative–hospital insurance desk | furious->resigned | urban | DESIGN (cue: see BFSI report) | design |
| HC30: Bill estimate before surgery, room-rent cap explained | info_query | patient–billing desk | wary->planning | middle class | DESIGN | design |
| HC31: Disputing ICU bill items (PPE kits, consumables) | complaint | relative–billing manager | angry->partial waiver | urban | DESIGN | design |
| HC32: OPD appointment booking, doctor on leave, rebook | service | caller–hospital front desk | mild->sorted | urban | DESIGN | design |
| HC33: Report collection timing, lab report not uploaded | complaint | patient–diagnostic centre | irritated->resolved | urban | DESIGN | design |
| HC34: Home sample collection for elderly parent, fasting instructions | service | daughter–lab call centre | neutral->clear | elderly/NRI kids | DESIGN | design |
| HC35: Pharmacy: generic vs branded substitution at Jan Aushadhi | info_query | customer–pharmacist | sceptical->convinced | lower-middle | DESIGN | design |
| HC36: Pharmacy: online order delivered with wrong strength | complaint | customer–e-pharmacy support | alarmed->replaced | urban | DESIGN | design |
| HC37: Prescription needed for a Schedule H drug, customer insists | service | customer–chemist | pushy->refused | any | DESIGN | design |
| HC38: 108 ambulance call for road accident, location confusion | emergency | bystander–108 dispatcher | panicked->guided | highway | DESIGN | design |
| HC39: 102 ambulance for labour pain at night, village unreachable | emergency | husband–102 | frantic->relieved | rural | DESIGN | design |
| HC40: ASHA home visit: ANC check-up reminder, IFA tablets | service | ASHA–pregnant woman & mother-in-law | reluctant->agreeing | rural women | DESIGN | design |
| HC41: JSY/PMMVY cash benefit not received after delivery | complaint | mother–ANM/block office | frustrated->follow-up | rural women | DESIGN | design |
| HC42: Routine immunisation: missed measles dose, catch-up | service | ASHA–father | apologetic->scheduled | rural | DESIGN | design |
| HC43: Pulse polio day doorstep, family refuses | debate | vaccinator–family elder | suspicious->partly open | rural | DESIGN | design |
| HC44: Family planning: copper-T vs pills counselling | advice | ANM–young woman | shy->informed | women | DESIGN | design |
| HC45: Child malnutrition, Anganwadi referral to NRC | advice | Anganwadi worker–mother | defensive->agreeing | tribal | DESIGN | design |
| HC46: TB patient stopped DOTS mid-way, Nikshay Poshan payment query | service | TB health visitor–patient | evasive->recommitted | poor urban | DESIGN | design |
| HC47: Dengue: platelet count dropping, should we admit? | advice | relative–doctor | panicky->calmer | urban | peak Sep–Oct | H5 |
| HC48: Dengue at home: papaya leaf juice, neighbour debate | casual | neighbours | worried->divided | urban | seasonal | H5 |
| HC49: Heat stroke in a construction worker in May, first aid by phone | emergency | site supervisor–108 | alarmed->stabilised | labourers | DESIGN (cue: summer) | design |
| HC50: Malaria/chikungunya joint pain after monsoon | advice | patient–PHC doctor | tired->informed | rural | DESIGN (cue: monsoon) | design |
| HC51: Leptospirosis risk after wading in Mumbai flood water | advice | office worker–doctor | casual->concerned | Mumbai | DESIGN (cue: monsoon) | design |
| HC52: Diwali burn injury / firecracker eye injury | emergency | parent–hospital casualty | panicked->treated | urban | DESIGN (cue: Diwali) | design |
| HC53: Winter smog: child's asthma worsens in Delhi NCR | advice | mother–paediatrician | anxious->plan | Delhi NCR | DESIGN (cue: Nov–Jan north) | design |
| HC54: Fasting during Ramzan/Navratri with diabetes | advice | patient–diabetologist | determined->compromise | religious | DESIGN (cue: festival) | design |
| HC55: Snakebite in a field at night, anti-venom availability | emergency | villager–104/PHC | terrified->directed | farmers | DESIGN (cue: monsoon rural) | design |
| HC56: Dog bite, rabies vaccine schedule doubts | info_query | parent–PHC | worried->clear | any | DESIGN | design |
| HC57: Second opinion on a cancer diagnosis, comparing Tata Memorial vs private | advice | patient's son–oncologist friend | overwhelmed->plan | middle class | DESIGN | design |
| HC58: Kidney transplant donor paperwork (authorisation committee) | info_query | family–transplant coordinator | anxious->informed | urban | DESIGN | design |
| HC59: Medical tourism: Bangladeshi/African patient's visa letter and cost | service | patient–hospital international desk | uncertain->sorted | foreigners | DESIGN | design |
| HC60: Discussing grandmother's dementia at dinner, who will care | casual | siblings | tense->shared plan | urban family | DESIGN | design |
| HC61: Friends compare hospitals for a father's bypass | casual | friends | concerned->informed | urban | DESIGN | design |
| HC62: Home remedies vs doctor: haldi doodh, kadha for cough | debate | mother-in-law–daughter-in-law | teasing->agree to disagree | family | DESIGN | design |
| HC63: Gym trainer and client on protein supplements, kidney myths | debate | client–trainer | curious->sceptical | urban young | DESIGN | design |
| HC64: Diet plan for PCOS, cousin's tips vs dietitian | advice | young woman–dietitian | hopeful->realistic | urban women | DESIGN | design |
| HC65: Colleague explains how a health insurance top-up works | teaching | colleague–colleague | confused->clear | salaried | DESIGN | design |
| HC66: Planning parents' annual health check package | planning | siblings on a call | practical->decided | NRI/urban | DESIGN | design |
| HC67: Grandfather tells the story of the 1970s smallpox vaccination camps | storytelling | grandfather–grandchild | nostalgic->warm | family | DESIGN | design |
| HC68: Yoga vs physiotherapy for a slipped disc, office lunch chat | debate | colleagues | lively->curious | urban | DESIGN | design |
| HC69: Ayurveda/AYUSH doctor consultation on chronic acidity | advice | patient–AYUSH doctor | hopeful->engaged | any | DESIGN | design |
| HC70: Teen asks an older sister about periods and pads (menstrual hygiene) | teaching | sisters | awkward->comfortable | girls | DESIGN | design |
| HC71: Medical student explains a mother's thyroid report to her | teaching | son–mother | worried->reassured | family | DESIGN | design |
| HC72: Friend talks a friend into an HIV test after a risky encounter | advice | friends | fearful->resolved | young men | DESIGN | design |
| HC73: Smoker's wife asks a doctor friend about nicotine patches | advice | wife–doctor friend | frustrated->hopeful | middle-aged | DESIGN | design |
| HC74: Neighbour's child has autism; mothers discuss therapy options | casual | neighbours | curious->supportive | urban | DESIGN | design |
| HC75: Hearing aid fitting for a grandmother, cost via ADIP scheme | info_query | family–audiologist | hesitant->decided | elderly disabled | DESIGN | design |
| HC76: Disability certificate (UDID) medical board appointment | service | applicant–hospital board clerk | tired->scheduled | PwD | DESIGN | design |
| HC77: Medical certificate for a sick-leave dispute at the factory | service | worker–doctor | anxious->relieved | industrial | DESIGN | design |
| HC78: ESIC dispensary: referral to a super-specialty hospital denied | complaint | ESIC member–dispensary | angry->escalated | factory workers | DESIGN | design |
| HC79: CGHS card renewal and empanelled hospital list for a pensioner | info_query | pensioner–CGHS wellness centre | mild->sorted | govt pensioners | DESIGN | design |
| HC80: Blood bank: urgent O-negative, donor arrangement | emergency | relative–blood bank | panicked->partial relief | any | DESIGN | design |
| HC81: Organ donation pledge after a news story | info_query | young man–NOTTO line | inspired->enrolled | urban | DESIGN | design |
| HC82: Rare: Kyasanur forest disease (monkey fever) scare in a Karnataka village | advice | villager–PHC | alarmed->informed | tribal/forest | DESIGN (cue: Jan–Apr, Western Ghats) | design |
| HC83: Rare: Nipah alert in Kerala, quarantine doubts | info_query | resident–district control room | scared->clear | Kerala | DESIGN (cue: Kerala outbreaks) | design |
| HC84: Rare: scorpion sting in a child, Maharashtra/Rajasthan | emergency | parent–PHC | terrified->directed | rural | DESIGN | design |
| HC85: Rare: high-altitude sickness for Ladakh/Kedarnath pilgrims | advice | traveller–doctor | surprised->cautious | pilgrims | DESIGN (cue: yatra season May–Jun) | design |
| HC86: Rare: Kumbh/large-gathering stampede or lost-person medical camp | emergency | volunteer–camp doctor | chaotic->handled | pilgrims | DESIGN (cue: event) | design |
| HC87: Rare: fake doctor (quack) complaint to the district health officer | complaint | villager–CMO office | angry->logged | rural | DESIGN | design |
| HC88: Rare: sex-selective test offer reported (PCPNDT) | complaint | woman–helpline | fearful->protected | women | DESIGN | design |
| HC89: Rare: cough-syrup contamination recall, parent checks a batch number | info_query | parent–pharmacist | alarmed->reassured | parents | DESIGN | design |
| HC90: Rare: transgender person seeking hormone therapy at a govt hospital | advice | person–endocrinologist | guarded->respected | trans | DESIGN | design |

### Government services: deadlines, not weather, drive citizen calls

Government talk is the most procedure-heavy domain, and the table reflects that: only 31% of rows are conversational by the strict count. The sampler should up-weight its family and neighbour rows (GV72–GV79) to keep the domain from becoming all helpline. The measured shares come from CPGRAMS. Within EPFO, **PF withdrawal is 23.67%, transfer 7.37% and pension 6.04%**. **PM-KISAN is 88.32% of agriculture grievances**. Income tax is **ITR 58.76% and PAN 10.63%**. Passport grievances are **43.53% delay in issuance**, with police verification causing 21.52% of those delays. Among grievances filed through rural Common Service Centres, **Aadhaar non-updation is 42% of UIDAI cases and PDS issues are 91% of food-department cases** ([CPGRAMS Dec 2024](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/jan/doc2025131492301.pdf)). In 2024, Rural Development led CPGRAMS receipts at 7.24 lakh, followed by Labour/EPFO at 1.80 lakh ([CPGRAMS Dec 2024](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/jan/doc2025131492301.pdf)). CPGRAMS accepts complaints in 22 scheduled languages, but only counts are public. Monthly receipts by ministry and state are on dataful, and no grievance text was found anywhere ([PIB CPGRAMS report](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/aug/doc202689948801.pdf); [dataful 24650](https://dataful.in/datasets/24650/)). The National Consumer Helpline bridges government and consumer calls. Its 2023-24 total was 12.36 lakh complaints. In 2024, e-commerce had about 4.40 lakh, consumer durables 77,873, electronics 74,288 and banking 72,932 ([Rajya Sabha PQ 1951](https://rsdebate.nic.in/bitstream/123456789/759128/1/PQ_267_18032025_U1951_p192_p193.pdf)). Most rows here describe real portal procedures (UIDAI, Passport Seva, EPFO, PM-KISAN, Jeevan Pramaan), but their FAQs were not fetched. Check each against the official FAQ before it goes into a fact card.

Source keys: CPGRAMS Dec 2024 / CPGRAMS 2024 = the CPGRAMS report linked above; LPG complaint note = LPG complaints at about 0.08% of refills, mostly subsidy and delivery ([Angel One](https://www.angelone.in/news/economy/government-strengthens-lpg-distribution-and-subsidy-transfer-mechanisms)).

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| GV01: PF final settlement rejected: bank account not seeded / cheque image blurry | complaint | member–EPFO helpdesk 1800-118-005 | angry->clear steps | private salaried | PF withdrawal 23.67% of EPFO | CPGRAMS Dec 2024 |
| GV02: PF transfer stuck: previous employer has not approved | complaint | member–EPFO | frustrated->escalation | job switchers | transfer 7.37% | CPGRAMS Dec 2024 |
| GV03: UAN KYC name/DOB mismatch between Aadhaar and EPFO | service | member–EPFO | confused->joint declaration | young workers | DESIGN | design |
| GV04: EPS pension after 58: Form 10D, pension not started | complaint | retiree–EPFO | anxious->informed | retirees | pension 6.04% | CPGRAMS Dec 2024 |
| GV05: Higher-pension option (2022 SC ruling) status | info_query | retiree–EPFO | hopeful->uncertain | PSU/old employees | DESIGN | design |
| GV06: PM-KISAN instalment not credited: e-KYC pending | complaint | farmer–PM-KISAN helpline 155261 | worried->instructed | farmers | PM-KISAN 88% of agri | CPGRAMS Dec 2024 |
| GV07: PM-KISAN: land seeding "No", patwari visit required | complaint | farmer–tehsil clerk | exasperated->next step | farmers | DESIGN | design |
| GV08: PM-KISAN: father died, how the son can get the benefit | info_query | son–CSC operator | grieving->informed | rural | DESIGN | design |
| GV09: Aadhaar address update, document rejected twice | complaint | migrant–UIDAI 1947 | irritated->alternative doc | migrants | Aadhaar non-update 42% (CSC) | CPGRAMS Dec 2024 |
| GV10: Aadhaar biometric update for a child turning 5/15 | service | parent–Aadhaar Seva Kendra | neutral->booked | parents | DESIGN | design |
| GV11: Elderly fingerprints not captured, ration denied | complaint | elderly–PDS dealer & son | humiliated->iris option | elderly | DESIGN | design |
| GV12: Aadhaar mobile number change, no access to the old SIM | service | user–enrolment centre | stressed->done | any | DESIGN | design |
| GV13: Ration card: add newborn and daughter-in-law, delete deceased | service | head of family–food office | patient->done | BPL | PDS 91% of food (CSC) | CPGRAMS Dec 2024 |
| GV14: One Nation One Ration Card: migrant in Mumbai draws UP ration | info_query | migrant–fair price shop | doubtful->relieved | migrants | DESIGN | design |
| GV15: Ration dealer gives less grain/demands extra money | complaint | woman–district supply officer | angry->inspection | BPL women | DESIGN | design |
| GV16: Passport delayed: police verification pending at the local thana | complaint | applicant–PSK call centre | anxious->escalated | urban young | delay 43.53%, PV 21.52% of those | CPGRAMS Dec 2024 |
| GV17: Tatkal passport for an urgent job abroad, document list | info_query | applicant–passport helpline | rushed->clear | Gulf-bound workers | DESIGN | design |
| GV18: Passport name spelling differs from the 10th marksheet | service | applicant–PSK officer | worried->affidavit | any | DESIGN | design |
| GV19: Minor's passport where the parents are separated (Annexure) | service | mother–PSK | tense->guided | single mothers | DESIGN | design |
| GV20: ITR refund not received, "refund failure" bank mismatch | complaint | taxpayer–CPC helpline | irritated->re-issue request | salaried | ITR 58.76% of IT | CPGRAMS Dec 2024 |
| GV21: PAN–Aadhaar link penalty, PAN inoperative | complaint | small trader–CA | alarmed->paid fine | small business | PAN 10.63% | CPGRAMS Dec 2024 |
| GV22: Income-tax notice under 143(1) for an AIS mismatch | advice | salaried–CA friend | scared->calm | salaried | DESIGN | design |
| GV23: Choosing old vs new tax regime | advice | colleagues at lunch | curious->decided | salaried | DESIGN (cue: July) | design |
| GV24: GST registration for a home bakery, threshold question | info_query | home baker–GST Seva Kendra | unsure->clear | women micro-business | DESIGN | design |
| GV25: GST return late fee waiver, portal down on the last day | complaint | trader–accountant | panicky->filed | SMEs | DESIGN (cue: 20th of month) | design |
| GV26: Railways: TTE overcharging / berth given to someone else | complaint | passenger–Rail Madad 139 | angry->TTE contacted | travellers | Railways 0.63 L | CPGRAMS 2024 |
| GV27: Railways: refund for a train cancelled in Chhath/Diwali rush | complaint | migrant–IRCTC | frustrated->TDR filed | migrants | DESIGN (cue: festival) | design |
| GV28: Railways: unclean coach, water not available, Rail Madad | complaint | passenger–Rail Madad | annoyed->resolved | travellers | DESIGN | design |
| GV29: Senior citizen pension (IGNOAPS) stopped after Aadhaar seeding | complaint | elderly–block office | distressed->reactivation | elderly rural | DESIGN | design |
| GV30: Widow pension application, required documents | info_query | widow–panchayat secretary | hesitant->informed | widows | DESIGN | design |
| GV31: Central govt pensioner: Jeevan Pramaan face-auth in November | service | pensioner–grandson | confused->done | pensioners | DESIGN (cue: November) | design |
| GV32: Family pension after a pensioner's death, PPO transfer | service | widow–bank pension cell | grieving->guided | widows | DESIGN | design |
| GV33: Ex-serviceman SPARSH pension discrepancy | complaint | veteran–SPARSH helpline | indignant->ticket | veterans | Ex-servicemen 0.50 L | CPGRAMS 2024 |
| GV34: MGNREGA wages not paid for 3 months | complaint | worker–programme officer | angry->promised | rural | Rural Dev 7.24 L top | CPGRAMS 2024 |
| GV35: MGNREGA job card: demand for work not registered | complaint | woman worker–gram rozgar sevak | frustrated->registered | rural women | DESIGN | design |
| GV36: PMAY-G house instalment stuck after geotagging | complaint | beneficiary–block engineer | anxious->inspection | rural poor | DESIGN | design |
| GV37: Caste certificate for college admission, deadline next week | service | student–e-District/tehsil | stressed->expedited | students SC/ST/OBC | DESIGN (cue: Jun–Jul admissions) | design |
| GV38: Income certificate for a scholarship (NSP) | service | parent–CSC operator | rushed->applied | students | DESIGN (cue: Sep–Nov NSP window) | design |
| GV39: Domicile certificate for a state job exam | service | applicant–SDM office | anxious->done | job seekers | DESIGN | design |
| GV40: Birth certificate correction of a child's name | service | parent–municipal registrar | patient->affidavit | parents | DESIGN | design |
| GV41: Death certificate delayed, needed for insurance and property | complaint | son–municipal office | grieving/irritated->expedited | any | DESIGN | design |
| GV42: Marriage registration under the Special Marriage Act, 30-day notice | info_query | couple–SDM office | nervous->informed | inter-faith couples | DESIGN | design |
| GV43: DigiLocker: marksheet not fetching from the board | service | student–DigiLocker support | annoyed->workaround | students | DESIGN | design |
| GV44: Driving licence renewal on Parivahan, medical certificate Form 1A | service | elderly driver–RTO agent | confused->done | elderly | DESIGN | design |
| GV45: Vehicle challan dispute: camera fine for a vehicle not owned | complaint | owner–traffic police | angry->contest | urban | DESIGN | design |
| GV46: Property tax online payment failed, penalty shown | complaint | homeowner–municipal helpline | annoyed->receipt | urban | DESIGN (cue: Mar deadline) | design |
| GV47: Water supply dirty/low pressure for a week | complaint | RWA secretary–municipal 1916 | angry->tanker | urban | DESIGN (cue: summer) | design |
| GV48: Garbage not collected, stray dogs | complaint | resident–municipal app/helpline | fed-up->logged | urban | DESIGN | design |
| GV49: Pothole/waterlogging on a street during monsoon | complaint | resident–ward office | angry->promise | urban | DESIGN (cue: monsoon) | design |
| GV50: Streetlight not working, women feel unsafe | complaint | woman–1100/CM helpline | concerned->fixed | women | DESIGN | design |
| GV51: CM helpline (e.g. 1076/1100/181): land mutation pending | complaint | farmer–CM helpline agent | weary->forwarded | rural | DESIGN | design |
| GV52: 181 women helpline: harassment at the workplace, where to go | advice | woman–181 counsellor | scared->informed | women | DESIGN | design |
| GV53: Land record (khatauni/7/12) name error after a death | service | heir–talathi/patwari | frustrated->process | farmers | DESIGN | design |
| GV54: Electricity new connection delayed, linesman asks for a bribe | complaint | farmer–DISCOM helpline | angry->vigilance | rural | DESIGN | design |
| GV55: LPG Ujjwala refill subsidy not credited | complaint | woman–gas distributor | confused->DBT check | BPL women | subsidy/delivery mostly | LPG complaint note (Angel One) |
| GV56: Post office: MIS/SSY account transfer between states | service | customer–postmaster | patient->forms | small savers | Posts 0.53 L | CPGRAMS 2024 |
| GV57: India Post parcel lost, speed post tracking stuck | complaint | sender–India Post | irritated->inquiry | any | DESIGN | design |
| GV58: Filing an RTI for the status of my own grievance file | info_query | citizen–RTI activist friend | determined->drafted | any | DESIGN | design |
| GV59: RTI first appeal after 30 days of no reply | advice | citizen–PIO/FAA | indignant->filed | any | DESIGN | design |
| GV60: Scholarship (post-matric) not credited, institute verification pending | complaint | student–NSP helpdesk | anxious->escalated | SC/ST students | DESIGN | design |
| GV61: Ayushman/Aadhaar/ration camp at the panchayat, what to bring | info_query | villager–ASHA/sarpanch | curious->prepared | rural | DESIGN | design |
| GV62: Voter ID: shifting constituency, Form 8, before the election | service | young voter–BLO | eager->done | first-time voters | DESIGN (cue: pre-election) | design |
| GV63: Name missing from the voter list on polling day | complaint | voter–booth officer | upset->cannot vote | any | DESIGN (cue: election day) | design |
| GV64: Senior citizen asks a grandson to help fill the PM-SYM/APY pension form | teaching | grandson–grandmother | patient->proud | unorganised | DESIGN | design |
| GV65: e-Shram card for a domestic worker, what benefits | info_query | domestic worker–employer | sceptical->registered | domestic workers | DESIGN | design |
| GV66: Street vendor PM SVANidhi loan, municipal LoR | service | vendor–ULB clerk | hopeful->sanctioned | street vendors | DESIGN | design |
| GV67: Udyam registration for a tailoring unit | service | woman entrepreneur–CSC | unsure->done | small business | DESIGN | design |
| GV68: Flood relief compensation for a damaged house | complaint | villager–tehsildar | desperate->surveyed | flood-hit | DESIGN (cue: monsoon (Assam/Bihar)) | design |
| GV69: Crop loss survey after hail, PMFBY claim | complaint | farmer–insurance agent | angry->survey | farmers | PMFBY 0.71% of agri | CPGRAMS 2024 |
| GV70: Heatwave: drinking-water tanker request for a village | complaint | sarpanch–district control room | urgent->scheduled | rural | DESIGN (cue: Apr–Jun) | design |
| GV71: Ex-gratia for a lightning death, documents | service | family–revenue office | grieving->guided | rural | DESIGN (cue: monsoon) | design |
| GV72: Family helps parents apply for a senior citizen card / bus pass | planning | siblings | practical->task split | elderly | DESIGN | design |
| GV73: Neighbours discuss whether the new scheme benefit is genuine or a WhatsApp rumour | debate | neighbours | sceptical->checking | any | DESIGN | design |
| GV74: Father explains to his son how to read an electricity bill and the slab | teaching | father–son | bored->interested | family | DESIGN | design |
| GV75: Colleagues complain about the passport police-verification bribe culture | casual | colleagues | cynical->venting | urban | DESIGN | design |
| GV76: Grandmother's story of the first ration card and the 1970s queues | storytelling | grandmother–grandchild | nostalgic->amused | family | DESIGN | design |
| GV77: Debate: is Aadhaar-for-everything good or bad (privacy) | debate | college friends | heated->respectful | students | DESIGN | design |
| GV78: Explaining how to use UMANG/DigiLocker to a newly arrived migrant cousin | teaching | cousin–cousin | lost->confident | migrants | DESIGN | design |
| GV79: Planning documents for a daughter's foreign study: passport, apostille, PCC | planning | parents | anxious->checklist | middle class | DESIGN | design |
| GV80: PCC (police clearance certificate) for a Gulf job | service | worker–PSK | rushed->appointment | Gulf migrants | DESIGN | design |
| GV81: e-Migrate / ECR stamp question for a nurse going to Saudi Arabia | info_query | nurse–Protector of Emigrants | confused->clear | Kerala nurses | DESIGN | design |
| GV82: Apostille/MEA attestation for documents | info_query | NRI's father–agent | uncertain->clear | NRI families | DESIGN | design |
| GV83: OCI card for a child born abroad, mis-spelt name | service | NRI parent–VFS/BLS | frustrated->reapply | NRI | DESIGN | design |
| GV84: Rare: gazette name change after marriage/religion conversion | service | applicant–publication dept | curious->process | any | DESIGN | design |
| GV85: Rare: transgender certificate on the National Portal for Transgender Persons | service | applicant–DM office | wary->issued | trans | DESIGN | design |
| GV86: Rare: missing person/elderly with dementia, record with police and lost-and-found | emergency | family–police control room 112 | frantic->case logged | elderly | DESIGN | design |
| GV87: Rare: unclaimed deposit / deceased's EPF with no nominee | info_query | heir–EPFO | lost->succession needed | heirs | DESIGN | design |
| GV88: Rare: refugee/stateless person seeking documents (Tibetan RC) | info_query | person–FRRO | anxious->partial | refugees | DESIGN | design |
| GV89: Rare: sand-mining/encroachment complaint by a whistleblower | complaint | villager–collector office | fearful->anonymous filing | rural | DESIGN | design |
| GV90: Rare: Haj application / Kailash Mansarovar yatra registration | info_query | pilgrim–Haj committee/MEA | hopeful->informed | pilgrims | DESIGN (cue: Jan–Mar) | design |

### Legal: custody defence and cyber fraud lead real demand

Real legal-aid demand centres on criminal defence and custody. In 2023-24, NALSA served **15,50,164 people**. Its Legal Aid Defence Counsel scheme was assigned **3,36,830 criminal cases** and disposed of 2,12,505. Its 4,30,306 awareness programmes reached 4.49 crore people ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2037349)). Permanent Lok Adalats for public utility services settled 1,10,412 cases in April–September 2023, and victim compensation awarded in that half-year was about ₹197 crore ([RS PQ 2184](https://rsdebate.nic.in/bitstream/123456789/746019/1/PQ_262_21122023_U2184_p308_p314.pdf)). Cyber fraud is now the biggest new kind of legal call. From January to September 2024, **stock-trading scams drew 2,28,094 complaints (₹4,636 cr), investment scams 1,00,360 (₹3,216 cr) and digital arrest 63,481 (₹1,616 cr)** ([Business Standard](https://business-standard.com/india-news/rs-11-333-crore-lost-in-cyber-frauds-till-sep-pm-warns-of-digital-arrest-124112700589_1.html)). Digital-arrest complaints grew from 39,925 in 2022 to **1,23,672 in 2024** ([Inc42](https://inc42.com/buzz/indians-lost-inr-1935-cr-to-digital-arrest-scams-in-2024-govt)). Financial-fraud incidents rose to **36.37 lakh in 2024 from 24.43 lakh in 2023** ([YourStory](https://yourstory.com/2025/07/citizens-lost-over-rs-22845-cr-to-cyber-criminals-in-2024)). Lok Adalat cause vocabulary (cheque bounce, challans, bank recovery, motor accident claims, utility bills, matrimonial, land acquisition, service) comes from NALSA's list, and about 83% of the September 2024 National Lok Adalat settlements were pre-litigation ([LiveLaw](https://www.livelaw.in/top-stories/over-114-crore-cases-settled-at-3rd-national-lok-adalat-of-2024-organized-by-nalsa-269682)). The rows that cite BNS and BNSS sections assume the July 2024 commencement of the new criminal laws, which the notes did not verify from a primary page, so those rows are design rows.

Source keys: L1 = NALSA 2023-24 ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2037349); [RS PQ 2184](https://rsdebate.nic.in/bitstream/123456789/746019/1/PQ_262_21122023_U2184_p308_p314.pdf)); L2 = I4C cyber-fraud counts ([Business Standard](https://business-standard.com/india-news/rs-11-333-crore-lost-in-cyber-frauds-till-sep-pm-warns-of-digital-arrest-124112700589_1.html)); L3 = NCH sector counts ([RS PQ 1951](https://rsdebate.nic.in/bitstream/123456789/759128/1/PQ_267_18032025_U1951_p192_p193.pdf)); NALSA Lok Adalat list = [NALSA snapshot](https://cdnbbsr.s3waas.gov.in/s32e45f93088c7db59767efef516b306aa/uploads/2025/04/202504081609425284.pdf).

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| LG01: Son arrested, family asks DLSA for a free lawyer at the first remand | service | mother–DLSA front office | panicked->lawyer assigned | poor | LADC 3.37 L criminal | L1 |
| LG02: Undertrial in jail 2 years, bail not filed; jail legal-aid clinic | advice | prisoner–jail PLV | hopeless->application | prisoners | custody 2nd-largest group | L1; NALSA Lok Adalat list |
| LG03: Woman seeks maintenance under s.144 BNSS (old s.125 CrPC) | advice | woman–DLSA panel lawyer | anxious->filed | women | women largest group | L1 |
| LG04: DV Act protection order, Protection Officer contact | advice | woman–181/DLSA | scared->safety plan | women | DESIGN | design |
| LG05: Dowry harassment, in-laws threaten; FIR or mediation? | advice | woman's brother–lawyer | angry->weighing | women | DESIGN | design |
| LG06: Mutual-consent divorce, 6-month cooling period waiver | info_query | couple–family lawyer | tired->clear | urban | DESIGN | design |
| LG07: Child custody and visitation after separation | advice | father–lawyer | desperate->realistic | men | DESIGN | design |
| LG08: Inter-faith couple wants police protection for their marriage | advice | couple–lawyer | fearful->plan | young couples | DESIGN | design |
| LG09: Live-in partner abandoned a pregnant woman, rights | advice | woman–NGO legal aid | betrayed->options | women | DESIGN | design |
| LG10: Cheque bounce: drafting the s.138 NI Act notice within 30 days | service | small trader–lawyer | angry->notice drafted | small business | NALSA category | NALSA Lok Adalat list |
| LG11: Accused in cheque bounce wants to settle at Lok Adalat | advice | borrower–lawyer | ashamed->settlement | debtors | NALSA category | NALSA Lok Adalat list |
| LG12: Bank recovery notice, pre-litigation Lok Adalat invite | info_query | borrower–Lok Adalat bench | defensive->one-time settlement | farmers/MSME | 83% pre-litigation (Sep 2024) | NALSA Lok Adalat list |
| LG13: Traffic challan compounding at Lok Adalat | service | driver–court clerk | annoyed->paid less | urban | NALSA category | NALSA Lok Adalat list |
| LG14: Electricity theft/bill dispute at a Permanent Lok Adalat | complaint | consumer–PLA | indignant->settled | any | PLA 1.10 L in H1 FY24 | L1 |
| LG15: Motor accident claim (MACT): documents, FIR, disability certificate | advice | victim's family–lawyer | grieving->plan | road-accident families | NALSA category | NALSA Lok Adalat list |
| LG16: Hit-and-run compensation under the Solatium Scheme | info_query | widow–DLSA | lost->informed | rural | DESIGN | design |
| LG17: Insurance company lowball offer on a MACT claim at Lok Adalat | debate | claimant's lawyer–insurer counsel | tense->settled | any | DESIGN | design |
| LG18: Stock-trading WhatsApp group scam, money sent to a "broker" | complaint | retiree–1930 operator | ashamed->complaint registered | elderly/middle class | 2.28 L in 9M 2024 | L2 |
| LG19: Fake investment app, "withdrawal tax" demanded | complaint | young professional–1930 | panicky->account freeze request | urban young | 1.00 L in 9M 2024 | L2 |
| LG20: Digital arrest: fake CBI on video call, victim still on the line | emergency | daughter–1930 (parent on another phone) | terrified->call cut | elderly | 1.24 L in 2024 | L2 |
| LG21: Romance scam on a dating app, gift/customs fee | complaint | man–cyber cell | embarrassed->FIR | single men | small share | L2 |
| LG22: UPI fraud via a "refund" QR code on an OLX sale | complaint | seller–1930 | angry->golden-hour freeze | small sellers | DESIGN | L2 |
| LG23: Sextortion threat call after a video chat | advice | young man–cyber cell counsellor | terrified->do-not-pay advice | young men | DESIGN | design |
| LG24: Morphed photos posted online, woman seeks takedown | complaint | woman–cybercrime portal/police | distressed->takedown filed | women | DESIGN | design |
| LG25: Bank account frozen because a fraud amount passed through it (mule) | complaint | shopkeeper–bank & cyber police | shocked->NOC process | small business | DESIGN | design |
| LG26: Part-time "like YouTube videos" task scam | complaint | student–1930 | foolish->reported | students/homemakers | DESIGN | L2 |
| LG27: Loan app harassment, contacts messaged | complaint | gig worker–cyber cell | humiliated->complaint | gig workers | DESIGN | design |
| LG28: Tenant: landlord withholds the security deposit | advice | tenant–lawyer friend | annoyed->legal notice | urban renters | DESIGN | design |
| LG29: Landlord wants a tenant evicted, tenant refuses (Rent Control) | advice | landlord–lawyer | frustrated->suit option | urban owners | DESIGN | design |
| LG30: Rent agreement 11 months vs registered lease, stamp duty | info_query | tenant–broker/notary | confused->clear | migrants | DESIGN | design |
| LG31: Police verification of a tenant, landlord's duty | info_query | landlord–beat constable | casual->form | urban | DESIGN | design |
| LG32: Ancestral property partition, sister's equal share (HSA 2005) | advice | sister–lawyer | hesitant->assertive | women | DESIGN | design |
| LG33: Will drafting for an elderly father, witnesses, registration | service | father & son–lawyer | emotional->done | elderly | DESIGN | design |
| LG34: No will left, succession certificate for bank deposits | info_query | widow–lawyer | grieving->process | widows | DESIGN | design |
| LG35: Land encroachment by a neighbour on a field boundary | complaint | farmer–tehsildar/lawyer | angry->measurement | farmers | DESIGN | design |
| LG36: Builder delayed flat possession, RERA complaint | complaint | homebuyer–RERA lawyer | betrayed->filed | urban middle | DESIGN | design |
| LG37: Buying a plot: title search, encumbrance certificate | advice | buyer–advocate | cautious->checklist | first-time buyers | DESIGN | design |
| LG38: Power of attorney from an NRI son for selling a house | service | NRI–lawyer by video | rushed->arranged | NRI | DESIGN | design |
| LG39: Consumer case: defective phone, e-Daakhil filing | service | customer–consumer lawyer | annoyed->filed | urban | e-com top NCH sector | L3 |
| LG40: Consumer: e-commerce refund not given 60 days | complaint | customer–NCH 1915 | angry->refund | urban | e-com ~4.4 L 2024 | L3 |
| LG41: Consumer: hospital deficiency in service (negligence) | advice | family–lawyer | grieving->evaluating | any | DESIGN | design |
| LG42: Consumer: insurance claim rejected, commission vs ombudsman | advice | policyholder–lawyer | frustrated->route chosen | middle class | DESIGN (cue: see BFSI) | design |
| LG43: Consumer: coaching institute refuses a fee refund | complaint | parent–consumer forum | angry->filed | students | DESIGN | design |
| LG44: Labour: wages unpaid, contractor absconded | complaint | construction worker–labour inspector | desperate->claim | migrants | DESIGN | design |
| LG45: Labour: illegal termination after maternity leave | advice | woman–labour lawyer | hurt->options | women employees | DESIGN | design |
| LG46: Labour: gratuity not paid after 5 years | complaint | ex-employee–controlling authority | indignant->Form N | private salaried | DESIGN | design |
| LG47: POSH: internal committee complaint against a manager | advice | employee–lawyer/friend | anxious->decided | women | DESIGN | design |
| LG48: Bonded labour rescue at a brick kiln | emergency | NGO–SDM | urgent->rescue | tribal migrants | DESIGN | design |
| LG49: Child labour spotted at a dhaba, citizen reports to 1098 | complaint | citizen–Childline 1098 | concerned->action | children | DESIGN | design |
| LG50: FIR refused by police; complaint to the SP, zero FIR under BNSS | advice | victim–lawyer | angry->procedure | any | DESIGN (BNSS 2024) | design |
| LG51: e-FIR for a lost phone/document under the new law | service | citizen–police portal helper | confused->done | urban | DESIGN | design |
| LG52: Anticipatory bail (s.482 BNSS) in a false dowry case | advice | husband's family–lawyer | panicky->filed | families | DESIGN | design |
| LG53: "Is this an IPC or BNS section now?" cross-reference at a police station | info_query | junior lawyer–senior | confused->learned | lawyers | DESIGN | design |
| LG54: Witness summoned, fear of retaliation, protection scheme | advice | witness–public prosecutor | afraid->reassured | any | DESIGN | design |
| LG55: Victim compensation scheme for an acid-attack survivor | service | survivor–DLSA | traumatised->compensation filed | women | ~₹197 cr H1 FY24 | L1 |
| LG56: POCSO case: parent of a child victim, court process | advice | parent–support person | devastated->guided | children | DESIGN | design |
| LG57: Senior Citizens Act maintenance from children | advice | elderly man–tribunal clerk | ashamed->application | elderly | DESIGN | design |
| LG58: Elderly evicted by a son, police help | emergency | elderly woman–112/Elder line 14567 | distressed->intervention | elderly | DESIGN | design |
| LG59: Transgender person's name/gender change in records, legal route | advice | person–lawyer | wary->clear | trans | DESIGN | design |
| LG60: Disability rights: job reservation not followed | advice | PwD–lawyer | indignant->representation | PwD | DESIGN | design |
| LG61: Forest rights claim (FRA) rejected by the gram sabha | complaint | tribal elder–NGO lawyer | angry->appeal | tribal | DESIGN | design |
| LG62: Land acquisition compensation too low for a highway | complaint | farmer–lawyer | angry->reference | farmers | NALSA category | NALSA Lok Adalat list |
| LG63: Service matter: transfer/promotion dispute, govt employee to CAT | advice | teacher–service lawyer | frustrated->plan | govt employees | NALSA category | NALSA Lok Adalat list |
| LG64: Court date adjourned again, client vents to the lawyer | casual | client–lawyer | weary->patient | litigants | DESIGN | design |
| LG65: Explaining eCourts case-status lookup by CNR to a father | teaching | son–father | lost->able | litigants | DESIGN | design |
| LG66: Paralegal volunteer explains free legal aid eligibility at a village camp | teaching | PLV–villagers | sceptical->interested | rural | 4.3 L camps FY24 | L1 |
| LG67: Law student explains the new BNS changes (e.g. sedition dropped) to friends | teaching | student–friends | curious->engaged | students | DESIGN | design |
| LG68: Friends debate a high-profile court verdict in the news | debate | friends | heated->reflective | urban | DESIGN | design |
| LG69: Uncle gives informal advice to a nephew about a rent-agreement clause | advice | uncle–nephew | casual->cautious | family | DESIGN | design |
| LG70: Family planning a will and nomination after a health scare | planning | parents–grown children | awkward->done | middle class | DESIGN | design |
| LG71: Debate: should couples sign a prenup in India? | debate | colleagues | playful->thoughtful | urban young | DESIGN | design |
| LG72: Retired judge's story about a memorable land case | storytelling | judge–grandson | nostalgic->wise | family | DESIGN | design |
| LG73: Neighbours discuss a society parking dispute and RWA bye-laws | casual | neighbours | irritated->plan | apartments | DESIGN | design |
| LG74: Shopkeeper asks a CA friend about a legal notice for a trademark | advice | shopkeeper–friend | worried->relieved | small business | DESIGN | design |
| LG75: Startup founder asks about a founders' agreement and vesting | advice | founder–lawyer | eager->informed | startups | DESIGN | design |
| LG76: Freelancer client not paying, MSME Samadhaan route | advice | freelancer–lawyer | frustrated->filed | gig/freelancers | DESIGN | design |
| LG77: Gig worker deactivated by a platform, any rights? | advice | delivery partner–union activist | angry->collective plan | gig workers | DESIGN | design |
| LG78: Road rage incident, compounding vs FIR | advice | driver–lawyer | shaken->options | urban | DESIGN | design |
| LG79: Pet dog bit a neighbour, liability | advice | pet owner–lawyer | worried->settlement | urban | DESIGN | design |
| LG80: Noise from a wedding band after 10 pm, police complaint | complaint | resident–112 | annoyed->police visit | urban | DESIGN (cue: wedding season Nov–Feb) | design |
| LG81: Festival firecracker ban violation (Delhi Diwali) | debate | neighbours | heated->stalemate | Delhi | DESIGN (cue: Diwali) | design |
| LG82: Cooperative housing society refuses an NOC for a sale | complaint | member–registrar | angry->hearing | Mumbai | DESIGN | design |
| LG83: Rare: adoption through CARA for a single woman | info_query | woman–adoption agency | hopeful->long wait | single women | DESIGN | design |
| LG84: Rare: surrogacy law restrictions, couple's eligibility | info_query | couple–ART clinic lawyer | anxious->clear | infertile couples | DESIGN | design |
| LG85: Rare: Muslim personal law inheritance, daughter's share | advice | daughter–lawyer | uncertain->informed | Muslim women | DESIGN | design |
| LG86: Rare: Christian/Parsi divorce law differences | info_query | client–lawyer | confused->clear | minorities | DESIGN | design |
| LG87: Rare: NRI matrimonial abandonment, look-out circular | advice | wife–NCW NRI cell | abandoned->action | NRI brides | DESIGN | design |
| LG88: Rare: wrongful detention as a "foreigner" (Assam tribunal) | advice | family–lawyer | terrified->documents | Assam | DESIGN | design |
| LG89: Rare: Right to Information denied for a cooperative bank | advice | depositor–RTI lawyer | angry->appeal | depositors | DESIGN | design |
| LG90: Rare: defamation over a WhatsApp group post | advice | group admin–lawyer | panicked->apology | any | DESIGN | design |
| LG91: Rare: honour-killing threat, Supreme Court Shakti Vahini guidelines | emergency | couple–police/NGO | terrified->protection | young couples | DESIGN | design |
| LG92: Rare: mob lynching rumour, victim's family seeks compensation | advice | family–lawyer | grieving->process | minorities | DESIGN | design |
| LG93: Rare: prisoner's family wants parole for a wedding | service | family–jail superintendent | hopeful->application | prisoners | DESIGN | design |
| LG94: Rare: mediation centre session for a business partnership split | service | partners–mediator | hostile->compromise | business | DESIGN | design |
| LG95: Rare: environmental public-interest petition by a residents' group (lake encroachment) | planning | RWA members–lawyer | idealistic->strategy | urban activists | DESIGN | design |

### Telecom: anti-fraud tools create the new long tail

Everyday telecom care is about coverage and spam. LocalCircles' December 2025 survey found **network coverage 65%, spam 54%, data speed 29%, billing 23%** among problems complained about, and 47% said most complaints went unresolved ([LocalCircles](https://www.localcircles.com/a/press/page/mobile-services-consumer-experience)). Escalations look different: **mobile number portability was 48.96%** of CPGRAMS telecom grievances in December 2024 ([CPGRAMS Dec 2024](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/jan/doc2025131492301.pdf)). The source of new, distinct situations is DoT's anti-fraud apparatus. Chakshu fraud reports reached about **5.19 lakh in 2025**, and fake-customer-care reports rose from about 30,969 to 60,985. These figures come from snippets, because the PIB page returned 403, so verify them ([PIB PRID 2223779](https://pib.gov.in/PressReleasePage.aspx?PRID=2223779)). 39.43 lakh connections were disconnected on the basis of citizen reports ([Angel One/PTI](https://www.angelone.in/news/economy/chakshu-under-sanchar-saathi-reports-fraud-39-43-lakh-mobiles-disconnected-over-1-000-crore-loss-prevented)). By December 2025, CEIR had blocked **more than 42 lakh lost or stolen phones, traced 26 lakh and returned 7.23 lakh** ([PIB Backgrounder](https://pib.gov.in/PressReleasePage.aspx?PRID=2197871)). October 2025 set a monthly record of more than 50,000 recoveries ([Sanchar Saathi](https://www.sancharsaathi.gov.in/SancharSaathiDocuments/ImportantDocuments/Sanchar%20Saathi%20Helps%20Recover%20over%2050,000%20Phones%20in%20October%202025,%20Strengthening%20Digital%20Security%20Nationwide.pdf)). Broadband complaints in the March 2024 quarter were about 78% customer service, 9% faults and 8% data, but the PDF column mapping is uncertain ([TRAI TCCRR](https://trai.gov.in/sites/default/files/TCCRR_Report_09082024.pdf)). Direct complaints logged at TRAI rose from 44,733 (FY24) to 73,081 (FY26), though TRAI does not resolve individual complaints ([TelecomLead](https://telecomlead.com/4g-lte/telecom-complaints-in-india-rise-63-how-airtel-jio-vi-and-bsnl-customers-can-escalate-network-billing-and-broadband-issues-128620)).

Source keys: T1 = Chakshu categories and counts; T3 = CEIR; T4 = TRAI broadband; T5 = TRAI direct complaints; T6 = TRAI spam trend ([IndianTelevision](https://indiantelevision.com/news-headline/india-s-telecom-regulator-tightens-grip-as-5g-subscribers-hit-250-million-260107/)); prior = LocalCircles 2025 and CPGRAMS (above).

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| TC01: Call drops only inside flat after nearby tower removed; asks for small cell/booster | complaint | customer – telecom care | irritated->sceptical | urban high-rise | DESIGN (cue: coverage is top (prior)) | prior, design |
| TC02: No signal in village after cyclone/flood; asks when restored | complaint | customer – care | anxious->partly reassured | rural, coastal | DESIGN | design |
| TC03: 5G icon shows but speed slower than 4G; asks to lock band | complaint/info | customer – care | puzzled->informed | urban youth | DESIGN | design |
| TC04: Data balance vanished in an hour; suspects background app or auto-update | complaint | customer – care | angry->embarrassed (own phone setting) | students | DESIGN | design |
| TC05: Wrong recharge done to a mistyped number; wants reversal | complaint | customer – care / payment app | panicked->resigned (no reversal) | elderly, small shop | DESIGN | design |
| TC06: Recharge debited but plan not credited | complaint | customer – care | worried->relieved | all | DESIGN | design |
| TC07: Postpaid bill has VAS charge (caller tunes, games) never subscribed | complaint | customer – care | indignant->refund promised | elderly, rural | VAS 12% of complainers (prior) | prior |
| TC08: International roaming bill shock after a Dubai trip | complaint | NRI/traveller – care | shocked->negotiated waiver | NRI, business travellers | DESIGN | design |
| TC09: Pilgrim on Nepal/Bhutan border auto-latches to foreign network | complaint/info | traveller – care | alarmed->informed | pilgrims, border districts | DESIGN | design |
| TC10: MNP UPC code not received / port request rejected (dues pending) | complaint | customer – donor operator | frustrated->escalation | all | MNP top in CPGRAMS (prior) | prior |
| TC11: Port done but incoming calls fail for two days | complaint | customer – recipient operator | anxious->waiting | small business owners | DESIGN | design |
| TC12: Retention call: operator offers discount to stop porting | negotiation | retention agent – customer | guarded->tempted/firm | urban | DESIGN | design |
| TC13: SIM suddenly "no service"; fear of SIM-swap fraud before bank OTP | complaint/urgent | customer – care | panic->SIM blocked, still fearful | professionals | SIM replacement 12% (prior) | prior, T1 |
| TC14: Replacement SIM at store: KYC biometric fails for elderly thumbprint | service | elderly customer – retailer | embarrassed->workaround (iris/face) | elderly, labourers | DESIGN | design |
| TC15: eSIM conversion; QR code expired | service | customer – care | impatient->done | urban, iPhone users | DESIGN | design |
| TC16: "Connections in your name" portal shows unknown SIMs; wants them disconnected | complaint | citizen – care / helpline | alarmed->relieved | students, ex-hostel residents | DESIGN | T1, design |
| TC17: Received "KYC expiring, SIM will be blocked" SMS; asks if genuine | info/fraud check | customer – care | scared->reassured, told to report on Chakshu | elderly | KYC among top Chakshu types | T1 |
| TC18: Caller posing as TRAI/DoT says number will be cut for illegal activity | storytelling/fraud | victim – family member | shaken->angry, reports | elderly, middle class | govt impersonation top type | T1 |
| TC19: Searched "customer care number" online, fake helpline drained UPI | complaint/fraud | victim – cyber helpline 1930 | distraught->FIR guidance | semi-urban | fake care ~61k reports 2025 | T1 |
| TC20: Got a WhatsApp APK "electricity bill" link; phone now sending SMS by itself | complaint/urgent | victim – son/IT friend | panicked->factory reset | elderly | malicious links type | T1 |
| TC21: Part-time job "like YouTube videos" offer; asks friend if real | advice | student – friend | curious->warned | students, homemakers | job/lottery type | T1 |
| TC22: Phone stolen in local train; blocking IMEI on CEIR after police complaint | service | victim – police desk / care | upset->procedural | urban commuters | 42 lakh blocked by Dec 2025 | T3 |
| TC23: Recovered phone call: police say your phone was traced | service | police – owner | surprised->delighted | all | 7.23 lakh returned | T3 |
| TC24: Bought second-hand phone that turns out to be CEIR-blocked | complaint | buyer – seller | betrayed->argument | students, migrants | DESIGN | T3, design |
| TC25: Spam loan-app calls 10 times a day; activating DND, reporting | complaint | customer – care | exasperated->sceptical | all | spam 54% (prior) | prior, T6 |
| TC26: Being harassed by a recovery agent for someone else's loan (reassigned number) | complaint | new number owner – care | distressed->advised | recycled-number users | DESIGN | design |
| TC27: Reassigned number still gets old owner's OTPs/WhatsApp | complaint/info | customer – care | confused->informed | all | DESIGN | design |
| TC28: FTTH installation appointment missed three times | complaint | customer – broadband care | angry->reschedule | urban | broadband: customer service ~78% (2024) | T4 |
| TC29: Fibre cut by road digging; outage for days, work-from-home | complaint | WFH professional – care | desperate->ETA | IT employees | faults ~9% | T4 |
| TC30: Router reboot loop; technician walks user through settings on phone | service/teaching | technician – customer | confused->fixed | elderly | DESIGN | design |
| TC31: Broadband shifting to new address in another city | service | customer – care | hopeful->delays | migrants, renters | DESIGN | design |
| TC32: Asked to pay "installation charges" in cash by field tech | complaint | customer – care | suspicious->escalated | urban | DESIGN | design |
| TC33: Wants to cancel broadband; asked to return router, refund of deposit | complaint/negotiation | customer – care | firm->partially satisfied | all | DESIGN | design |
| TC34: DTH channel pack price rose after a NTO tariff change; wants to choose à la carte | info/complaint | subscriber – DTH care | annoyed->informed | elderly, rural | DESIGN | design |
| TC35: DTH signal loss in monsoon rain; dish alignment | complaint/service | subscriber – technician | annoyed->resigned (weather) | rural, hill states | DESIGN | design |
| TC36: Free regional channel missing on free-dish set-top box | info_query | viewer – dealer | puzzled->informed | rural | DESIGN | design |
| TC37: Cricket final tonight, DTH recharge done but channels still off | urgent | subscriber – care | panic->relief | sports fans | DESIGN | design |
| TC38: Shop owner's prepaid mobile used for UPI soundbox stopped working | complaint | kirana owner – care | worried->fixed | small business | DESIGN | design |
| TC39: Corporate SIM bulk plan billing dispute | complaint | admin manager – key-account manager | formal->negotiated | SMEs | DESIGN | design |
| TC40: Deceased father's number: transfer of ownership to mother | service | widow/son – store | sad->procedural | bereaved families | DESIGN | design |
| TC41: Prepaid number deactivated for no recharge after 90 days; bank linked to it | complaint | customer – care | alarmed->lost number | migrants, elderly | DESIGN | design |
| TC42: Bharat/feature-phone user asks how to check balance via USSD | info_query | elderly – care / grandchild | unsure->confident | elderly, rural | DESIGN | design |
| TC43: Unwanted caller tune activated by misclick on IVR | complaint | customer – care | irritated->deactivated | rural | DESIGN (cue: VAS) | design |
| TC44: Asks about tower radiation near school (health worry) | info/debate | parent – care / neighbour | worried->partly reassured | urban parents | DESIGN | design |
| TC45: Society wants to allow a tower on terrace; residents argue rent vs health | debate | RWA members | split->vote | urban housing societies | DESIGN | design |
| TC46: Friend compares 28-day vs monthly plans ("why 13 recharges a year") | casual | friend – friend | amused->informed | students | DESIGN | design |
| TC47: Comparing unlimited 5G plans vs broadband for a hostel room | advice | student – senior | curious->decision | students | DESIGN | design |
| TC48: Choosing a new 5G phone under ₹15k; does band support matter | advice | nephew – uncle | curious->decided | first-time 5G | DESIGN | design |
| TC49: Teaching mother to video-call relatives / use WhatsApp status | teaching | son/daughter – parent | impatient->warm | elderly | DESIGN | design |
| TC50: Helping parent register on Sanchar Saathi to check SIMs | teaching | child – parent | suspicious->reassured | elderly | anchor only, no share | T1 |
| TC51: Setting up a parent's new phone: transfer contacts, font size, block spam | teaching | adult child – parent | patient->done | elderly | DESIGN | design |
| TC52: Explaining to grandma why "you won a lottery" calls are fake | teaching | grandchild – grandparent | dismissive->convinced | elderly | anchor only, no share | T1 |
| TC53: Office colleagues debate whether to switch operator after a tariff hike | debate | colleague – colleague | grumpy->undecided | urban salaried | DESIGN | design |
| TC54: Neighbours complain together that the whole lane has no network since the market redevelopment | casual | neighbour – neighbour | annoyed->plan to complain jointly | urban/rural | DESIGN | design |
| TC55: Story: getting stranded at a highway dhaba with no signal | storytelling | friend – friend | humorous->nostalgic | travellers | DESIGN | design |
| TC56: Debate: should kids get smartphones in class 6 | debate | parents at school gate | opinionated->agree to disagree | parents | DESIGN | design |
| TC57: Planning a family plan: adding three members to one postpaid | planning | spouse – spouse | practical->decided | families | DESIGN | design |
| TC58: Migrant worker asks shopkeeper for cheapest plan to call home in Bihar daily | info/negotiation | migrant – retailer | cautious->satisfied | migrants | DESIGN | design |
| TC59: Shopkeeper explains to a customer why a "lifetime validity" SIM is not real | teaching | retailer – customer | sceptical->convinced | rural | DESIGN | design |
| TC60: NRI keeping Indian number alive on minimum recharge for OTPs | info/advice | NRI – cousin / care | worried->solution | NRI | DESIGN | design |
| TC61: Foreign tourist buying a SIM, KYC with passport and visa | service | tourist – retailer | confused->done | foreign tourists | DESIGN | design |
| TC62: Student moving abroad: port to a cheap plan, keep WhatsApp number | planning | student – parent | excited->checklist | students | DESIGN | design |
| TC63: Kids' online classes: mother asks about data add-on in exam month | info_query | parent – retailer | stressed->bought add-on | lower-middle class | DESIGN | design |
| TC64: Hearing-impaired user asks for SMS/chat support channel | service/accessibility | user – care (text relay) | frustrated->accommodated | divyang | DESIGN | design |
| TC65: Appellate authority hearing after unresolved complaint | complaint escalation | customer – appellate officer | determined->partial win | persistent complainants | anchor only, no share | T5 |
| TC66: Satellite phone/ham radio curiosity before a Himalayan trek | info_query | trekker – friend | curious->informed | adventure travellers | DESIGN | design |
| TC67: Fraudsters asking to "press 9 for courier"; explaining in a family WhatsApp call | casual/teaching | relatives | alarmed->laughing | families | anchor only, no share | T1 |
| TC68: Telecom tower technician and landowner arguing over unpaid rent/diesel genset noise | negotiation | landowner – vendor rep | angry->agreement | rural | DESIGN | design |
| TC69: Retail POS agent trying to upsell a costly plan to a student | negotiation | retailer – student | pushy->declined | students | DESIGN | design |
| TC70: Debate: is Wi-Fi calling safe / does it cost money | info/debate | friends | confused->informed | urban | DESIGN | design |
| TC71: Call centre agent (Indian) chatting with a co-worker about the angriest caller of the day | casual/storytelling | agent – agent | tired->laughing | BPO workers | DESIGN | design |
| TC72: Rural shop selling a "signal booster" (illegal repeater) to a farmer | negotiation/info | shopkeeper – farmer | eager->hesitant | rural | DESIGN | design |
| TC73: Elderly person's account hijacked via OTP shared with a "bank" caller; son calls care to block | urgent/complaint | son – care / 1930 | frantic->partial recovery | elderly | anchor only, no share | T1 |
| TC74: Election/Diwali bulk SMS flood; how to block a header | complaint/info | customer – care | irritated->DND set | all | DESIGN (cue: spam) | T6, design |

### Retail and e-commerce: non-delivery and wrong items are 30% of complaints

The National Consumer Helpline logged **5,11,198 e-commerce complaints in 2025**, up 16.1% from 4,40,187 in 2024. The split is **non-delivery 15.6%, wrong product 14.8%, refund or replacement denied 11.9%, defective or damaged 11.9%, paid amount not refunded 10.4%, delay 8.5%, poor service 7.4%, missing items 3.9%, counterfeit 3.1%, debit without consent 2.5%**, and others 10%. A vendor blog computed these shares from a Lok Sabha reply ([Clickpost](https://www.clickpost.ai/blog/ecommerce-consumer-complaints-statistics-india)), and the refund and defective counts are independently confirmed ([Inc42](https://inc42.com/buzz/5-1-lakh-complaints-filed-against-ecommerce-platforms-in-2025-govt/)). By platform type, quick-commerce draws only **~2.1% of complaints against a 16–17% share of e-retail GMV**. Online pharmacy (~3.9%), TV shopping (~0.8%) and a rural CSC-linked marketplace (~0.8%) show up as distinct tail sub-domains. A Q1 2026 survey claims 88% of online shoppers met dark patterns, and CCPA penalties total ₹1.12 crore across 47 platforms (secondary source). In the 2025 Diwali sales, **nearly 6 in 10 festive e-commerce and quick-commerce buyers had return or refund problems** while order volume rose about 24% ([Business Today](https://www.businesstoday.in/india/story/online-festive-shopping-blues-6-in-10-consumers-stuck-with-wrong-or-defective-products-they-couldnt-return-during-diwali-500419-2025-10-31)). NCH also publishes short real case narratives ("success stories") that work as situation seeds ([NCH did=485](https://consumerhelpline.gov.in/success-story.php?did=485)). Offline retail (kirana credit, sabzi haggling, haat bargaining, mall billing) has no data and is all design.

Source keys: R1 = NCH 2025 sub-categories; R3 = NCH platform types; R4 = dark patterns (all [Clickpost](https://www.clickpost.ai/blog/ecommerce-consumer-complaints-statistics-india)); R5 = Diwali 2025 survey ([Business Today](https://www.businesstoday.in/india/story/online-festive-shopping-blues-6-in-10-consumers-stuck-with-wrong-or-defective-products-they-couldnt-return-during-diwali-500419-2025-10-31)); R7 = undelivered festive orders flagged as fraud ([Outlook Money](https://outlookmoney.com/news/festive-sales-placed-order-but-never-received-parcel-online-shoppers-flag-fraud)).

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| RT01: Order shows "delivered" but never received; OTP was never asked | complaint | customer – e-com care | shocked->investigation opened | urban | non-delivery 15.6% | R1 |
| RT02: Parcel marked "customer unavailable" while customer was home all day | complaint | customer – delivery executive (call) | angry->re-attempt | all | non-delivery | R1 |
| RT03: Festive-sale order never shipped; seller untraceable | complaint/fraud | customer – NCH 1915 | suspicious->docket raised | first-time buyers | anchor only, no share | R1, R7 |
| RT04: Phone box opened in front of DE: soap bar/tile inside | complaint | customer – care | horrified->claim | students | wrong product 14.8% | R1 |
| RT05: Wrong size/colour of kurta arrived before a wedding | complaint/urgent | customer – care | panicked->exchange too late | women, wedding season | wrong product | R1 |
| RT06: Wrong brand delivered (look-alike) in Diwali sale | complaint | customer – care | cheated->return | all | anchor only, no share | R5 |
| RT07: Return rejected: "product used / tag missing" | complaint | customer – care | indignant->escalates | all | refund/replacement denied 11.9% | R1 |
| RT08: Pickup agent refuses return because a seal is not visible | complaint | customer – pickup agent | frustrated->argument | all | anchor only, no share | R1, R5 |
| RT09: Pickup scheduled 4 times, never came; return window closing | complaint | customer – care | exasperated->extension | all | anchor only, no share | R5 |
| RT10: Category marked "non-returnable" only in fine print (electronics accessory) | complaint/dark pattern | customer – care | misled->partial goodwill | all | anchor only, no share | R1, R4 |
| RT11: Refund "processed" 15 days ago but not in bank; agent says contact bank | complaint | customer – care, then bank | annoyed->RRN/ARN given | all | not refunded 10.4% | R1 |
| RT12: Refund went to platform wallet instead of original source | complaint | customer – care | annoyed->negotiates bank refund | all | anchor only, no share | R1 |
| RT13: COD order: refund needs bank details, scared to share | info/complaint | elderly customer – care | wary->reassured | elderly, rural | DESIGN | design |
| RT14: TV delivered with cracked panel; installation tech says transit damage | complaint | customer – technician – care | upset->replacement | families | defective 11.9% | R1 |
| RT15: Refurbished phone dies within warranty; service-centre ping-pong | complaint | customer – service centre | weary->repair | students | DESIGN | R1, design |
| RT16: Mixer-grinder motor burnt; brand says warranty void (voltage) | complaint/negotiation | customer – service centre | angry->paid repair | homemakers | DESIGN | design |
| RT17: AC installation charges higher than shown; extra copper pipe billed | complaint/negotiation | customer – installer | suspicious->haggled | urban, summer | DESIGN | design |
| RT18: Delivery delayed past the promised date, gift for birthday missed | complaint | customer – care | disappointed->coupon | all | delay 8.5% | R1 |
| RT19: Grocery quick-delivery missing two items; refund only as credit | complaint | customer – chat/care | irritated->credit | urban youth | quick-commerce 2.1% | R1, R3 |
| RT20: Quick-commerce delivered expired curd/bread | complaint | customer – care | disgusted->refund | urban | anchor only, no share | R3 |
| RT21: Rider asks customer to come down to the gate in rain | casual/negotiation | rider – customer | tense->polite compromise | urban high-rise | DESIGN | design |
| RT22: Combo order missing charger / accessory | complaint | customer – care | annoyed->part shipped | all | missing 3.9% | R1 |
| RT23: Branded shoes look fake; asking how to verify authenticity | complaint | customer – care / brand | suspicious->return | youth | counterfeit 3.1% | R1 |
| RT24: Card debited for an order never placed / subscription auto-renewed | complaint | customer – care / bank | alarmed->dispute | all | debit w/o consent 2.5% | R1 |
| RT25: Free trial converted to paid membership; cancel option hidden | complaint/dark pattern | customer – care | angry->cancelled | urban | anchor only, no share | R4 |
| RT26: Price in cart rose at checkout (convenience/platform/handling fee) | complaint/dark pattern | customer – friend / care | annoyed->abandoned | all | anchor only, no share | R4 |
| RT27: Insurance/donation pre-ticked in cart (basket sneaking) | complaint | customer – care | irritated->refund | all | anchor only, no share | R4 |
| RT28: "Only 1 left" timer pressure; bought, then found the same price next day | storytelling | friend – friend | sheepish->laughing | students | anchor only, no share | R4 |
| RT29: Online pharmacy sent different generic/strength of medicine | complaint/safety | patient's son – pharmacy care | worried->replacement | elderly patients | pharmacy 3.9% of complaints | R3 |
| RT30: Prescription upload rejected; urgent medicine needed | complaint/urgent | caregiver – pharmacist | anxious->alternative | caregivers | anchor only, no share | R3 |
| RT31: Rural CSC operator ordered goods for villager, not delivered | complaint | villager – CSC VLE | distrustful->VLE escalates | rural | ~0.8% | R3 |
| RT32: TV-shopping "gold-plated" jewellery not as shown | complaint | viewer – teleshopping care | cheated->partial refund | elderly, homemakers | ~0.8% | R3 |
| RT33: Reseller (social commerce) customer complains to housewife-reseller about a fake saree | complaint/negotiation | buyer – reseller | angry->replacement | small towns, women resellers | DESIGN (cue: ~5.7% segment) | R3, design |
| RT34: Seller-side: small seller disputes a fake return (empty box returned) | complaint | seller – marketplace seller support | furious->claim | small sellers | DESIGN | design |
| RT35: Seller payout delayed, penalties for late dispatch during sale | complaint | seller – account manager | stressed->partial waiver | MSME sellers | DESIGN | design |
| RT36: ONDC order through a buyer app: who to complain to, seller app or buyer app | info/complaint | customer – buyer-app care | confused->redirected | early adopters | DESIGN | design |
| RT37: Kirana owner onboarding to an online network; asks about commission | info/negotiation | kirana owner – field sales | sceptical->trial | kirana | DESIGN | design |
| RT38: Kirana credit (khata) dispute at month end | negotiation | customer – kirana owner | defensive->settled | lower-middle class | DESIGN | design |
| RT39: Housewife haggling with sabziwala over tomato price spike | negotiation | buyer – vendor | sharp->friendly | homemakers | DESIGN | design |
| RT40: Bargaining at a weekly haat / Sarojini-type street market | negotiation | buyer – street vendor | playful->deal | students, women | DESIGN | design |
| RT41: Electronics shop: "online is ₹2,000 cheaper, match it?" | negotiation | customer – shop owner | firm->bundle offer | urban | DESIGN | design |
| RT42: No-cost EMI at checkout: interest shows on card statement | complaint/info | customer – card helpline | puzzled->learns about processing fee/GST | salaried | DESIGN | design |
| RT43: BNPL limit used by a child on parent's phone | complaint | parent – BNPL care | shocked->payment plan | families | DESIGN | design |
| RT44: Consumer-durable loan at store: asked for a signed blank cheque | info/advice | customer – friend | uneasy->advised | first-time borrowers | DESIGN | design |
| RT45: Exchange offer: old phone value cut at pickup for scratches | negotiation/complaint | customer – pickup agent | annoyed->accept or cancel | all | DESIGN | design |
| RT46: Furniture assembly not done after three slots | complaint | customer – service partner | angry->rescheduled | new homeowners | DESIGN | design |
| RT47: Gold coin bought online in Dhanteras sale; purity doubt | info/complaint | customer – jeweller friend | worried->hallmark check | festive | DESIGN | design |
| RT48: Supermarket billing MRP higher than shelf tag | complaint | customer – cashier/manager | indignant->corrected | urban | DESIGN | design |
| RT49: Carry-bag charge argument at mall store | complaint/debate | customer – cashier | irritated->paid | urban | DESIGN | design |
| RT50: Restaurant-mall: mandatory service charge refused | complaint/negotiation | customer – manager | assertive->removed | urban | DESIGN | design |
| RT51: Mobile shop refuses bill for warranty (cash sale) | complaint | customer – shop owner | suspicious->bill issued | small towns | DESIGN | design |
| RT52: Deciding which phone to buy in the Big Diwali sale (bank offer maths) | planning | friend – friend | excited->decision | youth | anchor only, no share | R5 |
| RT53: Family debate: buy fridge online now or wait for exchange mela at the local dealer | debate | spouses / parent-child | split->compromise | middle class | DESIGN | design |
| RT54: Teaching mother to order groceries and track a parcel on an app | teaching | adult child – parent | patient->empowered | elderly | DESIGN | design |
| RT55: Helping a parent set up UPI and verify the payee before paying | teaching | adult child – parent | anxious->confident | elderly | DESIGN | design |
| RT56: Friend's horror story: bought "iPhone" on a social-media page, got a brick | storytelling | friend – friend | shocked->lesson | youth | anchor only, no share | R7 |
| RT57: Colleagues compare quick-commerce delivery times and whether 10-minute delivery is ethical | debate | colleagues | casual->opinionated | urban professionals | DESIGN | design |
| RT58: Asking a neighbour which tailor/boutique to trust for wedding lehenga | advice | neighbour – neighbour | eager->recommendation | women | DESIGN | design |
| RT59: Planning the Diwali gift list and budget for staff and relatives | planning | spouse – spouse | stressed->organised | families, shop owners | DESIGN | design |
| RT60: Wedding shopping trip to Chandni Chowk / Surat: what to buy where | planning | mother – daughter | excited->plan | wedding families | DESIGN | design |
| RT61: Explaining the difference between MRP, discount and "deal price" to a cousin | teaching | cousin – cousin | curious->informed | teens | anchor only, no share | R4 |
| RT62: Reading reviews: are 5-star reviews fake; how to spot them | advice/debate | friends | sceptical->tips | youth | DESIGN | design |
| RT63: Shopkeeper and customer chat about how online sales hit local shops | casual | shopkeeper – regular customer | wistful->friendly | small town | DESIGN | design |
| RT64: Student wants a used laptop on an OLX-type marketplace; meeting the seller safely | advice/planning | student – senior | cautious->plan | students | DESIGN | design |
| RT65: Seller on classifieds asked to scan a QR code "to receive money" | fraud/teaching | seller – friend | confused->warned | all | DESIGN | design |
| RT66: Wholesale buyer negotiating a bulk rate with a distributor | negotiation | shop owner – distributor | businesslike->deal | small business | DESIGN | design |
| RT67: Returning a gift (wrong size) without the giver knowing | casual/storytelling | friends | awkward->laughing | youth | DESIGN | design |
| RT68: Rural customer asks the agent what "out for delivery" and "RTO" mean | info_query | customer – care | confused->informed | rural first-timers | DESIGN | design |
| RT69: Home-business owner asks a friend how to sell pickles online, GST and FSSAI | advice | aspiring seller – friend | hopeful->checklist | women entrepreneurs | DESIGN | design |
| RT70: Sales associate upselling extended warranty on a washing machine | negotiation | salesperson – customer | pushy->declined/accepted | families | DESIGN | design |
| RT71: Customer asks a pharmacist for a cheaper generic (Jan Aushadhi) | info/advice | customer – pharmacist | price-anxious->relieved | elderly, poor | DESIGN | design |
| RT72: Product recall/unsafe pressure cooker without an ISI mark; consumer awareness talk | info/teaching | neighbour – neighbour | surprised->careful | all | DESIGN | design |
| RT73: Filing an e-Daakhil consumer-commission case after NCH failed | advice/planning | consumer – lawyer friend | determined->steps | persistent complainants | DESIGN | design |
| RT74: Delivery executive's side: customer abusive over a late parcel | casual/storytelling | DE – fellow DE | tired->venting | gig workers | DESIGN | design |
| RT75: Gig worker asking the hub manager about an incentive cut during the sale | complaint/negotiation | DE – hub manager | aggrieved->partial | gig workers | DESIGN | design |
| RT76: Buying a school uniform/books set; school-mandated vendor overpricing | complaint/debate | parents | annoyed->collective protest | parents (April) | DESIGN | design |
| RT77: Customer asks a pandit/shop about authentic puja samagri online for a festival | info_query | customer – shopkeeper | unsure->bought | festive | DESIGN | design |
| RT78: Disability: visually impaired shopper asks care to read product details | service/accessibility | customer – care | patient->helped | divyang | DESIGN | design |
| RT79: Customer chat-bot loop; finally reaches a human and vents | complaint | customer – human agent | furious->calmer | all | poor service 7.4% | R1 |
| RT80: NRI sends gifts to parents in India; delivery to a remote village pincode fails | complaint/planning | NRI – care | frustrated->alternative | NRI | DESIGN | design |

### Travel and hospitality: RailMadad sub-heads and AirSewa surges set the vocabulary

For air, DGCA's August–October 2025 data gives **flight problems 42–46%, refunds 16–23%, baggage 15–19%, customer service 4–9%** ([DGCA Oct 2025](https://files.tijorifinance.com/india/company/210/633/DGCA-OCT25.pdf)). AirSewa and PACR received **42,122 complaints between 10 December 2025 and 27 March 2026** after the winter airline disruption ([Tribune](https://www.tribuneindia.com/news/india/amid-frequent-disruptions-flyers-filed-42000-plaints-in-3-5-months/)), and 64,641 grievances in January–June 2026. Baggage claims, delays, refunds and check-in disputes were the common types ([FPJ](https://www.freepressjournal.in/mumbai/airsewa-portal-receives-over-64000-grievances-in-first-half-of-2026-resolves-998)). Rail has category names rather than national shares. RailMadad heads include ticket refunds (counter, online, other), cleanliness (toilet, platform, waiting room), bed roll, electrical equipment and water, with 139 for security and medical emergencies ([RTI Wiki](https://righttoinformation.wiki/complaints/railway-complaint-railmadad); [NCEG PDF](https://nceg.gov.in/assets/pdf/6-Rail%20Madad.pdf)). The Pune division sample has **security on trains at about 22%**, then cleanliness, bedroll, punctuality and water at 8–10% each ([Punekar News](https://www.punekarnews.in/pune-rail-madad-logs-16835-complaints-in-4-months-emergency-responses-save-lives-onboard/)). **Cleanliness and bedroll complaints rose about 50% in October–November 2025 compared with September** ([The Week/PTI](https://www.theweek.in/wire-updates/national/2026/01/07/railway-asks-zones-to-firm-up-grievance-redressal-mechanism-as-cleanliness-complaints-rise-by-50.html)). There were 6,645 bad-food complaints in 2024-25, with fines in 1,341 cases ([Patrika](https://www.patrika.com/national-news/indian-railway-in-5-years-railways-received-more-than-19-thousand-complaints-about-bad-food-know-in-how-many-cases-fines-were-imposed-19810965)). Hotels, homestays, buses, tour packages and pilgrimages have no official complaint data, so those rows are design rows.

Source keys: V1 = RailMadad heads; V2 = festive cleanliness rise; V3 = bad-food complaints; V4 = Western Railway grievances ([FPJ](https://www.freepressjournal.in/amp/mumbai/mumbai-news-western-railway-tops-grievance-redressal-index-for-5th-year-complaint-rate-drops-despite-rise-in-passengers)); V5 = pantry-staff assaults ([Devdiscourse](https://www.devdiscourse.com/article/business/3850691-railway-assault-concerns-minister-addresses-parliament)); V7 = AirSewa volumes; V8 = transport-grievance tweet set ([GitHub](https://github.com/sohampoddar26/indian-transport-snam)); R4 = dark patterns (retail); prior = DGCA, the Pune RailMadad sample and CPGRAMS passport shares (above).

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| TV01: Flight cancelled at night after boarding pass; rebooking vs refund vs hotel | complaint/urgent | passenger – airline counter | furious->tired acceptance | business travellers | delay/cxl top (prior) | prior, V7 |
| TV02: Fog delay at Delhi, missed connecting international flight | complaint/urgent | passenger – transfer desk | panicked->rebooked | NRI, Dec–Jan | DESIGN | V7, design |
| TV03: Refund for a cancelled flight stuck as "credit shell" | complaint | passenger – airline care | annoyed->escalate to AirSewa | all | refunds (prior) | V7 |
| TV04: Bag not arrived on the belt; filing a PIR | complaint | passenger – baggage desk | anxious->tracking number | all | baggage (prior) | V7 |
| TV05: Bag arrived with a broken wheel/pilfered items | complaint | passenger – baggage desk | angry->claim form | all | anchor only, no share | V7 |
| TV06: Charged for 2 kg excess cabin baggage at gate | negotiation/complaint | passenger – ground staff | defensive->paid | first-time flyers | DESIGN | design |
| TV07: Web check-in seat "free" vs paid seat selection; family split | complaint | passenger – check-in | irritated->seat swap | families | DESIGN | R4, design |
| TV08: Wheelchair pre-booked but not at the aircraft door | complaint/accessibility | elderly passenger's son – airline | angry->apology | elderly, divyang | disability <5% (prior) | prior |
| TV09: Unaccompanied minor handover anxiety | service | parent – airline staff | anxious->reassured | families | DESIGN | design |
| TV10: Denied boarding (overbooking), compensation rules asked | complaint/info | passenger – duty manager | stunned->compensated | all | DESIGN | design |
| TV11: DigiYatra face scan not working, long queue | complaint/info | passenger – CISF/airport staff | impatient->manual entry | urban flyers | DESIGN | design |
| TV12: Infant food/milk allowed through security? | info_query | parent – security staff | worried->clear | parents | DESIGN | design |
| TV13: First flight ever: friend explains check-in, security, boarding | teaching | friend – first-time flyer | nervous->excited | migrants, rural | DESIGN | design |
| TV14: Name misspelt on ticket; name-change fee | complaint/negotiation | passenger – care | worried->fee waived | all | DESIGN | design |
| TV15: Fare doubled during Diwali/peak; debate on fare caps | debate | colleagues | angry->cynical | all | DESIGN (cue: fare <5% (prior)) | design |
| TV16: Train ticket waitlisted, chart prepared, auto-cancelled; TDR/refund query | complaint/info | passenger – IRCTC care | disappointed->refund timeline | all | refund head | V1 |
| TV17: Counter ticket refund after the train was cancelled due to fog | service | passenger – PRS counter | annoyed->refund | rural, elderly | refund–counter | V1 |
| TV18: Tatkal booking failing at 10 a.m.; money debited, no ticket | complaint | passenger – IRCTC/payment care | frantic->auto-refund | students, migrants | DESIGN | V1, design |
| TV19: Agent sold a Tatkal "confirmed" ticket that is fake/other's name | complaint/fraud | passenger – TTE | shocked->penalty | migrants | DESIGN | design |
| TV20: TDR filed for AC not working in 3A; refund rejected | complaint | passenger – IRCTC care | indignant->escalates | families | electrical head | V1 |
| TV21: Coach toilet dirty and no water mid-journey; RailMadad complaint | complaint | passenger – RailMadad 139 | disgusted->cleaner comes | all | cleanliness +50% Oct–Nov 25 | V1, V2 |
| TV22: Bedroll stained/torn; attendant asking for "tip" for a fresh one | complaint | passenger – coach attendant | annoyed->replaced | AC travellers | bed roll head | V1 |
| TV23: Pantry food stale; overcharged above menu rate | complaint | passenger – pantry manager | angry->refund/fine | all | 6,645 food complaints 24-25 | V3 |
| TV24: Pantry staff rude/physical altercation | complaint/urgent | passenger – RPF/139 | scared->action | all | 3 assaults 2025 | V5 |
| TV25: Unreserved passengers occupying reserved berth during Chhath rush | complaint | passenger – TTE | helpless->partial | festive travellers | security top in Pune (prior) | prior, V2 |
| TV26: Woman travelling alone harassed; calls 139 / Meri Saheli team | urgent | woman – RPF helpline | frightened->safe | women | anchor only, no share | V1 |
| TV27: Co-passenger medical emergency, doctor needed at next station | urgent | passenger – 139 | panic->doctor boarded | all | medical via 139 | V1 |
| TV28: Hawkers and transgender beggars demanding money | complaint | passenger – RPF | uneasy->cleared | all | hawkers (WR) | V4 |
| TV29: Train running 6 hours late; asks for platform/arrival info | info_query | passenger – enquiry 139 | impatient->informed | all | DESIGN (cue: punctuality (prior)) | design |
| TV30: Elderly couple asks how to get lower-berth quota / senior concession | info_query | elderly – booking clerk | unsure->booked | elderly | DESIGN | design |
| TV31: Divyang concession card process | info_query | divyang passenger – station staff | frustrated->guided | divyang | DESIGN | design |
| TV32: Lost bag on train; lost-and-found at the destination | complaint | passenger – GRP/station master | distraught->FIR | all | DESIGN | design |
| TV33: Vande Bharat: meal opted but not served; or delay of a "premium" train | complaint | passenger – onboard staff | irritated->snack | urban | DESIGN | design |
| TV34: Station retiring room/dormitory booking query | info_query | passenger – enquiry | curious->booked | budget travellers | DESIGN | design |
| TV35: Platform ticket/UTS app teaching | teaching | grandson – grandfather | slow->done | elderly | DESIGN | design |
| TV36: Exam travel: student going for NEET/UPSC to another city, trains full | planning | student – parent | stressed->bus plan | students (May–June) | DESIGN | design |
| TV37: Migrant worker going home for Holi/Chhath, general-coach queue tips | casual/advice | migrant – fellow worker | anxious->strategy | migrants | DESIGN | V2, design |
| TV38: Inter-state bus: seat sold twice by aggregator | complaint | passenger – bus conductor/app care | angry->standing/refund | students | DESIGN | V8, design |
| TV39: Private sleeper bus breakdown at night on highway | complaint/urgent | passenger – operator | scared->replacement bus | all | DESIGN | design |
| TV40: Bus operator changed boarding point without notice | complaint | passenger – operator | confused->new pickup | all | DESIGN | design |
| TV41: Cab cancelled at airport late night, surge 3x | complaint | rider – app support | stranded->prepaid taxi | women, travellers | anchor only, no share | V8 |
| TV42: Driver asks to "cancel the trip and pay cash offline" | negotiation/complaint | rider – driver | uneasy->refused | urban | DESIGN | design |
| TV43: Auto driver refusing meter; haggling | negotiation | passenger – auto driver | irritated->deal | all | DESIGN | design |
| TV44: Left phone in cab; recovering via support | complaint | rider – support / driver | panicked->returned | all | DESIGN | design |
| TV45: Driver safety complaint: rash driving, phone use | complaint | rider – support | scared->driver flagged | women | anchor only, no share | V8 |
| TV46: Hotel room not as shown in photos (no window, damp) | complaint | guest – front desk | disappointed->room change | families | DESIGN | design |
| TV47: OTA booking confirmed but hotel says no reservation at check-in | complaint/urgent | guest – front desk – OTA | shocked->alternate hotel | all | DESIGN | design |
| TV48: Unmarried couple denied check-in with local ID | complaint/info | couple – front desk | embarrassed->refused | young couples | DESIGN | design |
| TV49: Early check-in request after an overnight train | negotiation | guest – front desk | tired->paid half-day | all | DESIGN | design |
| TV50: Homestay host in hills: water/heating not working in winter | complaint | guest – host | cold->heater brought | urban tourists | DESIGN | design |
| TV51: Wedding block booking: rooms short by 6 on the day | complaint/negotiation | bride's father – banquet manager | panicked->partner hotel | wedding season | DESIGN | design |
| TV52: Guest asks concierge for a safe local taxi and a vegetarian restaurant | info_query | guest – concierge | curious->helped | families | DESIGN | design |
| TV53: Foreign tourist asks about C-form/passport registration at the homestay | info_query | foreign guest – host | confused->clear | foreign tourists | DESIGN | design |
| TV54: Tour package: itinerary changed, cheaper hotel substituted | complaint | traveller – tour operator | betrayed->partial refund | families, elderly | DESIGN | design |
| TV55: Char Dham yatra registration and helicopter ticket scam site | complaint/fraud | pilgrim – cyber helpline / son | cheated->reported | elderly pilgrims | DESIGN | design |
| TV56: Kedarnath route closed by landslide; stuck at Sonprayag | urgent/info | pilgrim – police/SDRF / family | scared->waiting | pilgrims (monsoon) | DESIGN | design |
| TV57: Vaishno Devi/Tirupati darshan slot booking help | info/teaching | grandchild – grandparent | eager->booked | elderly | DESIGN | design |
| TV58: Planning a Kumbh/Magh Mela trip: tent city, crowd safety, trains | planning | family members | excited->worried->plan | pilgrims | DESIGN | design |
| TV59: Lost family member in a mela crowd; khoya-paya centre | urgent | relative – mela police booth | panic->reunited | rural pilgrims | DESIGN | design |
| TV60: Amarnath yatra medical certificate and registration | info_query | pilgrim – bank/registration desk | confused->guided | pilgrims | DESIGN | design |
| TV61: Passport appointment rescheduled; police verification delayed | complaint | applicant – PSK helpline | anxious->awaits | students, workers | delay 43.5% (prior) | prior |
| TV62: Tatkal passport for an urgent foreign trip (medical/funeral) | info/urgent | applicant – PSK officer | stressed->docs list | NRI families | DESIGN | design |
| TV63: Visa rejected for a student; consultant fees lost | complaint/storytelling | student – parent / consultant | devastated->plan B | students | DESIGN | design |
| TV64: Friend explains Schengen visa documents and bank statement | teaching/advice | friend – friend | overwhelmed->checklist | first-time international | DESIGN | design |
| TV65: Gulf-bound worker: ECR/emigration check and recruiting-agent fee worries | advice/info | migrant – Protector of Emigrants/relative | worried->informed | blue-collar migrants | DESIGN | design |
| TV66: Haj/Umrah package doubts and tour-operator trust | planning/advice | family members | devout->cautious | Muslim families | DESIGN | design |
| TV67: Family planning a summer holiday: Goa vs Kashmir vs a hill station, budget | planning/debate | family dinner talk | excited->compromise | middle class (Apr–May) | DESIGN | design |
| TV68: Friends planning a Ladakh bike trip: permits, AMS, fuel | planning | friend – friend | adventurous->cautious | youth | DESIGN | design |
| TV69: Colleague recounts a nightmare flight delay story | storytelling | colleagues | dramatic->laughing | urban | DESIGN | design |
| TV70: Neighbours swapping tips on the cheapest day to book flights | casual/advice | neighbours | curious->tips | middle class | DESIGN | design |
| TV71: Grandparents' first trip to see son abroad: long-haul flight teaching | teaching | son – parents (video call) | nervous->ready | elderly, NRI parents | DESIGN | design |
| TV72: Debate: train vs flight vs Vande Bharat for Delhi–Varanasi | debate | friends | opinionated->decision | all | DESIGN | design |
| TV73: Monsoon trip: is it safe to go to Konkan/Kerala in July | advice | traveller – local friend | eager->warned | urban tourists | DESIGN | design |
| TV74: Couple planning a honeymoon on a budget; EMI on a tour package? | planning/advice | couple | dreamy->practical | newlyweds | DESIGN | design |
| TV75: School trip permission and safety questions | info/planning | parent – teacher | worried->reassured | parents | DESIGN | design |
| TV76: Travel insurance claim for a missed flight / medical abroad | complaint/info | traveller – insurer | stressed->docs | NRI, tourists | DESIGN | design |
| TV77: Forex card blocked abroad; calls the bank from a hotel | urgent | traveller – bank | panic->unblocked | international travellers | DESIGN | design |
| TV78: Guide at a heritage site negotiating fee with tourists | negotiation | guide – tourists | eager->agreed | tourists | DESIGN | design |
| TV79: Houseboat/shikara operator haggling in Srinagar | negotiation | tourist – operator | wary->deal | tourists | DESIGN | design |
| TV80: Driver hired for a 7-day Rajasthan trip: night halt allowance argument | negotiation | tourist – driver | tense->settled | families | DESIGN | design |
| TV81: Hotel staff side: front-desk colleagues share a story about a demanding guest | casual/storytelling | staff – staff | tired->laughing | hospitality workers | DESIGN | design |
| TV82: IRCTC tour package (Bharat Gaurav train) enquiry for elderly parents | info_query | son – IRCTC tourism | curious->booked | elderly | DESIGN | design |
| TV83: Airline pet travel rules query | info_query | pet owner – airline care | anxious->rules clear | urban | DESIGN | design |
| TV84: Lost passport abroad; embassy emergency certificate | urgent | traveller – Indian embassy | panic->procedure | travellers | DESIGN | design |
| TV85: Online booking for a Goa hotel turns out to be a fake listing | complaint/fraud | traveller – cyber cell / friend | shocked->reported | youth | DESIGN | design |
| TV86: Post-trip: friend asks for honest review and photos; recommendation | casual | friends | nostalgic->recommending | all | DESIGN | design |

### Agriculture: the KCC log shows scheme queries doubling to 22.6%

Agriculture is the only domain with a large body of real queries. A new analysis of the **1,000,000-row Hugging Face KCC mirror** (records from 2009 to May 2024; 617 crops, 690 districts, 144 query-type codes) gives these shares: **weather 34.2%, plant protection 20.0%, government schemes 10.6%, nutrient management 3.7%, fertiliser 3.5%, cultural practices 3.4% and market information 3.1%** ([KCC HF mirror](https://huggingface.co/datasets/Omegaindebt/Kisan_Call_Centre_Transcripts)). From 2022 the mix shifts. **Government schemes rise to 22.6%**, and within scheme queries **PM-KISAN is 44.0%** and instalment or status questions are 15.8%. Animal husbandry is **0.96%** and fisheries **0.18%**, because those calls go to separate vet and fisheries channels. A 2,000-hour set should up-weight them on purpose. The tail is rich and countable: tissue culture 1,702; organic farming 1,147; post-harvest preservation 336; "power, roads etc." 323; mushroom 160; beekeeping 56; seaweed 5. Keyword counts include e-NAM/mandi 15,414, hail/frost 1,847, locust 289 and wild animals 198. An important caveat: QueryText is a call-centre agent's summary (mean 38 characters), not the farmer's own words, so it supplies slots (crop, chemical, dose, mandi, helpline number) but not spoken phrasing. The full KCC repository holds about 34M records, so the mirror is a subset ([KisanQRS](https://arxiv.org/html/2411.08883v1)). AIKosh lists the dataset under the Open Government License–India ([AIKosh](https://aikosh.indiaai.gov.in/home/datasets/details/kisan_call_centre_kcc_transcripts_of_farmers_queries_and_answers.html)). Non-helpline farmer talk (mandi banter, spouse planning, stubble debates) has no source and is design.

Source keys: KCC-HF = the 1M-row analysis of the HF mirror (share = % of all rows, or % within a parent type); KisanQRS = [arXiv 2411.08883](https://arxiv.org/html/2411.08883v1); design + KCC-HF = a design situation with a KCC keyword count as its cue.

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| AG01: Will it rain in next 3 days, should I spray / irrigate / harvest | info_query | farmer – KCC FTA | anxious->reassured | smallholder | Weather 34.2% | KCC-HF |
| AG02: Monsoon onset late, when to sow soybean/cotton | advice | farmer – KCC FTA | worried->planful | rainfed farmer | Sowing Time & Weather 0.7% | KCC-HF |
| AG03: Caterpillar / fall armyworm in maize, which spray and dose | advice | farmer – KCC FTA | alarmed->calmer | smallholder | Plant Prot. 20.0% | KCC-HF |
| AG04: Pink bollworm in cotton despite Bt seed | advice | farmer – KCC FTA | frustrated->resigned | cotton farmer (Vidarbha/Punjab) | (in Plant Prot.) | KCC-HF / KisanQRS |
| AG05: Yellow leaves / virus in tomato or chilli | advice | farmer – KCC FTA | puzzled->informed | vegetable grower | (in Plant Prot.) | KCC-HF |
| AG06: Blast in paddy, carbendazim vs propiconazole | advice | farmer – KCC FTA | anxious->clear | paddy farmer | (in Plant Prot.) | KCC-HF |
| AG07: Gap between insecticide and fungicide sprays; tank-mixing | info_query | farmer – KCC FTA | unsure->confident | smallholder | (in Plant Prot.) | KCC-HF |
| AG08: Spray did not work, suspects fake pesticide | service/complaint | farmer – agro-dealer / KVK | angry->determined | smallholder | fake/spurious 32 hits | KCC-HF |
| AG09: Urea dose at 18–21 days with irrigation in wheat | advice | farmer – KCC FTA | neutral->satisfied | wheat farmer (Punjab/Haryana/UP) | Nutrient 3.7% | KCC-HF |
| AG10: DAP not available at society, alternatives (SSP+urea) | service/complaint | farmer – KCC FTA / cooperative | irritated->partly relieved | smallholder | Fertilizer 3.5% | KCC-HF |
| AG11: Which mustard variety (Pusa Bold, RH-725) for my area | info_query | farmer – KCC FTA | curious->decided | Rajasthan/Haryana farmer | Varieties 1.9% | KCC-HF |
| AG12: Seed rate, spacing, duration and yield of onion — all in one call | info_query | farmer – KCC FTA | neutral->satisfied | first-time crop switcher | Cultural 3.4% | KCC-HF |
| AG13: Weeds in wheat (Phalaris), which herbicide and when | advice | farmer – KCC FTA | annoyed->informed | wheat farmer | Weed 1.5% | KCC-HF |
| AG14: Today's modal price of gram in Karanja mandi | info_query | farmer – KCC FTA | hopeful->disappointed or pleased | smallholder | Market 3.1% | KCC-HF |
| AG15: Documents for registering paddy for sale in mandi / procurement | info_query | farmer – KCC FTA / mandi office | confused->clear | paddy farmer | MSP/procurement ~1k hits | KCC-HF |
| AG16: PM-KISAN instalment not received | service/complaint | farmer – PM-KISAN helpline | anxious/angry->told to visit CSC | smallholder, elderly | GovSchemes×PM-KISAN 44% of 10.6% | KCC-HF |
| AG17: PM-KISAN eKYC failing, OTP not coming to old number | service/complaint | farmer – CSC operator | frustrated->resolved | elderly farmer | eKYC 1.1% of GovSchemes | KCC-HF |
| AG18: PM-KISAN registration technical error, whom to contact | service/complaint | farmer – agri dev. officer / lekhpal | confused->directed | tenant / small farmer | GovSchemes | KCC-HF |
| AG19: PMFBY claim after excess rain damaged soybean | service/complaint | farmer – insurance company / KCC | distressed->uncertain | soybean farmer (MP/Maharashtra) | Crop Ins. 0.5%; relief query seen | KCC-HF |
| AG20: Kisan Credit Card renewal / limit increase | service/complaint | farmer – bank branch | impatient->accepting | landowner farmer | Credit 0.23%; KCC 1.8% of GovSchemes | KCC-HF |
| AG21: PM-KUSUM solar pump subsidy application status | info_query | farmer – state agri dept | hopeful->waiting | irrigated farmer | KUSUM 1.3% of GovSchemes | KCC-HF |
| AG22: MahaDBT seed-scheme eligibility for a second crop | info_query | farmer – KCC FTA | unsure->clear | Maharashtra farmer | GovSchemes | KCC-HF |
| AG23: Soil health card: how to read N-P-K values | teaching | farmer – KVK scientist | puzzled->understood | smallholder | Soil Health Card 0.04% | KCC-HF |
| AG24: Where to get a soil sample tested | info_query | farmer – KCC FTA | neutral->planful | smallholder | Soil Testing 0.32% | KCC-HF |
| AG25: Tractor / rotavator subsidy under SMAM | info_query | farmer – agri dept | hopeful->informed | young farmer | Mechanization 0.47% | KCC-HF |
| AG26: Drip / sprinkler subsidy and installation | advice | farmer – horticulture officer | curious->decided | orchard / vegetable grower | Micro-irrigation 0.1% | KCC-HF |
| AG27: Hailstorm flattened wheat, will compensation come | service/complaint | farmer – patwari / KCC | devastated->slightly hopeful | wheat farmer (MP/Rajasthan) | hail/frost 1,847 hits | KCC-HF |
| AG28: Frost warning, how to protect potato / mustard tonight | emergency | farmer – KCC FTA | urgent->calmer | potato/mustard grower | (Weather, Dec–Jan) | KCC-HF |
| AG29: Locust swarm sighted, what to do | emergency | farmer – KCC / agri officer | panic->organised | Rajasthan/Gujarat farmer | locust 289 hits (2020 wave) | KCC-HF |
| AG30: Nilgai / wild boar / monkeys eating crop | advice | farmer – KCC FTA / forest dept | exasperated->some ideas | UP/MP/Himachal farmer | 198 hits | KCC-HF |
| AG31: Wheat grain storage pests despite malathion | advice | farmer – KCC FTA | puzzled->informed | smallholder | Storage 330 | KCC-HF |
| AG32: Cold storage booking for potato | info_query | farmer – cold storage owner | anxious->deal struck | potato grower (UP/WB) | Cold Storage 84 | KCC-HF |
| AG33: Mushroom farming start-up, spawn source | planning | youth – KVK | eager->planful | rural youth / women SHG | Mushroom 160; 1,159 hits | KCC-HF |
| AG34: Beekeeping boxes and honey sale | planning | farmer – KVK / NBB | curious->motivated | small farmer | Beekeeping 56; bee 260 hits | KCC-HF |
| AG35: Banana tissue-culture plants, where genuine | info_query | farmer – horticulture dept | wary->confident | banana grower | Tissue culture 1,702 | KCC-HF |
| AG36: Old mango orchard rejuvenation | advice | farmer – horticulture scientist | nostalgic->hopeful | elderly orchard owner | 30 | KCC-HF |
| AG37: Floriculture: marigold timing for Diwali / Dussehra market | planning | farmer – KVK | excited->planful | peri-urban farmer | Floriculture 166 | KCC-HF |
| AG38: Medicinal / aromatic crop (mint, lemongrass) buy-back worry | advice | farmer – CIMAP-type expert | sceptical->cautious | farmer diversifying | 140 | KCC-HF |
| AG39: Cow repeat breeding, not conceiving | advice | dairy farmer – veterinarian | worried->hopeful | dairy, women farmer | Breeding 662 | KCC-HF |
| AG40: Retained placenta after calving | emergency | dairy farmer – vet (phone) | panic->calmer | dairy | Disease Mgmt 2,158 | KCC-HF |
| AG41: HS & BQ vaccination missed when vaccinator came | service/complaint | livestock keeper – AH dept | annoyed->rescheduled | pastoralist | Disease Reporting 451 | KCC-HF |
| AG42: How to raise milk yield; feed and mineral mix | advice | dairy farmer – vet | curious->informed | dairy | Dairy Prod. 1,437 | KCC-HF |
| AG43: Azolla as green fodder | teaching | farmer – KVK | curious->keen | dairy, women farmer | Nutrition 620 | KCC-HF |
| AG44: Goat shed height and design | planning | farmer – AH officer | neutral->planful | goat farmer, tribal | Cattle shed 485 | KCC-HF |
| AG45: Backyard chicken with nasal discharge (CRD) | advice | poultry keeper – vet | worried->informed | women, tribal | Poultry 920 | KCC-HF |
| AG46: Duck / turkey / rabbit rearing information | info_query | farmer – AH dept | curious->informed | NE/Kerala/tribal | Duck 127, Rabbit 73, Turkey 45 | KCC-HF |
| AG47: Pig farming loan and breed | planning | farmer – bank / AH dept | hopeful->cautious | NE/tribal | Piggery etc. 722; Credit 346 | KCC-HF |
| AG48: Dairy entrepreneurship scheme / NABARD contact | info_query | aspiring dairy entrepreneur – NABARD | eager->directed | rural youth | AH Credit 346 | KCC-HF |
| AG49: Lumpy skin disease in village cattle (2022) | emergency | farmer – vet | scared->informed | dairy (Rajasthan/Gujarat) | 28 hits (low, likely under-labelled) | KCC-HF |
| AG50: Fish dying in pond after cloudy days (oxygen) | emergency | fish farmer – fisheries officer | panic->action plan | fish farmer | Pond Mgmt 600 | KCC-HF |
| AG51: Stocking density for a 0.14 ha pond | advice | fish farmer – KCC | neutral->clear | new fish farmer | Pond Mgmt 600 | KCC-HF |
| AG52: Fish feed formulation / cost | advice | fish farmer – fisheries officer | worried about cost->planful | inland fishery | Nutrition 164 | KCC-HF |
| AG53: Fingerlings source (Mission Fingerling) | info_query | fish farmer – fisheries dept | neutral->directed | inland | Fingerling 98 | KCC-HF |
| AG54: Freshwater pearl / ornamental fish side-business | planning | youth – fisheries expert | curious->sceptical | youth | 46 / 64 | KCC-HF |
| AG55: Shrimp pond salinity / white-spot worry | advice | aqua farmer – expert | worried->informed | AP/Odisha coastal | Coastal aquaculture 50 | KCC-HF |
| AG56: Fisherman asks about cyclone warning, harbour closure | emergency | fisherman – fisheries/IMD helpline | anxious->resigned | marine fisher | Harbours 5 (tail) | KCC-HF |
| AG57: Seaweed cultivation idea | info_query | coastal woman SHG – expert | curious->interested | coastal women | Seaweed 5 (rare) | KCC-HF |
| AG58: Farmer fair (Kisan Mela) dates at an agri university | info_query | farmer – KCC | curious->planful | progressive farmer | Training 0.36% | KCC-HF |
| AG59: Power cut / transformer burnt during irrigation | service/complaint | farmer – electricity lineman / KCC | angry->waiting | irrigated farmer | "Power, Roads etc." 323 | KCC-HF |
| AG60: Organic / natural farming conversion, jeevamrut recipe | teaching | farmer – NGO trainer | curious->motivated | smallholder | Organic 1,147; 994 hits | KCC-HF |
| AG61: Two farmers at the mandi compare onion rates and whether to hold stock | casual | farmer – farmer | grumbling->laughing | onion farmers (Nashik) | DESIGN | design |
| AG62: Son shows father how to check mandi prices on the e-NAM / Kisan app | teaching | son – father | impatient/sceptical->impressed | young + elderly farmer | DESIGN | design |
| AG63: Neighbours debate switching paddy to maize/pulses to save water | debate | farmer – farmer | stubborn->thoughtful | Punjab/Haryana | DESIGN | design |
| AG64: Wife and husband plan what to do with the PM-KISAN instalment | planning | spouse – spouse | practical->agreed | smallholder couple | DESIGN | design |
| AG65: Women SHG members discuss starting a goat or mushroom unit together | planning | SHG member – SHG member | excited->cautious | women farmers | DESIGN | design |
| AG66: Grandfather tells grandson about the famine/drought year | storytelling | elder – grandchild | nostalgic->reflective | elderly | DESIGN | design |
| AG67: Friends argue whether drone spraying is worth hiring | debate | farmer – farmer | sceptical->curious | progressive farmer | DESIGN (cue: drone 17 hits (emerging)) | design + KCC-HF |
| AG68: Village chat about the new seed variety a neighbour got a bumper yield from | casual | farmer – farmer | envious/curious->wants seed | smallholder | DESIGN | design |
| AG69: Stubble burning: fine vs Happy Seeder, two farmers argue | debate | farmer – farmer | defensive->grudging | Punjab/Haryana | DESIGN (cue: parali 29 hits) | design + KCC-HF |
| AG70: Tenant farmer asks landowner about the crop-share after loss | persuasion | tenant – landowner | anxious->compromise | tenant / landless | DESIGN | design |
| AG71: Agri student (B.Sc Ag) on internship explains IPM to a farmer | teaching | student – farmer | eager->mutual respect | rural youth | DESIGN | design |
| AG72: Moneylender vs KCC loan: brother advises sister-in-law | advice | relative – relative | worried->relieved | women farmer | DESIGN | design |
| AG73: Dairy farmer and milk-collection centre man argue about fat% reading | service/complaint | farmer – dairy cooperative staff | suspicious->unconvinced | dairy | DESIGN | design |
| AG74: Tribal farmer asks forest guard about collecting mahua / tendu | info_query | tribal farmer – forest official | wary->informed | tribal | DESIGN | design |
| AG75: Apple grower in Himachal discusses scab and hail nets with neighbour | casual | grower – grower | worried->problem-solving | hill farmer | DESIGN (cue: Apple 5,763 rows) | design + KCC-HF |
| AG76: NE farmer (Meghalaya) asks about ginger or turmeric price/marketing | info_query | farmer – KCC | hopeful->informed | NE smallholder | NE states <1k rows (rare) | KCC-HF |
| AG77: Farmer calls FPO about joint purchase of seed and inputs | planning | farmer – FPO CEO | interested->signed up | smallholder | DESIGN | design |
| AG78: Daughter returning from city explains crop insurance enrollment to mother | teaching | daughter – mother | confused->confident | women farmer | DESIGN | design |

### Education: general queries outnumber ragging complaints a hundred to one

Education has grievance categories and a few volumes, but **no open corpus of real Indian student or parent conversations** under a usable licence. The open HF sets are exam papers ([jee-neet-benchmark](https://huggingface.co/datasets/Parth1700/jee-neet-benchmark)). The anti-ragging helpline gets **about 300 general enquiries a day against 3–4 serious complaints**. It logged 1,240 alleged cases from January 2023 to April 2024, against 858 the year before ([FPJ](https://www.freepressjournal.in/education/fpj-exclusive-45-rise-in-ragging-cases-in-202324-ugc-pledges-safe-learning-environment)). Ragging complaints rose from 655 to 1,369 over four years ([Careers360](https://news.careers360.com/ragging-cases-double-4-yrs-1369-uttar-pradesh-most-757-in-2026-national-anti-ragging-helpline-undertaking-ugc-notice-117-colleges/amp)), and nearly half of 51 ragging-linked deaths (2022–24) were in medical colleges ([Newslaundry](https://www.newslaundry.com/2025/04/13/2025/03/25/51-ragging-related-deaths-from-2022-to-2024-nearly-half-in-medical-colleges-study)). UGC's Fee Nivaran cell resolved about 4,250 complaints, refunding ₹25.51 crore ([Careers360](https://news.careers360.com/ugcs-fee-nivaran-cell-resolves-over-4250-complaints-refunds-rs-2551-crore-students)). UGC's 2024 policy required full refunds for cancellations up to 30 September 2024 ([Careers360](https://news.careers360.com/ugc-asks-colleges-universities-refund-students-fee-comply-policy-2024-25-admissions)). Under Maharashtra's RTE 25% quota, **only 54,690 of 93,009 allotted children had confirmed admission**, and parents report verification queues and schools turning children away ([FPJ](https://www.freepressjournal.in/education/maharashtra-parents-face-hurdles-in-rte-admissions)). These rows cover admissions, exams, hostels, fees and family decisions. They do not cover subject Q&A tutoring, so they should not overlap an existing QnA-education set.

Source keys: FPJ, Careers360, Deccan Herald ([DH](https://www.deccanherald.com/india/karnataka/bengaluru/schools-mislead-parents-admissions-rte-2170138)), Newslaundry and UGC Regs 2023 ([PDF](https://thc.nic.in/Central%20Governmental%20Regulations/University%20Grant%20Commission%20(Redressal%20of%20Grievances%20of%20Students)%20Regulations,%202023.pdf)) as linked above.

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| ED01: RTE 25% lottery: child selected but school refuses admission | service/complaint | parent – school office | hopeful->angry->escalating | low-income parent | 41% of MH allottees not confirmed | FPJ |
| ED02: RTE verification committee rejects income certificate | service/complaint | parent – verification officer | anxious->pleading | EWS parent | anchor only, no share | FPJ / Careers360 |
| ED03: RTE document discrepancy: Aadhaar address ≠ residence proof | service/complaint | parent – education dept helpdesk | confused->told to re-apply | EWS parent | 4 of 6,192 rejected (Delhi) | Careers360 |
| ED04: RTE school demands "uniform/books" fees despite free seat | service/complaint | parent – principal | indignant->standoff | EWS parent | anchor only, no share | Deccan Herald (misleading) |
| ED05: Which nearby school is in RTE list, distance rule | info_query | parent – neighbour/helpdesk | unsure->clear | parent | DESIGN | design |
| ED06: Nursery admission age cut-off; child born after date | info_query | parent – school office | anxious->disappointed | urban parent | DESIGN | design |
| ED07: Transfer certificate withheld for unpaid fees | service/complaint | parent – school accounts | angry->negotiating | parent | DESIGN | design |
| ED08: Mid-session school transfer after job relocation | planning | parent – new school admissions | stressed->relieved | transferable-job parent | DESIGN | design |
| ED09: Fee hike mid-year; parents' WhatsApp group anger | debate | parent – parent | outraged->organising | middle-class parents | DESIGN | design |
| ED10: Board exam admit card error (name spelling / photo) | service/complaint | student – school exam cell | panicked->fixed | Class 10/12 | DESIGN | design |
| ED11: Board exam centre far away, transport worry | info_query | parent – school | worried->planful | rural student | DESIGN | design |
| ED12: Missed board exam due to illness, supplementary exam | advice | student – teacher | devastated->hopeful | Class 10/12 | DESIGN | design |
| ED13: Re-evaluation / photocopy of answer sheet after low marks | service/complaint | student – board helpline | upset->waiting | Class 12 | DESIGN | design |
| ED14: Result-day anxiety, parents comparing marks | casual | parent – relative | tense->mixed | family | DESIGN | design |
| ED15: Exam stress helpline call before boards | advice | student – counsellor | overwhelmed->steadier | adolescent | DESIGN | design |
| ED16: Two classmates plan a revision timetable for boards | planning | student – student | anxious->motivated | Class 10 | DESIGN | design |
| ED17: Senior explains how to read the JoSAA choice-filling list | teaching | senior – junior | confused->clear | JEE aspirant | DESIGN | design |
| ED18: JoSAA seat allotted to a lower-preference branch, float vs freeze | advice | student – parent – senior | torn->decided | JEE aspirant | DESIGN | design |
| ED19: NEET UG MCC counselling: security deposit, round 2 upgrade | info_query | aspirant – MCC helpdesk | anxious->informed | NEET aspirant | DESIGN | design |
| ED20: NEET result controversy / re-test rumour, friends discuss | casual | aspirant – aspirant | anxious->cynical | NEET aspirant | DESIGN | design |
| ED21: CUET UG: wrong subject chosen in form, correction window | service/complaint | student – NTA helpdesk | panicked->relieved/not | CUET aspirant | DESIGN | design |
| ED22: CUET score normalisation explained by a teacher | teaching | teacher – student | confused->understood | CUET aspirant | DESIGN | design |
| ED23: DU CSAS preference order, college vs course debate | debate | student – parent | stubborn->compromise | Class 12 | DESIGN | design |
| ED24: Drop year for JEE/NEET: father vs child | debate | parent – child | emotional->tentative agreement | aspirant | DESIGN | design |
| ED25: Kota coaching: mother calls son, he sounds low | advice | parent – child | worried->reassured | coaching student | DESIGN | design |
| ED26: Coaching institute won't refund after student quits | service/complaint | parent – coaching centre | angry->escalating | aspirant parent | DESIGN | design |
| ED27: Comparing two coaching centres (offline vs online) | advice | parent – parent | unsure->leaning | parent | DESIGN | design |
| ED28: College admission cancellation and fee refund before 30 Sep | service/complaint | student – college accounts | demanding->partial refund | UG student | Fee Nivaran: 4,250 complaints | Careers360 |
| ED29: University withholds original certificates after leaving | service/complaint | student – registrar | angry->UGC complaint | UG/PG student | named grievance (Reg. 2023) | UGC Regs 2023 |
| ED30: Filing complaint on UGC e-Samadhaan, friend helps | teaching | student – friend | frustrated->hopeful | student | anchor only, no share | Careers360 |
| ED31: Ragging in hostel: fresher calls anti-ragging helpline | emergency | fresher – helpline | scared->some relief | medical/engineering fresher | 3–4 serious/day | FPJ |
| ED32: General query to anti-ragging helpline (affidavit upload) | info_query | student – helpline | neutral->done | fresher | ~300 general/day | FPJ |
| ED33: Parent worried about ragging in son's medical college | advice | parent – warden | anxious->partly reassured | parent | nearly half of deaths in medical colleges | Newslaundry |
| ED34: Hostel room allotment / mess quality complaint | service/complaint | student – warden | annoyed->unresolved | hostel student | DESIGN | design |
| ED35: Girls' hostel curfew argument | debate | student – warden | defiant->tense | women student | DESIGN | design |
| ED36: NSP scholarship application rejected: "institute not verified" | service/complaint | student – NSP helpdesk / college nodal officer | anxious->directed | SC/ST/OBC/minority student | DESIGN | design |
| ED37: Post-matric scholarship delayed, fees due | service/complaint | student – social welfare office | stressed->waiting | SC/ST student | DESIGN | design |
| ED38: Scholarship hunting: friends share PM-YASASVI / state schemes | info_query | student – student | curious->listing options | low-income student | DESIGN | design |
| ED39: Education loan without collateral (Vidyalaxmi), bank visit | service/complaint | student/parent – bank officer | hopeful->asked for documents | middle-class family | DESIGN | design |
| ED40: Loan moratorium and EMI after graduation | advice | graduate – bank | worried->clearer | graduate | DESIGN | design |
| ED41: Online class: child's tablet time, parent–teacher call | advice | parent – class teacher | worried->agreed plan | primary parent | DESIGN | design |
| ED42: PTM: teacher tells parent child is falling behind in maths | advice | teacher – parent | defensive->cooperative | school parent | DESIGN | design |
| ED43: Parent asks teacher about bullying in class | service/complaint | parent – teacher | upset->action promised | school parent | DESIGN | design |
| ED44: Grandparent helps grandchild with fractions homework | teaching | grandparent – child | patient->satisfied | family | DESIGN | design |
| ED45: Older sibling explains photosynthesis for tomorrow's test | teaching | sibling – sibling | bored->got it | school student | DESIGN | design |
| ED46: Government school teacher calls absent student's parent (seasonal migration) | persuasion | teacher – parent | concerned->promise to send | rural / migrant family | DESIGN | design |
| ED47: Mid-day meal quality complaint | service/complaint | parent – headmaster | angry->assured | rural parent | DESIGN | design |
| ED48: Girl's family debates sending her to a college in the city | debate | daughter – parents | hopeful->conditional yes | rural girl | DESIGN | design |
| ED49: Tribal ashram-school student's homesickness call | storytelling | child – parent | sad->comforted | tribal | DESIGN | design |
| ED50: ITI / skill course choice: electrician vs fitter | advice | youth – ITI counsellor | unsure->decided | rural youth | DESIGN | design |
| ED51: Fake job-guarantee skill course, money lost | service/complaint | youth – consumer helpline | angry->resigned | youth | DESIGN | design |
| ED52: Apprenticeship stipend not paid | service/complaint | apprentice – training officer | frustrated->escalate | ITI apprentice | DESIGN | design |
| ED53: Distance / ODL degree validity (UGC-DEB recognised?) | info_query | working adult – university helpdesk | wary->reassured or alarmed | working adult | anchor only, no share | Careers360 (DEB mention) |
| ED54: Fake university list: cousin warns before admission | advice | relative – student | alarmed->grateful | student | DESIGN | design |
| ED55: Study abroad agent vs Indian college: family discussion | debate | student – parents | excited->financial worry | urban middle class | DESIGN | design |
| ED56: UPSC aspirant friends discuss optional subject choice | casual | aspirant – aspirant | curious->opinionated | civil-services aspirant | DESIGN | design |
| ED57: Aspirant's parent asks when he will "settle" after 3 attempts | debate | parent – aspirant | pressured->defensive | aspirant | DESIGN | design |
| ED58: SSC/railway exam result delay, aspirants vent | casual | aspirant – aspirant | frustrated->dark humour | govt-job aspirant | DESIGN | design |
| ED59: Exam paper leak news and re-exam, students discuss | casual | student – student | angry->resigned | aspirant | DESIGN | design |
| ED60: APAAR / ABC ID creation confusion at college | info_query | student – college office | confused->done | UG student | DESIGN | design |
| ED61: Credit transfer under NEP 4-year UG, exit options | teaching | faculty advisor – student | confused->clear | UG student | DESIGN | design |
| ED62: AICTE-approved status of a private engineering college | info_query | parent – AICTE helpline | suspicious->checked | parent | DESIGN | design |
| ED63: Placement cell: offer revoked by a company | service/complaint | student – TPO | shocked->advised | final-year student | DESIGN | design |
| ED64: Hostel student calls mother about fever and exams | casual | student – parent | low->comforted | hostel student | DESIGN | design |
| ED65: Disabled student requests a scribe / extra time | service/complaint | student – exam controller | anxious->granted | PwD student (rare) | DESIGN | design |
| ED66: Transgender student name change on certificates | service/complaint | student – registrar | determined->process explained | trans student (rare) | DESIGN | design |
| ED67: Adult literacy: daughter-in-law teaches mother-in-law to sign | teaching | young woman – elder | shy->proud | elderly woman | DESIGN | design |
| ED68: Retired teacher reminisces about the old board exam system | storytelling | elder – grandchild | nostalgic->amused | elderly | DESIGN | design |
| ED69: Language-medium switch (Marathi to English medium) debate | debate | parent – parent | anxious->undecided | parents | DESIGN | design |
| ED70: Tuition teacher fee negotiation for two siblings | persuasion | parent – tutor | polite->deal | parent | DESIGN | design |
| ED71: Student explains an AI tool for homework to a sceptical teacher | debate | student – teacher | eager->rules set | school/college | DESIGN | design |
| ED72: Village panchayat member and teacher plan a school library | planning | panchayat member – teacher | enthusiastic->planful | rural community | DESIGN | design |

### News and current affairs: WhatsApp forwards to elders are the only sourced theme

No Indian source measures which news topics people discuss with each other, so **all 70 news rows are design rows**. Some rest on a cited fact. The Reuters Digital News Report 2025 gives platform use for news, from a mainly English-speaking online sample: **YouTube 55%, WhatsApp 46%, Instagram 37%, Facebook 36%**. Smartphone-first viewing is overtaking reading, and creator-led news (for example Dhruv Rathee, with ~28M subscribers) was prominent during the general election ([Reuters Institute](https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2025/india)). WhatsApp is the second-largest news source and the biggest source of misleading information, and Indians are the biggest consumers of AI-generated news ([ThePrint](https://theprint.in/india/indians-biggest-consumers-of-ai-generated-news-most-comfortable-with-it-reuters-institute-report/2661648)). Fact-check conversations (a child correcting a parent's forward, or checking an old riot video) are therefore the best-anchored news situations. The other rows are tied to the event calendar: Budget on 1 February, RBI policy, monthly LPG and fuel price revisions, monsoon and cyclones, AQI, IPL, elections and results.

Source keys: Reuters DNR; FactDrill ([paper](https://cdn.iiit.ac.in/cdn/precog.iiit.ac.in/pubs/FactDrill_ICWSM2022_final_version.pdf)); AIKosh Health Myth-Fact ([AIKosh](https://aikosh.indiaai.gov.in/home/datasets/details/health_message_verifiers.html)); ThePrint; IndRegBias ([arXiv 2601.06477](https://arxiv.org/abs/2601.06477)); arXiv 2611.22987 (India–Pakistan discourse, [arXiv](https://arxiv.org/pdf/2611.22987)).

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| NW01: Tomato/onion price spike, what to cook this week | casual | spouse – spouse | grumbling->joking | household | DESIGN | design |
| NW02: LPG cylinder price change on the 1st of the month | casual | neighbour – neighbour | annoyed->resigned | homemaker | DESIGN | design |
| NW03: Petrol price and EV purchase debate | debate | colleague – colleague | opinionated->unconvinced | office worker | DESIGN | design |
| NW04: Budget day: did the income-tax slab change help me? | info_query | employee – CA friend | hopeful->calculating | salaried | DESIGN | design |
| NW05: Budget: father thinks it's good, son disagrees | debate | parent – child | heated->agree to disagree | family | DESIGN | design |
| NW06: Budget explained to grandmother (what's cheaper/costlier) | teaching | grandchild – elder | curious->amused | elderly | DESIGN | design |
| NW07: RBI repo rate change: home-loan EMI impact | info_query | borrower – bank friend | anxious->clearer | home-loan holder | DESIGN | design |
| NW08: GST rate change on a product, shopkeeper and customer | casual | shopkeeper – customer | irritated->accepting | small trader | DESIGN | design |
| NW09: Election: whom will you vote for, office lunch | debate | colleague – colleague | playful->tense->defused | urban worker | DESIGN | design |
| NW10: First-time voter asks how to find booth / voter ID | info_query | youth – sibling / BLO | unsure->ready | 18–19 voter | DESIGN | design |
| NW11: Name missing from voter list | service/complaint | voter – BLO / 1950 helpline | upset->form filed | voter | DESIGN | design |
| NW12: Exit polls vs results, friends make bets | casual | friend – friend | excited->gloating/sulking | youth | DESIGN | design |
| NW13: Local candidate's promises, village chaupal talk | debate | villager – villager | sceptical->cynical | rural elderly men | DESIGN | design |
| NW14: Women discuss a cash-transfer scheme announced before polls | casual | woman – woman | hopeful->doubtful | rural women | DESIGN | design |
| NW15: Forwarded WhatsApp "free recharge from govt" message | debate / fact-check | child – parent | gullible->convinced it's fake | elderly parent | anchor only, no share | Reuters DNR (WhatsApp misinformation) |
| NW16: Viral video of a riot: real or old? Friends check together | fact-check | friend – friend | alarmed->relieved/angry | youth | anchor only, no share | FactDrill (medium WhatsApp) |
| NW17: Health myth forward (garlic cures virus), daughter corrects mother | fact-check | daughter – mother | defensive->half-convinced | elderly | anchor only, no share | AIKosh Health Myth-Fact |
| NW18: Deepfake of a politician, colleagues argue | debate | colleague – colleague | shocked->wary | urban | DESIGN | design |
| NW19: AI-generated news anchor clip, is it real? | casual | friend – friend | curious->uneasy | youth | anchor only, no share | ThePrint (AI news) |
| NW20: Digital-arrest scam in the news, son warns father | advice | son – father | dismissive->alert | elderly | DESIGN | design |
| NW21: Bank fraud news, neighbour lost money, discuss safety | storytelling | neighbour – neighbour | shocked->cautious | middle-aged | DESIGN | design |
| NW22: Cricket: India loses final, fans argue about the captain | debate | friend – friend | heartbroken->blame | cricket fans | DESIGN | design |
| NW23: IPL auction prices, who's overpaid | casual | colleague – colleague | amused->competitive | youth | DESIGN | design |
| NW24: Women's cricket win, father and daughter celebrate | casual | father – daughter | ecstatic->inspired | family | DESIGN | design |
| NW25: Olympic/ Neeraj Chopra medal hopes, chai-stall talk | casual | stranger – stranger | proud->hopeful | men at tea stall | DESIGN | design |
| NW26: Cyclone warning on TV, family plans to stock up | planning | spouse – spouse | anxious->prepared | coastal family | DESIGN | design |
| NW27: Heatwave school closure, parents discuss | casual | parent – parent | relieved->work worry | urban parents | DESIGN | design |
| NW28: City flooding after heavy rain, colleagues swap commute stories | storytelling | colleague – colleague | frustrated->laughing | Mumbai/Bengaluru commuter | DESIGN | design |
| NW29: Delhi AQI 450, should we buy an air purifier | advice | spouse – spouse | worried->decided | NCR family | DESIGN | design |
| NW30: Landslide/cloudburst news, relatives call to check safety | emergency | relative – relative | panic->relief | hill-state family | DESIGN | design |
| NW31: Earthquake tremor felt, friends compare where they were | storytelling | friend – friend | shaken->joking | urban | DESIGN | design |
| NW32: Monsoon forecast "above normal", farmer and son discuss sowing | planning | farmer – son | hopeful->planful | farmer family | DESIGN | design (links to agriculture) |
| NW33: New traffic fine rules, cab driver and passenger | casual | driver – passenger | complaining->amused | cab driver | DESIGN | design |
| NW34: Metro fare hike, students complain | casual | student – student | annoyed->resigned | students | DESIGN | design |
| NW35: Pothole and civic body inaction, RWA meeting | planning | resident – RWA secretary | angry->petition plan | urban residents | DESIGN | design |
| NW36: Water-supply cut notice, neighbours coordinate tanker | planning | neighbour – neighbour | stressed->cooperative | apartment residents | DESIGN | design |
| NW37: Local municipal elections, ward candidate door-to-door | persuasion | candidate – resident | polite->non-committal | resident | DESIGN | design |
| NW38: Stray-dog court order debate | debate | neighbour – neighbour | heated->stalemate | urban | DESIGN | design |
| NW39: New Aadhaar/PAN linking deadline news, uncle panics | info_query | uncle – nephew | panicky->sorted | elderly | DESIGN | design |
| NW40: Rail accident news, family worried about upcoming trip | advice | parent – child | scared->reassured | travellers | DESIGN | design |
| NW41: India–Pakistan tension news, retired soldier and grandson | storytelling | elder – grandchild | serious->proud/worried | ex-serviceman family | anchor only, no share | arXiv 2611.22987 (topic exists) |
| NW42: Global war news and petrol / gold price fears | casual | friend – friend | anxious->speculating | investors | DESIGN | design |
| NW43: Gold price record, wedding-jewellery planning | planning | mother – daughter | shocked->budgeting | family planning wedding | DESIGN | design |
| NW44: Stock market crash headline, young investor panics | advice | young investor – experienced uncle | panic->hold | new SIP investor | DESIGN | design |
| NW45: Startup layoffs news, colleagues worry | casual | colleague – colleague | anxious->planning backups | IT employee | DESIGN | design |
| NW46: H-1B / US visa rule change, family abroad | casual | parent – NRI child (call) | worried->reassured | NRI families | DESIGN | design |
| NW47: Space mission (Chandrayaan/Gaganyaan) launch watching | casual | teacher – students | excited->proud | school | DESIGN | design |
| NW48: Supreme Court verdict explained by law-student cousin | teaching | cousin – family | confused->informed | family | DESIGN | design |
| NW49: New criminal laws (BNS) basics, constable and shopkeeper | teaching | police – citizen | curious->informed | small trader | DESIGN | design |
| NW50: Reservation policy news, heated debate between friends | debate | friend – friend | heated->strained | students | DESIGN | design |
| NW51: Language-row news (Hindi imposition), office debate | debate | colleague – colleague | defensive->understanding | multi-state office | anchor only, no share | IndRegBias (regional bias topic) |
| NW52: Regional stereotype in a viral post, friends from two states | debate | friend – friend | offended->apology | youth | anchor only, no share | IndRegBias |
| NW53: Celebrity death news, aunties discuss | casual | relative – relative | sad->gossip | middle-aged women | DESIGN | design |
| NW54: Bollywood boycott trend, siblings argue | debate | sibling – sibling | dismissive->teasing | youth | DESIGN | design |
| NW55: Exam paper leak news (links to education) | casual | parent – parent | angry->cynical | parents | DESIGN | design |
| NW56: Local news: new hospital / highway inaugurated | casual | villager – villager | proud->"will it work?" | rural | DESIGN | design |
| NW57: Communal-tension rumour in town, neighbours calm each other | persuasion | neighbour – neighbour | fearful->calmer | mixed neighbourhood | DESIGN | design |
| NW58: Fact-checker volunteer explains reverse image search to aunt | teaching | niece – aunt | sceptical->impressed | elderly | anchor only, no share | FactDrill / DNR |
| NW59: Radio/newspaper vs YouTube news: grandfather vs grandson | debate | elder – youth | dismissive->curious | family | anchor only, no share | DNR (YouTube 55%) |
| NW60: Creator vs TV anchor credibility, college friends | debate | student – student | heated->agree to disagree | youth | anchor only, no share | DNR (creators) |
| NW61: Kumbh / big festival crowd news, family decides to go or not | planning | family member – family member | excited->cautious | pilgrims | DESIGN | design |
| NW62: Festival-season price hike on train/flight tickets | casual | colleague – colleague | irritated->booking tips | migrants | DESIGN | design |
| NW63: Migrant worker hears about a new labour-code / minimum-wage news | info_query | worker – union friend | hopeful->unsure | migrant worker | DESIGN | design |
| NW64: MSP protest news, farmer and city nephew debate | debate | farmer – nephew | defensive->mutual understanding | rural–urban family | DESIGN | design |
| NW65: Census / caste census news, retirees discuss | casual | retiree – retiree | curious->opinionated | elderly | DESIGN | design |
| NW66: Local journalist interviews a vendor about a demolition drive | storytelling | reporter – vendor | upset->vented | street vendor | DESIGN | design |
| NW67: Radio phone-in on a civic issue | service/complaint | listener – RJ / host | angry->heard | urban listener | DESIGN | design |
| NW68: Hindi–English news summary for a visually impaired grandparent | teaching | grandchild – elder | warm->grateful | elderly / PwD (rare) | DESIGN | design |
| NW69: Tribal village hears about a mining project in the news | debate | villager – activist | worried->organising | tribal | DESIGN | design |
| NW70: Teacher runs a "news of the day" discussion with Class 9 | teaching | teacher – student | bored->engaged | school | DESIGN | design |

### Daily life and household: 2026 LPG rules supply fresh confusion

Household talk is mostly coordination and negotiation: with family, flatmates, domestic help, RWAs, landlords and tradespeople. Only about 20 of 96 rows are service calls. The newest high-variety topic is LPG. From **1 October 2026 the subsidised price requires biometric Aadhaar authentication**. Consumers who have not authenticated still get cylinders, but at the market price. Authentication can be done at delivery, at the distributor or in OMC apps ([News On Air](https://newsonair.gov.in/biometric-aadhaar-authentication-mandatory-for-subsidised-lpg-refills-from-october-1/)). Its legal basis is disputed ([Moneylife](https://www.moneylife.in/article/aadhaar-ekyc-for-lpg-is-the-govt-using-the-war-crisis-to-force-biometric-linking-it-could-not-mandate-earlier/79956.html)). One outlet reports delivery-OTP use rising from 53% to about 90% and a 25/45-day urban/rural minimum refill gap. That is low confidence until an OMC notice confirms it ([Business Today](https://www.businesstoday.in/amp/india/story/new-lpg-booking-rules-25-45-day-gap-ekyc-mandatory-digital-booking-push-intensifies-524615-2026-04-08)). The February 2024 amendment to the electricity consumer-rights rules lets multistorey societies choose single-point or individual connections and allows separate EV-charging connections ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2008289)). Secondary reports say metro connection time fell from 7 days to 3 and rooftop-solar commissioning from 30 days to 15 ([Business Standard](https://www.business-standard.com/india-news/govt-tweaks-rules-for-speedy-electricity-connection-rooftop-installation-124022300594_1.html)). On domestic help, a LocalCircles poll of 68,000+ votes split on minimum wages and leave (38% backed 30 days' paid leave) and wanted placement agencies regulated ([LocalCircles](https://localcircles.com/a/press/page/citizens-support-better-rights-for-domestic-workers-on-salary-leaves)). RWA rules that bar domestic workers from lifts and parks are documented ([ThePrint](https://theprint.in/ground-reports/delhi-ncr-societies-are-not-treating-domestic-workers-well-no-toilet-no-parks-separate-lifts/3084210/)). Treat them as sensitive sources of tension, never as material for slurs.

Sources are given inline in each row; "(above)" refers to the first link of that name in the same table.

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| DL01: LPG refill booking rejected because biometric e-KYC is not done; how to do it via FaceRD app | info_query | customer–gas distributor | confused->relieved | elderly living alone | 2026 mandate; season=2026 policy | [News On Air](https://newsonair.gov.in/biometric-aadhaar-authentication-mandatory-for-subsidised-lpg-refills-from-october-1/) |
| DL02: Delivery boy asks for the DAC OTP, but the OTP went to a son's number in another city | coordination | customer–delivery person (in person) + phone to son | flustered->resolved | elderly couple | DAC ~90%; season=2026 policy | [Business Today](https://www.businesstoday.in/amp/india/story/new-lpg-booking-rules-25-45-day-gap-ekyc-mandatory-digital-booking-push-intensifies-524615-2026-04-08) |
| DL03: Paid market price for a cylinder; asks whether the subsidy will come back after e-KYC | info_query | customer–distributor helpline | annoyed->partly satisfied | homemaker | anchor only, no share; season=2026 policy | News On Air (above) |
| DL04: Booking refused by the minimum-gap rule; guests coming for a function, cylinder running out | negotiation | customer–distributor | anxious->workaround (borrow neighbour's) | joint family | low-confidence rule; season=festival/wedding | Business Today (above) |
| DL05: Two neighbours share a spare cylinder; who refills and who pays | negotiation | neighbours | friendly->agreed | flat neighbours | DESIGN | design |
| DL06: Smelling gas at night; what to do, call emergency, open windows | advice | spouse–spouse then emergency line | panic->calm | working couple | DESIGN | design |
| DL07: Moving PNG connection to a new flat / applying for PNG in a new society | info_query | resident–gas utility | neutral->neutral | migrant professional | DESIGN; season=moving | design |
| DL08: Planned power cut announced on society WhatsApp; plan for an exam night | coordination | flatmates | irritated->planned | students in PG | DESIGN; season=summer | design |
| DL09: Monsoon outage of 6+ hours; calling the discom complaint line for an ETA | service/complaint | resident–electricity helpline | angry->unresolved | joint family | DERC grievance types; season=monsoon | prior report |
| DL10: Shock from a wet switchboard; calling an electrician urgently | service/complaint | customer–electrician | scared->relieved | homemaker | DESIGN; season=monsoon | design |
| DL11: Electricity bill doubled in summer; father and son debate whether AC or a faulty meter is the cause | debate | father–son | suspicious->decide to check meter | joint family | DESIGN; season=summer | design |
| DL12: Smart prepaid meter balance hit zero at night; recharge help | info_query | elderly parent–child on phone | helpless->solved | elderly living alone | DESIGN | design |
| DL13: Applying for rooftop solar; asking a neighbour who already installed it | advice | neighbours | curious->convinced | independent house owner | 15-day commissioning rule; season=summer | [Business Standard](https://www.business-standard.com/india-news/govt-tweaks-rules-for-speedy-electricity-connection-rooftop-installation-124022300594_1.html) |
| DL14: Society meeting debates single-point vs individual meter connections | debate | residents in RWA meeting | heated->vote deferred | apartment owners | 2024 amendment | [PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2008289) |
| DL15: Getting a separate EV-charging connection in a society parking spot; RWA objects | negotiation | resident–RWA secretary | frustrated->conditional yes | EV owner | 2024 amendment | PIB (above) |
| DL16: Inverter battery dying; buy new or repair, advice from a friend | advice | friends | neutral->decided | tier-2 family | DESIGN; season=summer | design |
| DL17: Ordering a water tanker in a dry week; haggling the price | negotiation | resident–tanker supplier | stressed->agreed at higher price | apartment residents (Bengaluru/Chennai) | DESIGN; season=summer | design |
| DL18: Municipal water comes at 5 am only; family rota for filling drums | planning | family members | grumbling->rota agreed | joint family | DESIGN; season=summer | design |
| DL19: Muddy tap water after rain; is it safe, boil or RO | advice | mother–daughter | worried->reassured | homemaker | DESIGN; season=monsoon | design |
| DL20: RO service technician upsells a new membrane | negotiation | customer–technician | sceptical->partial yes | working couple | DESIGN | design |
| DL21: Overhead tank overflow; neighbour asks to switch off the motor | coordination | neighbours | irritated->apologetic | independent houses | DESIGN | design |
| DL22: Ceiling seepage from the upstairs flat; who pays for the repair | negotiation | flat owner–upstairs neighbour | tense->split cost | apartment owners | DESIGN; season=monsoon | design |
| DL23: Terrace waterproofing quotes; comparing contractors | planning | husband–wife | neutral->decided | house owners | DESIGN; season=pre-monsoon | design |
| DL24: Plumber didn't turn up for the second day; rescheduling | service/complaint | customer–plumber | annoyed->new slot | working couple | DESIGN | design |
| DL25: Explaining a leaking flush over the phone so the plumber brings the right part | coordination | customer–plumber | neutral->clear | homemaker | DESIGN | design |
| DL26: Hiring a new cook; trial day, salary, off days, food preferences | negotiation | employer–cook | cautious->hired | working couple | wage polls | [LocalCircles](https://localcircles.com/a/press/page/citizens-support-better-rights-for-domestic-workers-on-salary-leaves) |
| DL27: Maid wants a raise and a Diwali bonus; family discusses how much | planning | spouses | divided->agreed | nuclear family | anchor only, no share; season=Diwali | LocalCircles (above) |
| DL28: Maid on unannounced leave for a week (village wedding); stopgap planning | coordination | employer–maid on phone | frustrated->understanding | working couple | DESIGN; season=wedding season | design |
| DL29: Placement agency took a fee and the nanny left in 10 days | service/complaint | employer–agency | angry->partial refund | working parents | agency-fraud concern | LocalCircles (above) |
| DL30: Neighbours gossip about which maid is reliable; sharing contacts | gossip | neighbours (women in lift/park) | chatty->contact shared | homemakers | DESIGN | design |
| DL31: Society rule bars domestic workers from the main lift; resident questions the committee | debate | resident–RWA committee member | indignant->agreed to raise at AGM | apartment residents | documented | [ThePrint](https://theprint.in/ground-reports/delhi-ncr-societies-are-not-treating-domestic-workers-well-no-toilet-no-parks-separate-lifts/3084210/) |
| DL32: Driver asking for an advance for a child's school fees | negotiation | employer–driver | hesitant->advance given | upper-middle family | DESIGN; season=June | design |
| DL33: Maintenance charges hiked; resident disputes the AGM decision | debate | resident–treasurer | annoyed->explained | apartment owners | DESIGN; season=AGM season | design |
| DL34: Parking spot taken by a guest's car repeatedly | service/complaint | resident–security/RWA | irritated->warning issued | apartment residents | DESIGN | design |
| DL35: Stray dog feeding conflict in society | debate | dog feeder–resident | heated->designated spot | apartment residents | DESIGN | design |
| DL36: Planning the society Ganesh/Durga/Navratri event: budget, caterer, volunteers | planning | cultural committee members | excited->task list | apartment residents | DESIGN; season=festival | design |
| DL37: Neighbour's loud late-night party; polite then firm request | negotiation | neighbours | irritated->apology | working couple | DESIGN; season=New Year/wedding | design |
| DL38: New tenant vs landlord: deposit amount, rent agreement, police verification | negotiation | tenant–landlord | cautious->agreed | migrant professional | DESIGN; season=moving | design |
| DL39: Landlord withholding deposit for "painting charges" at move-out | negotiation | tenant–landlord | upset->partial deduction | young working single | DESIGN; season=moving | design |
| DL40: Broker asks for one month's brokerage; friend advises | advice | friends | annoyed->strategy | migrant professional | DESIGN; season=moving | design |
| DL41: PG food quality and curfew time; parent calls the PG owner | service/complaint | parent–PG owner | worried->assured | students in PG | DESIGN | design |
| DL42: Roommate eats others' food and uses the AC all night; settling the bill split | negotiation | flatmates | passive-aggressive->agreement | flatmates | DESIGN; season=summer | design |
| DL43: Splitting the Wi-Fi, electricity and cook bills among four flatmates | planning | flatmates | neutral->spreadsheet | flatmates | DESIGN; season=month-end | design |
| DL44: Packers and movers quote; checking hidden charges and insurance | info_query | customer–mover | wary->booked | transferred employee | DESIGN; season=moving | design |
| DL45: Griha pravesh (housewarming) puja: muhurat, pandit, guest list | planning | spouses + mother | excited->plan | new home owners | DESIGN; season=auspicious dates | design |
| DL46: Washing machine making noise; booking service, warranty check | service/complaint | customer–appliance service | annoyed->visit booked | working couple | DESIGN | design |
| DL47: AC not cooling at the start of summer; servicing rush, gas refill price | negotiation | customer–AC technician | hot & irritated->fixed | joint family | DESIGN; season=summer | design |
| DL48: Fridge stopped during a power fluctuation; stabiliser debate | advice | husband–wife | worried->buy stabiliser | tier-2 family | DESIGN; season=monsoon | design |
| DL49: Teaching an elderly parent to use a new induction cooktop over video call | teaching | adult child–parent | frustrated->learned | elderly living alone | DESIGN | design |
| DL50: Choosing a mixer-grinder; comparing wattage with a cousin | advice | cousins | neutral->decided | homemaker | DESIGN; season=Diwali sale | design |
| DL51: Pest control before Diwali; cockroaches and termites; safe with kids | info_query | customer–pest control | worried->booked | family with toddler | DESIGN; season=Diwali | design |
| DL52: Diwali deep-clean plan; who does which room, hire cleaners or not | planning | family members | grumbling->roles | joint family | DESIGN; season=Diwali | design |
| DL53: Selling old newspapers/scrap to the kabadiwala; haggling the per-kg rate | negotiation | resident–kabadiwala | playful->deal | homemaker | DESIGN; season=Diwali cleaning | design |
| DL54: School van uncle late again; parents' group decides to change van | coordination | parents in WhatsApp group (phone) | irritated->decision | working parents | DESIGN; season=school term | design |
| DL55: Carpool rota for the school run when one parent is travelling | planning | two mothers | neutral->swapped | working parents | DESIGN; season=school term | design |
| DL56: Child forgot a project; mother calls a neighbour to drop chart paper | coordination | neighbours | panicky->grateful | homemaker | DESIGN; season=school term | design |
| DL57: Parent–teacher meeting recap between spouses | storytelling | spouses | concerned->plan | nuclear family | DESIGN; season=term end | design |
| DL58: Summer vacation: send the kids to the grandparents' village or hobby camps | debate | spouses | divided->compromise | working couple | DESIGN; season=summer | design |
| DL59: Which bills are due this week; autopay failed for broadband and electricity | coordination | spouses | stressed->sorted | working couple | DESIGN; season=month-end | design |
| DL60: Property tax rebate deadline; uncle asks a nephew to pay online | info_query | uncle–nephew | confused->paid | elderly | DESIGN; season=Apr–Jun | design |
| DL61: Monthly household budget; cutting costs after a rent hike | planning | spouses | tense->plan | lower-middle family | DESIGN | design |
| DL62: Grocery list call while the partner is in the shop ("which atta brand?") | coordination | spouses | neutral->done | working couple | DESIGN | design |
| DL63: Planning a cousin's wedding: sangeet choreography, travel and stay for relatives | planning | cousins | excited->overwhelmed | joint family | DESIGN; season=wedding season | design |
| DL64: Gift amount (shagun) debate for a colleague's wedding | debate | spouses | amused->agreed | working couple | DESIGN; season=wedding season | design |
| DL65: Grandmother's 80th birthday surprise; secret call among siblings | planning | siblings | excited->plan | joint family | DESIGN | design |
| DL66: Organising the shraddh/barsi of a grandparent: pandit, food, relatives | planning | brothers | sombre->organised | joint family | DESIGN; season=Pitru Paksha | design |
| DL67: Elderly father living alone fell; neighbour calls the son abroad | coordination | neighbour–NRI son | alarmed->arranged help | elderly living alone | DESIGN | design |
| DL68: Hiring a day attendant for a bedridden mother; duties and pay | negotiation | son–attendant agency | worried->trial | elderly care | DESIGN | design |
| DL69: Setting up medicine reminders and grocery delivery for parents remotely | teaching | daughter–father | patient->learned | elderly living alone | DESIGN | design |
| DL70: Aged parents refuse to move in; emotional sibling discussion | debate | siblings | emotional->undecided | NRI/migrant children | DESIGN | design |
| DL71: Puppy vaccinations and diet; first-time pet parents ask a friend | advice | friends | anxious->reassured | young couple | DESIGN | design |
| DL72: Pet boarding during a Diwali trip; finding a sitter | coordination | pet owner–sitter | worried->booked | working couple | DESIGN; season=Diwali/holidays | design |
| DL73: Firecrackers scaring the dog; tips | advice | neighbours | anxious->tips | pet owners | DESIGN; season=Diwali | design |
| DL74: Neighbour's cat keeps entering the kitchen | negotiation | neighbours | annoyed->friendly | apartment residents | DESIGN | design |
| DL75: Tree branch threatening power lines; calling the municipality | service/complaint | resident–municipal helpline | worried->complaint number | independent house | DESIGN; season=monsoon | design |
| DL76: Garbage segregation rule; housekeeping refuses mixed waste | service/complaint | resident–housekeeping supervisor | defensive->complied | apartment residents | DESIGN | design |
| DL77: Mosquito fogging request after a dengue case in the lane | service/complaint | resident–ward office | worried->scheduled | colony residents | DESIGN; season=monsoon | design |
| DL78: Waterlogged road; whether to send kids to school | advice | parents in colony | worried->kept home | parents | DESIGN; season=monsoon | design |
| DL79: Heatwave: elderly mother refuses AC; daughter persuades | advice | daughter–mother | stubborn->agreed to fan+cooler | elderly | DESIGN; season=summer | design |
| DL80: Delhi winter smog: buying an air purifier; comparing filters | advice | colleagues | curious->decided | working professionals (NCR) | DESIGN; season=Nov–Jan | design |
| DL81: Geyser not working on the first cold morning | service/complaint | customer–electrician | irritated->fixed | north India family | DESIGN; season=winter | design |
| DL82: Carpenter quote for a modular wardrobe; negotiating time and wood type | negotiation | customer–carpenter | wary->deal | new home owners | DESIGN | design |
| DL83: Painter estimate; colour choice debate with a teenager | debate | parent–teen | playful->compromise | family | DESIGN; season=Diwali | design |
| DL84: Sharing a funny story of the plumber who flooded the bathroom | storytelling | friends | amused->laughter | any | DESIGN | design |
| DL85: Gossip about the new family that moved in upstairs | gossip | neighbours (aunties) | curious->speculative | homemakers | DESIGN | design |
| DL86: Tailor delayed blouse stitching before a wedding | negotiation | customer–tailor | panic->promise | homemaker | DESIGN; season=wedding season | design |
| DL87: Doodhwala (milkman) monthly account mismatch | negotiation | customer–milkman | confused->reconciled | homemaker | DESIGN; season=month-end | design |
| DL88: Ironing-wala (press-wala) lost a shirt | service/complaint | customer–press-wala | annoyed->compensation | working single | DESIGN | design |
| DL89: Security guard calls about an unknown visitor/courier at the gate | coordination | guard–resident (intercom) | alert->allowed | apartment residents | DESIGN | design |
| DL90: Locked out of the flat; calling a locksmith at night | service/complaint | resident–locksmith | panic->relieved | young working single | DESIGN | design |
| DL91: Migrant worker calls home: room rent in the city, sending money, cooking alone | storytelling | migrant worker–wife in village | tired->warm | migrant worker | DESIGN | design |
| DL92: Hostel warden call about a curfew violation | service/complaint | warden–parent | embarrassed->apologetic | hostel student | DESIGN; season=term | design |
| DL93: Rare: a snake found in the garden; calling a rescuer | coordination | resident–snake rescuer | terrified->relieved | independent house (Kerala/Karnataka) | DESIGN; season=monsoon | design |
| DL94: Rare: a monkey menace stealing from the balcony; deterrence ideas | advice | neighbours | exasperated->amused | Shimla/Delhi residents | DESIGN | design |
| DL95: Rare: the lift is stuck with grandma inside; calling the AMC technician | coordination | resident–lift technician | panic->relieved | apartment residents | DESIGN | design |
| DL96: Rare: a vastu-based furniture re-arrangement argument | debate | spouses + mother-in-law | annoyed->humour | joint family | DESIGN; season=Diwali/griha pravesh | design |

### Food and cooking: keep delivery complaints to a 10–15% slice

Most food conversation is teaching, planning and advice: a recipe over the phone, tiffin plans, festival sweets, fasting rules, diet. The complaint slice has strong 2026 data. A LocalCircles survey in January 2026 had **79,000+ responses from 359 districts**. 75% use food-delivery apps, and **55% say app prices are higher than restaurant prices**. Over 95% reported some problem: **unsafe packaging 27%, stale food 25%, temperature not maintained 25%**. 56% received damaged or spilled food more than once in a year ([LocalCircles](https://localcircles.com/a/press/page/food-aggregator-survey-jan-2026)). FSSAI registered **7,705 food-safety complaints in 2024-25**, up from 4,735 the year before ([MedBound Times](https://www.medboundtimes.com/india/fssai-food-safety-food-adulteration-complaints-2024-25)), and 21,042 grievances against delivery apps over five fiscal years ([Deccan Herald](https://www.deccanherald.com/india/fssai-gets-21042-consumer-grievances-against-food-delivery-apps-in-last-5-fiscal-years-3472329)). Hidden-charge figures conflict (68% vs 87%) ([Outlook Business](https://www.outlookbusiness.com/news/hidden-fees-affect-68-of-food-delivery-app-users-says-survey)). Food generation needs a region × festival × diet-rule grid (fasting, Jain, halal, sattvic, vegan). Without one, it collapses into "Diwali sweets" and "biryani".

Sources are given inline in each row.

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| FD01: Daughter in a hostel calls mom for a step-by-step dal tadka while cooking | teaching | mother–daughter | unsure->confident | hostel/PG student | DESIGN | design |
| FD02: Son abroad asks how to make rajma without a pressure cooker | teaching | mother–son | amused->learned | NRI student | DESIGN | design |
| FD03: Mother-in-law teaches the family's sambar powder ratio to a new daughter-in-law | teaching | MIL–DIL | formal->warm | joint family (South) | DESIGN | design |
| FD04: Substituting curd in a marinade (vegan guest) | advice | friends | puzzled->solution | urban young | DESIGN | design |
| FD05: No buttermilk for dhokla; using lemon + Eno instead | advice | cousins | worried->relief | Gujarati homemaker | DESIGN | design |
| FD06: Grandma's "andaaz" measurements vs a granddaughter wanting grams | teaching/casual | grandmother–granddaughter | frustrated->laughing | joint family | DESIGN | design |
| FD07: Rescuing a curry that is too salty, minutes before guests arrive | advice | wife–husband's aunt | panic->rescued | young couple | DESIGN | design |
| FD08: Pressure cooker whistle count for chana; soaked vs not | info_query | flatmates | confused->clear | bachelors | DESIGN | design |
| FD09: Weekly tiffin plan for a picky 7-year-old | planning | two mothers | tired->ideas | working parents | DESIGN; season=school term | design |
| FD10: Office dabba ideas that don't smell in a shared pantry | advice | colleagues | neutral->ideas | working professionals | DESIGN | design |
| FD11: Subscribing to a monthly tiffin service; trial and veg/non-veg days | negotiation | customer–tiffin provider | cautious->subscribed | migrant professional | DESIGN | design |
| FD12: Tiffin aunty raises the price; negotiating | negotiation | customer–home tiffin cook | annoyed->compromise | students in PG | DESIGN | design |
| FD13: Navratri fasting: which flours and salts are allowed (kuttu, singhara, sendha namak) | info_query | daughter-in-law–mother | unsure->clear | North Indian family | DESIGN; season=Navratri | design |
| FD14: First-time fasting at the office; what to carry | advice | colleagues | curious->planned | working woman | DESIGN; season=Navratri | design |
| FD15: Kuttu atta food-poisoning news; is the packet safe? | advice | neighbours | worried->buy loose/fresh | homemakers | DESIGN; season=Navratri | design |
| FD16: Karva Chauth sargi menu planning | planning | MIL–DIL | warm->plan | North Indian married women | DESIGN; season=Karva Chauth | design |
| FD17: Ramzan iftar menu and Eid sheer khurma recipe swap | teaching | friends | festive->recipe | Muslim families | DESIGN; season=Ramzan/Eid | design |
| FD18: Onam sadya: which dishes and their order on the leaf | teaching | Malayali mother–non-Malayali daughter-in-law | curious->delighted | inter-regional couple | DESIGN; season=Onam | design |
| FD19: Pongal: sakkarai vs ven pongal quantities for a crowd | planning | sisters | busy->plan | Tamil family | DESIGN; season=Pongal | design |
| FD20: Diwali faral: chakli dough failing; troubleshooting | advice | friend–friend | frustrated->fixed | Maharashtrian homemaker | DESIGN; season=Diwali | design |
| FD21: Buy sweets or make them; mithai adulteration worries (khoya) | debate | spouses | divided->half-half | nuclear family | FSSAI adulteration category; season=Diwali | [MedBound](https://www.medboundtimes.com/india/fssai-food-safety-food-adulteration-complaints-2024-25) |
| FD22: Diwali gift boxes for 30 colleagues: dry fruits vs home baker | planning | office admin–home baker | neutral->order | corporate | DESIGN; season=Diwali | design |
| FD23: Ordering a custom birthday cake from a home baker: eggless, theme, price | negotiation | customer–home baker | excited->booked | parents | DESIGN | design |
| FD24: Home baker getting FSSAI registration; asks a friend about the process | info_query | friends | anxious->clear | home baker | FSSAI | [FSSAI](https://foodregulatory.fssai.gov.in/grievance-redressal) |
| FD25: Starting a cloud kitchen: menu pricing, app commission | advice | aspiring entrepreneur–mentor | excited->realistic | homemaker turned entrepreneur | DESIGN | design |
| FD26: Chhath prasad thekua preparation; the purity rules | teaching | mother–daughter on phone | reverent->learned | Bihari migrant family | DESIGN; season=Chhath | design |
| FD27: Makar Sankranti til-gud ladoo; jaggery too hard | advice | cousins | annoyed->fixed | Maharashtra/Gujarat | DESIGN; season=Jan | design |
| FD28: Holi thandai and gujiya for a society party; quantities | planning | committee | jolly->plan | apartment residents | DESIGN; season=Holi | design |
| FD29: Christmas plum cake soaking fruit; Goan/Kerala aunt's tips | teaching | aunt–niece | festive->learned | Christian families | DESIGN; season=Christmas | design |
| FD30: Wedding caterer tasting: menu debate, Jain options, live counters | negotiation | family–caterer | excited->negotiated | wedding family | DESIGN; season=wedding season | design |
| FD31: Per-plate cost negotiation for 300 guests | negotiation | father of bride–caterer | tense->deal | wedding family | DESIGN; season=wedding season | design |
| FD32: Jain guest coming: no onion, garlic or root vegetables; menu rework | planning | host spouses | flustered->menu | mixed community | DESIGN | design |
| FD33: Kitty party snacks rotation | planning | friends (ladies group) | chatty->assigned | homemakers | DESIGN; season=monthly | design |
| FD34: Potluck: avoiding three people bringing biryani | coordination | colleagues | amused->assigned | office team | DESIGN; season=year-end | design |
| FD35: Debate: Hyderabadi vs Lucknowi vs Kolkata biryani (with potato) | debate | friends | playful->agree to disagree | young friends | DESIGN | design |
| FD36: Is filter coffee better than chai? Office banter | debate | colleagues | playful->laughing | colleagues | DESIGN | design |
| FD37: Storytelling about the first time cooking for in-laws went wrong | storytelling | friends | nostalgic->laughing | married women | DESIGN | design |
| FD38: Diabetic father's diet: rice vs millets; daughter persuades | advice | daughter–father | resistant->trying | elderly | DESIGN | design |
| FD39: Gym-goer protein on a vegetarian diet: paneer, soya, dal | advice | friends | curious->plan | young men | DESIGN | design |
| FD40: Pregnancy food myths from relatives (papaya, saffron) | debate | pregnant woman–mother-in-law | defensive->compromise | joint family | DESIGN | design |
| FD41: Baby's first solids: ragi porridge, dal water | advice | new mother–own mother | anxious->guided | new parents | DESIGN | design |
| FD42: Millet switch for the family; teen hates ragi | debate | parent–teen | annoyed->compromise | urban family | DESIGN | design |
| FD43: Dietitian call: weight-loss meal plan with Indian staples | info_query | client–dietitian | hopeful->plan | working woman | DESIGN; season=Jan resolution | design |
| FD44: Grandfather on a low-salt diet after BP; cooking separately | planning | spouses | worried->plan | joint family | DESIGN | design |
| FD45: Monsoon: pakoda and chai plans; which batter | casual | flatmates | cosy->cooking | flatmates | DESIGN; season=monsoon | design |
| FD46: Summer: mango varieties debate (Alphonso vs Banganapalli vs Dasheri) | debate | relatives from different states | playful->sending a box | inter-regional family | DESIGN; season=summer | design |
| FD47: Making aam panna/kairi pickle with grandma; sun-drying | teaching | grandmother–grandson | curious->engaged | joint family | DESIGN; season=summer | design |
| FD48: Winter: gajar halwa, sarson ka saag and makki roti for guests | planning | spouses | festive->menu | Punjabi family | DESIGN; season=winter | design |
| FD49: Storing grains against weevils in the monsoon (neem, bay leaf) | advice | neighbours | worried->tips | homemakers | DESIGN; season=monsoon | design |
| FD50: Food delivery: order 40 minutes late and cold | service/complaint | customer–delivery app support | angry->partial refund | working single | cold food 25% | [LocalCircles](https://localcircles.com/a/press/page/food-aggregator-survey-jan-2026) |
| FD51: Spilled gravy, damaged packaging; asking for a refund with photos | service/complaint | customer–app support | annoyed->refund | students | 56% damage | LocalCircles (above) |
| FD52: Wrong item: non-veg delivered to a vegetarian family | service/complaint | customer–app/restaurant | outraged->apology + refund | vegetarian family | DESIGN | design |
| FD53: App price ₹80 higher than the menu at the restaurant; friend shows the menu card | casual/debate | friends | indignant->order pickup | young urban | 55% | LocalCircles (above) |
| FD54: Hidden packaging fee + platform fee; customer questions the bill | service/complaint | customer–app chat/phone | irritated->explained | working couple | 68% (conflicting) | [Outlook Business](https://www.outlookbusiness.com/news/hidden-fees-affect-68-of-food-delivery-app-users-says-survey) |
| FD55: Hair/insect found in food; filing an FSSAI complaint vs app complaint | advice | friend–friend | disgusted->filed | young professional | FSSAI 7,705 (24-25) | MedBound (above) |
| FD56: Delivery partner can't find the society gate; guided by phone | coordination | customer–delivery partner | impatient->delivered | apartment residents | DESIGN; season=monsoon/rain | design |
| FD57: Customer asks the delivery partner to also bring the parcel to the 10th floor; lift broken | negotiation | customer–delivery partner | awkward->tip | apartment residents | DESIGN | design |
| FD58: Restaurant table booking for a birthday group of 12; cake allowed? | info_query | customer–restaurant | neutral->booked | friends | DESIGN | design |
| FD59: Anniversary dinner booking; request a quiet corner | info_query | customer–restaurant | warm->booked | couple | DESIGN | design |
| FD60: Restaurant added a service charge; customer contests at the counter | negotiation | customer–restaurant manager | annoyed->removed | family | DESIGN | design |
| FD61: Bulk order of 50 lunch boxes for an office event | negotiation | office admin–caterer | neutral->deal | corporate | DESIGN | design |
| FD62: Expired product sold at a kirana; confronting the shopkeeper | service/complaint | customer–shopkeeper | angry->exchanged | homemaker | FSSAI category | [FSSAI](https://foodregulatory.fssai.gov.in/grievance-redressal) |
| FD63: Milk adulteration home test (detergent/water) talk | info_query | neighbours | suspicious->tested | homemakers | DESIGN | design |
| FD64: Street food hygiene: pani puri after rain; parents argue with kids | debate | parent–child | pleading->refused | family | DESIGN; season=monsoon | design |
| FD65: Choosing a pressure cooker/air fryer; does an air fryer make good samosas? | advice | friends | curious->convinced | young couple | DESIGN; season=Diwali sale | design |
| FD66: Cooking class for teens via video; knife safety | teaching | aunt–nephew | playful->learned | teen | DESIGN; season=summer vacation | design |
| FD67: Bachelor learns to make Maggi variations; flatmate jokes | casual | flatmates | silly->fun | bachelors | DESIGN | design |
| FD68: Muslim family's Bakrid meat distribution (three parts) and recipes | planning | brothers | festive->plan | Muslim family | DESIGN; season=Eid al-Adha | design |
| FD69: Bengali fish market: choosing hilsa; price haggling | negotiation | customer–fishmonger | eager->deal | Bengali family | DESIGN; season=monsoon (ilish) | design |
| FD70: Durga Puja bhog khichuri at the pandal; volunteer coordination | coordination | pandal volunteers | busy->done | Bengali community | DESIGN; season=Durga Puja | design |
| FD71: Kashmiri wazwan or Assamese pitha: a friend explains to an outsider | storytelling | friends from different states | curious->amazed | inter-regional friends | DESIGN | design |
| FD72: North-East friend explains akhuni (fermented soybean) cooking smells to a flatmate | negotiation | flatmates | tense->understanding | NE student migrant | DESIGN | design |
| FD73: South Indian moving north: where to buy curry leaves, idli rava | info_query | colleague–colleague | lost->tips | migrant professional | DESIGN; season=moving | design |
| FD74: Gluten intolerance diagnosed in a Punjabi family that eats roti daily | advice | patient–sibling | upset->hopeful | family | DESIGN | design |
| FD75: Child with a nut allergy at a birthday party; host asks about ingredients | coordination | parent–host parent | cautious->assured | parents | DESIGN | design |
| FD76: Elderly widower learning to cook for himself after his wife's death | teaching | father–daughter | grieving->small win | elderly living alone | DESIGN | design |
| FD77: Langar/bhandara volunteering: cooking for 500 | coordination | gurudwara/temple volunteers | busy->satisfied | community | DESIGN; season=festival | design |
| FD78: Ration-shop (PDS) rice quality discussion; cooking tips for it | casual/advice | neighbours | grumbling->tips | lower-income family | DESIGN | design |
| FD79: Migrant construction worker cooking in a shared room; asks home for a cheap recipe | teaching | worker–wife on phone | tired->warm | migrant worker | DESIGN | design |
| FD80: Food vlog recommendation: try the viral dish? | casual | friends | excited->plan | young urban | DESIGN | design |
| FD81: Grocery quick-commerce substitution: wrong brand of paneer | service/complaint | customer–quick-commerce support | annoyed->refund | working couple | DESIGN | design |
| FD82: Monthly ration planning: dal, oil price rise | planning | spouses | worried->budget | lower-middle family | DESIGN | design |
| FD83: Leftover makeover ideas (rice into lemon rice/pakoda) | advice | friends | thrifty->ideas | homemaker | DESIGN | design |
| FD84: Pickle-making season: oil quantity and mold prevention | teaching | grandmother–daughter-in-law | traditional->careful | joint family | DESIGN; season=summer | design |
| FD85: Hosting foreign colleagues: spice-level negotiation | planning | host–spouse | anxious->menu | corporate family | DESIGN | design |
| FD86: Rare: a pressure cooker lid burst; scare story and safety | storytelling | friends | shocked->cautionary | homemaker | DESIGN | design |
| FD87: Rare: a home cook's video recipe went viral; handling orders | storytelling | home cook–friend | thrilled->overwhelmed | homemaker | DESIGN | design |
| FD88: Rare: arguing with a restaurant over a ₹2 carry-bag charge | negotiation | customer–cashier | petty->refunded | elderly | DESIGN | design |
| FD89: Rare: a fasting relative accidentally fed onion; family handles the guilt | storytelling | sisters | guilty->laughing | religious family | DESIGN; season=festival | design |
| FD90: Rare: a mess food strike at a college hostel; student rep negotiates with the warden | negotiation | student rep–warden | angry->menu changes | hostel students | DESIGN; season=term | design |
| FD91: Rare: food truck permit queries from a young entrepreneur | info_query | entrepreneur–friend in civic office | hopeful->tasks | young entrepreneur | DESIGN | design |
| FD92: Rare: a reunion dinner where an old friend has become vegan; ordering negotiation | casual | school friends | nostalgic->fun | 30s friends | DESIGN; season=year-end | design |

### Entertainment and sports: the 2025 money-gaming ban rewrote fantasy talk

This domain is almost entirely casual talk, debate and planning. FICCI-EY's 2026 report gives the scale: **216 million paid video subscriptions across 143 million households**, digital subscription revenue up 60%, paid music subscriptions at 14.4 million, **organised live events up 44%**, over 1,900 film releases, theatrical revenue up 16% (mostly from ticket prices), TV reaching about 745 million people a week, about 40 million connected TVs, and **video-gaming revenue down 17%** after the real-money gaming ban ([EY](https://www.ey.com/en_in/newsroom/2026/03/india-s-media-and-entertainment-sector-grew-9-percent-to-inr-2-point-78-trillion-in-2025-driven-by-digital-and-live-experiences-ficci-ey-report)). The Promotion and Regulation of Online Gaming Act 2025 bans online money games ([India Code](https://www.indiacode.nic.in/bitstream/123456789/22148/1/a2025-32.pdf)). Fantasy platforms stopped paid contests and allow withdrawals but not deposits ([Angel One](https://www.angelone.in/news/market-updates/online-gaming-ban-dream11-mpl-zupee-winzo-my11circle-suspend-cash-games)). The final rules reportedly dropped a refund provision, leaving balances in limbo ([exchange4media](https://www.exchange4media.com/media-others-news/proga-refund-rule-omission-leaves-user-funds-in-limbo-raises-legal-risks-for-gaming-firms-154163.html)). So fantasy rows set after August 2025 should be about refunds, free-to-play leagues or betting warnings, not deposits. Regional languages are reported at 56% of OTT consumption, but that figure is unverified against the source PDF ([Lokmat/IANS](https://www.lokmattimes.com/business/indias-media-and-entertainment-industry-to-rise-to-rs-33-trillion-by-2028-report/amp)). If it holds, at least half of film rows should be about regional cinema.

Sources are given inline in each row.

| sub_situation | conversation_type | who_talks_to_whom | emotion_start->end | user_group | share_or_signal | source |
|---|---|---|---|---|---|---|
| EN01: Post-match call after a last-ball IPL finish; replaying the final over | casual | two friends | ecstatic->ecstatic | young men | DESIGN; season=IPL (Mar–May) | design |
| EN02: Captaincy debate: should the veteran retire from T20s? | debate | friends | heated->agree to disagree | cricket fans | DESIGN | design |
| EN03: Father and son argue Test cricket vs T20 | debate | father–son | nostalgic vs dismissive->respect | joint family | DESIGN; season=Test series | design |
| EN04: Office sweepstake for the World Cup final | planning | colleagues | excited->pool set | office | DESIGN; season=ICC event | design |
| EN05: Planning a match-watching party: projector, snacks, who brings what | planning | flatmates | excited->assigned | flatmates | DESIGN; season=IPL | design |
| EN06: Buying IPL stadium tickets; the sale crashed in minutes; friend got two | storytelling/coordination | friends | frustrated->joy | students | DESIGN; season=IPL | design |
| EN07: IPL auction day reactions: "they bought him for how much?" | casual | friends | shocked->joking | cricket fans | DESIGN; season=auction (Nov–Dec) | design |
| EN08: Retention list speculation before the mega auction | debate | fans | speculative->unsure | cricket fans | DESIGN; season=Oct–Nov | design |
| EN09: Fantasy app stopped paid contests; how to withdraw the wallet balance | info_query | user–friend / app support | worried->steps | young men | wallet rule; season=post-Aug 2025 | [Angel One](https://www.angelone.in/news/market-updates/online-gaming-ban-dream11-mpl-zupee-winzo-my11circle-suspend-cash-games) |
| EN10: Balance stuck; app support says "processing" for weeks | service/complaint | user–app support | angry->unresolved | young men | refund gap; season=post-ban | [exchange4media](https://www.exchange4media.com/media-others-news/proga-refund-rule-omission-leaves-user-funds-in-limbo-raises-legal-risks-for-gaming-firms-154163.html) |
| EN11: Mother relieved the son can't bet money on fantasy any more; son argues it was "skill" | debate | mother–son | relieved vs annoyed->truce | family | Act 2025; season=post-ban | [India Code](https://www.indiacode.nic.in/bitstream/123456789/22148/1/a2025-32.pdf) |
| EN12: Free-to-play fantasy league among friends; picking captains | casual | friends | competitive->fun | college students | DESIGN; season=IPL | design |
| EN13: Women's Premier League: a sister gets a brother to watch | casual | siblings | teasing->convinced | young siblings | DESIGN; season=WPL (Feb–Mar) | design |
| EN14: Gully cricket rules dispute ("one tip one hand", broken window) | debate/storytelling | kids/neighbours | heated->laughing | neighbourhood kids | DESIGN; season=summer vacation | design |
| EN15: Weekend box-cricket booking and splitting the turf fee | coordination | colleagues | neutral->booked | young professionals | DESIGN | design |
| EN16: Kabaddi PKL: explaining the rules to a friend from the US | teaching | Indian–foreign friend | curious->hooked | expat friend | DESIGN; season=PKL season | design |
| EN17: Chess: an Indian GM's world title run; parents enrol a kid in a chess academy | planning/advice | parents | inspired->enrolled | urban parents | DESIGN | design |
| EN18: ISL/Kerala football fandom: derby banter | casual | friends | passionate->banter | Kerala/Goa/Kolkata fans | DESIGN; season=ISL | design |
| EN19: Olympic javelin final: watching together, hopes and medal math | casual | family | tense->emotional | family | DESIGN; season=Olympics year | design |
| EN20: Badminton coach fees and timings for a child | negotiation | parent–coach | neutral->agreed | parents | DESIGN; season=summer camp | design |
| EN21: Marathon training: a first-time half-marathon runner asks a colleague | advice | colleagues | nervous->plan | working professionals | DESIGN; season=Dec–Jan races | design |
| EN22: Grandfather's story of watching the 1983 World Cup on a neighbour's TV | storytelling | grandfather–grandson | nostalgic->bonding | joint family | DESIGN | design |
| EN23: Weekend film plan: which new release, which show, budget for 4 | planning | friends | excited->booked | college friends | 1,900+ releases; season=Friday release | [EY](https://www.ey.com/en_in/newsroom/2026/03/india-s-media-and-entertainment-sector-grew-9-percent-to-inr-2-point-78-trillion-in-2025-driven-by-digital-and-live-experiences-ficci-ey-report) |
| EN24: Ticket prices too high for a family of 5; wait for OTT? | debate | spouses | budget-conscious->wait | middle-class family | theatrical +16% from prices | EY (above) |
| EN25: First-day-first-show for a southern superstar; fan club coordination | coordination | fan club members | frenzied->tickets | Tamil/Telugu fans | DESIGN; season=big release | design |
| EN26: A friend from Delhi asks which Malayalam films to start with | advice | friends | curious->list | inter-regional | regional 56% of OTT (unverified) | [Lokmat/IANS](https://www.lokmattimes.com/business/indias-media-and-entertainment-industry-to-rise-to-rs-33-trillion-by-2028-report/amp) |
| EN27: Pan-India dubbed film: original language or Hindi dub? | debate | friends | opinionated->watch original | young urban | DESIGN | design |
| EN28: Spoilers! A colleague spoils the twist; mock outrage | casual | colleagues | outraged->laughing | office | DESIGN; season=release week | design |
| EN29: Movie review discussion after watching: plot holes, songs | debate | friends | excited->split opinions | friends | DESIGN | design |
| EN30: Old Bollywood songs antakshari plan for a family trip | planning | cousins | playful->list | joint family | DESIGN; season=vacation | design |
| EN31: Reunion of an old TV serial cast; mother and daughter reminisce | storytelling | mother–daughter | nostalgic->warm | family | DESIGN | design |
| EN32: Which OTT subscriptions to keep; splitting family plans among cousins | negotiation | cousins | thrifty->shared | young adults | 216M subs | EY (above) |
| EN33: OTT auto-renewal charged after a free trial; asking for a refund | service/complaint | user–OTT support | annoyed->refund denied | working single | DESIGN | design |
| EN34: Streaming crashed during a big match; switching to radio commentary | casual | friends on phone | frustrated->relief | cricket fans | DESIGN; season=ICC/IPL | design |
| EN35: Smart TV setup for parents; teaching them the OTT app | teaching | son–father | impatient->patient | elderly | 40M CTVs | EY (above) |
| EN36: Elderly mother wants her devotional channel; DTH recharge expired | service/complaint | parent–child / DTH helpline | helpless->recharged | elderly living alone | TV reach 745M | EY (above) |
| EN37: Web series binge: recommending a crime thriller to a friend | advice | friends | enthusiastic->added | young | DESIGN | design |
| EN38: Parental controls: a 12-year-old watching adult content on OTT | advice | parents | worried->set controls | parents | DESIGN | design |
| EN39: K-drama fandom: a sister converts a sceptical brother | debate | siblings | teasing->hooked | teens | DESIGN | design |
| EN40: Anime vs Indian animation debate | debate | college friends | playful->fun | students | DESIGN | design |
| EN41: Concert ticket booking queue for an international artist; resale prices | coordination | friends | anxious->got/missed | young urban | live events +44%; season=concert season (Oct–Mar) | EY (above) |
| EN42: Scam: fake resale concert tickets bought on social media | storytelling/advice | victim–friend | devastated->report | young | DESIGN; season=concert season | design |
| EN43: Planning travel and stay for a concert in another city | planning | friends | excited->itinerary | young professionals | DESIGN; season=concert season | design |
| EN44: Classical music sabha season (Chennai Margazhi): which kutcheris to attend | planning | elderly couple | serene->schedule | elderly Tamil couple | DESIGN; season=Dec–Jan | design |
| EN45: Comedy show: the comedian's joke offended an uncle at the dinner table | debate | family | offended->laughing | joint family | DESIGN | design |
| EN46: Garba night pass prices and outfit planning | planning | girlfriends | excited->plan | young women (Gujarat/Mumbai) | DESIGN; season=Navratri | design |
| EN47: Durga Puja pandal-hopping route | planning | friends | festive->route | Kolkata youth | DESIGN; season=Durga Puja | design |
| EN48: Ganpati visarjan procession: DJ noise vs tradition | debate | neighbours | heated->compromise | Mumbai/Pune residents | DESIGN; season=Ganeshotsav | design |
| EN49: Diwali card-party (teen patti) at home: whether to play with money | debate | spouses | wary->token stakes | families | DESIGN; season=Diwali | design |
| EN50: New Year's Eve plans: house party vs club | planning | friends | indecisive->house party | young urban | DESIGN; season=31 Dec | design |
| EN51: Learning guitar via YouTube; a friend teaches chords on a video call | teaching | friends | struggling->progress | students | DESIGN | design |
| EN52: Kid wants to join a Bharatanatyam class vs football | debate | parents–child | divided->both | parents | DESIGN | design |
| EN53: School annual-day dance practice coordination | coordination | parent–teacher | busy->scheduled | parents | DESIGN; season=Dec | design |
| EN54: Mobile game addiction; mother and son negotiate screen time | negotiation | mother–son | angry->deal | teens | DESIGN; season=summer vacation | design |
| EN55: BGMI/esports squad strategy after a lost match | debate | gamers | frustrated->plan | teens/college | DESIGN | design |
| EN56: Buying a gaming console in an EMI vs saving | advice | brothers | eager->wait | young | in-app purchases +15%; season=Diwali sale | EY (above) |
| EN57: Kid made unauthorised in-game purchases on a parent's card | service/complaint | parent–bank/app support | shocked->partial reversal | parents | DESIGN | design |
| EN58: Ludo on video call with grandparents | casual | grandparents–grandkids | playful->fun | joint/separated family | DESIGN | design |
| EN59: Reality-show elimination outrage | gossip | friends/neighbours | indignant->gossip | homemakers/teens | DESIGN; season=show season | design |
| EN60: Celebrity wedding gossip | gossip | colleagues | curious->speculative | office | DESIGN; season=wedding season | design |
| EN61: Influencer controversy debate | debate | college friends | heated->moved on | students | DESIGN | design |
| EN62: Podcast recommendations for a commute | advice | colleagues | curious->list | working professionals | DESIGN | design |
| EN63: Book club picking the next novel (Indian authors) | planning | friends | thoughtful->chosen | readers | DESIGN; season=monthly | design |
| EN64: Literature festival plan (Jaipur-type): sessions to attend | planning | friends | excited->plan | literary fans | DESIGN; season=Jan–Feb | design |
| EN65: Radio quiz call-in: caller answers on air | info_query | caller–RJ | nervous->won/lost | homemakers/commuters | DESIGN | design |
| EN66: Calling a theatre about a lost phone after the show | service/complaint | customer–cinema | anxious->found | young | DESIGN | design |
| EN67: Cinema: wrong seats on the ticket; resolving with the usher | negotiation | customer–usher | annoyed->swapped | family | DESIGN | design |
| EN68: Sports trivia showdown between uncle and nephew | casual | uncle–nephew | competitive->laughter | family | DESIGN | design |
| EN69: Cricket coaching academy trial for a 10-year-old; selection worries | advice | parent–coach | hopeful->cautiously optimistic | parents | DESIGN; season=summer | design |
| EN70: A district-level kabaddi player asks a cousin about sports-quota jobs | info_query | cousins | hopeful->informed | rural youth | DESIGN | design |
| EN71: Women's cricket player's parents debate letting her join the academy far away | debate | parents | worried->support | small-town family | DESIGN | design |
| EN72: Local gully tournament organisation: prize money, umpires | planning | organisers | busy->plan | neighbourhood youth | DESIGN; season=winter | design |
| EN73: Stadium experience story: rain-delayed match, wet seats | storytelling | friends | wistful->laughing | fans | DESIGN; season=IPL/monsoon | design |
| EN74: A betting tip offered in a WhatsApp group; friend warns it's illegal | advice | friends | tempted->warned | young men | Act 2025; season=IPL | India Code (above) |
| EN75: Ex-colleagues reminisce about watching a 2011 World Cup final together | storytelling | ex-colleagues | nostalgic->warm | 30s professionals | DESIGN | design |
| EN76: Kerala boat race / Jallikattu: a friend explains cultural sports | storytelling | friends | curious->fascinated | inter-regional | DESIGN; season=Onam/Pongal | design |
| EN77: Mountain trekking group: weekend plan and gear | planning | trekking friends | excited->plan | young | DESIGN; season=winter/monsoon | design |
| EN78: Yoga/zumba class at the society clubhouse; instructor fee negotiation | negotiation | RWA–instructor | neutral->deal | residents | DESIGN | design |
| EN79: Wedding sangeet: choosing Bollywood songs for the family dance | planning | cousins | excited->list | wedding family | DESIGN; season=wedding season | design |
| EN80: Bhojpuri/Punjabi music debate between flatmates from different states | debate | flatmates | playful->playlist | migrant flatmates | DESIGN | design |
| EN81: Film shooting in the neighbourhood; residents gossip about the star | gossip | neighbours | excited->photo | residents | DESIGN | design |
| EN82: Telugu fan explains the cut-out/abhishekam tradition to a North Indian colleague | storytelling | colleagues | amused->respect | inter-regional | DESIGN; season=release | design |
| EN83: Old Doordarshan memories (Ramayan, Mahabharat) | storytelling | parents–children | nostalgic->warm | family | DESIGN | design |
| EN84: Music streaming: sharing a premium family plan, dispute over adding a friend | negotiation | siblings | petty->resolved | young | music subs 14.4M | EY (above) |
| EN85: Rare: a son's IPL net bowler selection; parents' disbelief | storytelling | son–parents | thrilled->proud | small-town family | DESIGN; season=IPL | design |
| EN86: Rare: an elderly man live-tweets cricket; grandson teaches X/Twitter | teaching | grandson–grandfather | curious->fun | elderly | DESIGN | design |
| EN87: Rare: a ticket for a sold-out final given away at the last minute; who gets it | negotiation | friends | competitive->fair draw | friends | DESIGN; season=ICC final | design |
| EN88: Rare: power cut during the final over; neighbours rush to someone with an inverter | storytelling | neighbours | panic->communal joy | colony | DESIGN; season=IPL/summer | design |
| EN89: Rare: a deaf friend asks for captioned films; finding subtitled shows | info_query | friends | hopeful->list | person with disability | DESIGN | design |
| EN90: Rare: a school chess prodigy's parent manages tournament travel costs | planning | parents | stressed->sponsorship idea | middle-class family | DESIGN | design |

## Only four real Indian text sources clear commercial derivative use

There is **no open, commercially licensed corpus of real Indian two-party conversation in any of the 12 domains**. The seeds sort into four tiers. **Tier A** is real Indian text that permits derivatives. The **KCC log** is under GODL-India, which grants a royalty-free licence to adapt and create derivative works for commercial purposes with attribution. It **excludes personal information**, so rows must be scanned for names and phone numbers ([GODL-India text](https://en.wikipedia.org/wiki/Template:GODL-India-text)). **IndicVoices** is real conversational and role-play speech (CC BY 4.0, gated) with scenario metadata for 21 domains ([HF](https://huggingface.co/datasets/ai4bharat/IndicVoices)). The **2016 Mendeley corpus of complaint tweets to @RailMinIndia, @IncomeTaxIndia, @DelhiPolice and @dtpTraffic** is CC BY 4.0, but it contains screen names that must be scrubbed ([Mendeley](https://data.mendeley.com/datasets/w2cp7h53s5)). **AirSewa airport-services data** is under OGL-India ([AIKosh](https://aikosh.indiaai.gov.in/home/datasets/details/airsewa_airport_services_data_1.html)). The 6,000-recipe Mendeley set (CC BY 4.0) and the SocialGrep r/india dump (CC BY 4.0) are real Indian text too, with caveats. The recipes were scraped from a commercial site. The r/india files were deleted from HF in July 2022, and Reddit's terms remain a risk. **Tier B** is permissive but synthetic or exam-style. It is fine for vocabulary and fact cards, but it gives no realism anchor. **Tier C** is share-alike (CMU Hinglish DoG, the GPL-3.0 transport tweets, ODbL IPL data). **Tier D** is non-commercial, research-only or unlicensed. It is usable at most for internal topic mining, never shipped.

| dataset | domain | what it is | real Indian text? | licence | derivative / redistribution verdict |
|---|---|---|---|---|---|
| [KCC transcripts (HF mirror)](https://huggingface.co/datasets/Omegaindebt/Kisan_Call_Centre_Transcripts); [AIKosh](https://aikosh.indiaai.gov.in/home/datasets/details/kisan_call_centre_kcc_transcripts_of_farmers_queries_and_answers.html) | Agriculture | 1M query–answer rows, 2009–2024, state/district/crop/season/type | Yes (agent summaries) | GODL-India on AIKosh; data.gov.in line unverified (403); mirror states none | **A**: commercial derivatives allowed with attribution; strip personal data |
| [IndicVoices](https://huggingface.co/datasets/ai4bharat/IndicVoices) | All | Real conversational and role-play speech, scenario metadata | Yes | CC BY 4.0, gated | **A**: the only real two-party spoken anchor |
| [Citizen complaint tweets](https://data.mendeley.com/datasets/w2cp7h53s5) | Travel, Government, Legal | 2016 tweets to rail, income-tax, Delhi Police and traffic accounts | Yes | CC BY 4.0 | **A**: allowed; scrub screen names; old |
| [AirSewa airport services](https://aikosh.indiaai.gov.in/home/datasets/details/airsewa_airport_services_data_1.html) | Travel | Grievances by airport, airline, issue, status | Yes (structured) | OGL-India | **A**: allowed; size not shown |
| [Voice call quality feedback](https://aikosh.indiaai.gov.in/home/datasets/details/voice_call_quality_customer_experience_till_last_month.html) | Telecom | Monthly ratings per operator | Ratings only | OGL-India | A, but no text |
| [6000+ Indian Food Recipes](https://data.mendeley.com/datasets/xsphgmmh7b/1) | Food | Recipe, cuisine, course, diet, instructions | Yes (web recipes) | CC BY 4.0 | A with caveat: scraped from a commercial site |
| [SocialGrep r/india](https://huggingface.co/datasets/SocialGrep/one-year-of-r-india) | News, all | 2020–21 posts and comments | Yes | CC BY 4.0 card | A with caveat: Reddit terms; files deleted Jul 2022 |
| [COMI-LINGUA](https://aikosh.indiaai.gov.in/home/datasets/details/comi_lingua.html) | News, Entertainment | 376K Hinglish sentences | Yes (not dialogue) | CC BY 4.0 (per paper) | A: code-mix style only |
| [Cricsheet IPL ball-by-ball](https://baselight.app/u/kaggle/dataset/lyc0riz_ipl_ball_by_ball_dataset_2008_2026) | Entertainment | Delivery-level match facts 2008–2026 | Facts | ODC-BY (secondary) | A: grounding for fan talk |
| [NCH success stories](https://consumerhelpline.gov.in/success-story.php?did=485) | Retail, Telecom, Travel | Real complaint → resolution narratives | Yes | Not stated (govt web) | Paraphrase as situation seeds only |
| [CPGRAMS counts](https://dataful.in/datasets/24650/); [PIB reports](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/aug/doc202689948801.pdf) | Government | Monthly counts by ministry and state | Counts only | GoI publication; dataful terms unread | Weights only |
| [eSanjeevani diagnosis tables](https://pmc.ncbi.nlm.nih.gov/articles/PMC12558045) | Healthcare | Top-10 diagnosis counts | Counts only | OA article (CC BY likely, unverified) | Weights only |
| [Nemotron-Personas-India](https://huggingface.co/collections/nvidia/nemotron-personas) | All | Synthetic personas on Indian demographics | No | CC BY 4.0 | B: persona grounding |
| [HiMed](https://huggingface.co/datasets/FreedomIntelligence/HiMed); [hindi-medical-sft](https://huggingface.co/datasets/AmareshHebbar/hindi-medical-sft) | Healthcare | Hindi medical QA / reasoning SFT | No (synthetic, translated) | Apache-2.0 | B: fact vocabulary |
| [169Pi/indian_law](https://huggingface.co/datasets/169Pi/indian_law); [viber1](https://huggingface.co/datasets/viber1/indian-law-dataset) | Legal | Legal QA (CoT; no card) | No | Apache-2.0 | B: low trust for viber1 |
| [BhashaBench-Legal](https://huggingface.co/datasets/bharatgenai/BhashaBench-Legal); [MILU](https://huggingface.co/datasets/ai4bharat/MILU) | Legal, Government | Exam MCQs | No | CC BY 4.0, gated | B: fact cards |
| [Lawyer_GPT_India](https://huggingface.co/datasets/nisaar/Lawyer_GPT_India) | Legal, Government | <1K polity QA | No | Apache-2.0 | B: tiny |
| [Tensoic/gooftagoo](https://huggingface.co/datasets/Tensoic/gooftagoo/blob/main/README.md); [aya-telugu-food-recipes](https://huggingface.co/datasets/SuryaKrishna02/aya-telugu-food-recipes/blob/main/README.md) | All; Food | Generated Hinglish dialogue; ~400 Telugu recipes | No / partly | Apache-2.0 | B |
| [Hinglish-Everyday-Conversations-1M](https://huggingface.co/datasets/Abhishekcr448/Hinglish-Everyday-Conversations-1M) | All | Synthetic GPT-4o-mini dialogues | No | MIT, OpenAI terms may apply | B with caveat |
| [Karya endangered recipes](https://huggingface.co/datasets/karya/endangered-recipes-translated-500) | Food | 500 translated recipes | Unverified | CC BY 4.0 (snippet), gated | B: verify content |
| [Aalap instruction](https://huggingface.co/datasets/opennyaiorg/aalap_instruction_dataset) | Legal | Legal instruction tasks | Partly scenario-like | "other", licence per subset | Check each subset |
| [CMU Hinglish DoG](https://huggingface.co/datasets/cmu_hinglish_dog/blob/main/README.md) | Entertainment | ~9,960 utterance pairs about movies | Crowd-translated | CC BY-SA 3.0 + GFDL | **C**: share-alike |
| [indian-transport-snam](https://github.com/sohampoddar26/indian-transport-snam) | Travel | Transport tweets, 12 grievance labels | Yes | GPL-3.0 | **C**: copyleft |
| [IPL dataset 2008–2023](https://baselight.app/u/kaggle/dataset/bhuvaneshprasad_ipl_dataset_2008_2023_only_dataset_you_need) | Entertainment | Match and ball stats | Facts | ODbL (snippet) | C: share-alike database |
| [IL-TUR](https://huggingface.co/datasets/Exploration-Lab/IL-TUR) | Legal | Judgment benchmark | Judgments | CC BY-NC-SA 4.0 | **D**: non-commercial |
| [LlamaLens-Hindi fake news](https://huggingface.co/datasets/QCRI/LlamaLens-Hindi/tree/main/fake-news) | News | Fake-news subset | Yes | CC BY-NC-SA 4.0 | **D**: non-commercial |
| [xPQA](https://huggingface.co/datasets/jinaai/xpqa) | Retail | 2,500 product questions per language incl. Hindi | Yes | Research only | **D**: mine question types only |
| [Flipkart reviews](https://huggingface.co/datasets/ml-hub/flipkart-reviews/commits/main/data/train-00000-of-00001.parquet); [E-Commerce FAQs](https://huggingface.co/datasets/NebulaByte/E-Commerce_FAQs) | Retail | ~40k reviews; help-centre FAQ | Yes | None shown | **D** |
| [Vakil](https://huggingface.co/datasets/ManjunathCode10x/Vakil_Indian_Legal_Dataset/blob/main/README.md) | Legal | 10K–100K JSON | Unknown | Custom "team-vakil" | D until licence read |
| [MedSumm](https://analyticsindiamag.com/iit-patna-releases-multimodal-hindi-english-medical-dataset/); [NLP4Health 2025](https://aclanthology.org/2025.nlpai4health-main.8.pdf) | Healthcare | 3,015 Hinglish patient queries; validated patient–professional dialogues | Closest to real | Not found | D until licence found |
| [FactDrill](https://zenodo.org/record/5854855); [HinFakeNews](https://aikosh.indiaai.gov.in/home/datasets/details/hinfakenews_2.html) | News | 22,435 fact-checks; ~68k Hindi articles | Yes | None found | D |
| [Grahak-Nyay / NyayChat](https://arxiv.org/html/2507.04854v1) | Retail, Telecom, Travel, Legal | 570 consumer judgments; 303 law-student dialogues | Judgments real, dialogues synthetic | Not released yet | Watch for release |
| [INDoRI](https://arxiv.org/abs/2309.10403v1); [IndicLegalQA](https://data.mendeley.com/datasets/gf8n8cnmvc/2) | Food; Legal | ~5,187 regional recipes; 10K judgment QA | Yes | Not found | D |
| [Cricinfo IPL commentary](https://baselight.app/u/kaggle/dataset/mhemendra_cricinfo_ipl_commentary/table/ipl2020_commentary_data) | Entertainment | Scraped commentary 2018–20 | Yes | None; scraped | **Avoid** |

Three practical rules follow. First, **use real text for slots and topics, not phrasing**. KCC queries are agent summaries, complaint tweets are written rather than spoken, and recipes are instructions. Spoken style must come from IndicVoices or from a second rewriting pass. Second, **telecom, education, household and food conversation have no real-text seed at all**. The best substitutes are category descriptions (Chakshu fraud types, UGC grievance categories, FSSAI complaint types) and the design rows above. Third, the healthcare and legal fact sets that are permissively licensed (HiMed, 169Pi, BhashaBench) are synthetic or exam-derived. They should feed fact-check cards, not dialogue style.

## Calendars shift topics: deadlines, monsoon and festival clusters

The measured seasonal evidence is thin but consistent. KCC is the only monthly series. **Plant-protection queries peak in February (33.0%) and September (34.9%)**, around rabi pests and kharif bollworm and blast. **Weather queries peak at monsoon onset (57.3% in July)**. **Scheme queries cluster in October–December (18.9–20.9%)**, which fits PM-KISAN instalment cycles (an inference, not confirmed by a source). Variety queries peak in May (5.8%), just before kharif sowing ([KCC HF mirror](https://huggingface.co/datasets/Omegaindebt/Kisan_Call_Centre_Transcripts)). Outside agriculture the measured shifts are event spikes. Dengue peaks in October ([ThePrint](https://theprint.in/health/india-sees-alarming-rise-in-dengue-cases-even-before-peak-season-steady-increase-over-past-4-years/2213823)), and increasingly occurs outside the monsoon ([Al Jazeera](https://www.aljazeera.com/news/2026/6/11/why-indias-deadly-dengue-crisis-is-now-no-longer-confined-to-the-monsoons)). About 6 in 10 Diwali-2025 online buyers hit return or refund problems ([Business Today](https://www.businesstoday.in/india/story/online-festive-shopping-blues-6-in-10-consumers-stuck-with-wrong-or-defective-products-they-couldnt-return-during-diwali-500419-2025-10-31)). An older data point: NCH e-commerce complaints rose 22% year on year in September 2018, linked to first-time online shoppers ([Business Today 2018](https://www.businesstoday.in/amp/latest/corporate/story/flipkart-vs-amazon-consumer-complaints-on-the-rise-as-sales-go-up-151257-2018-10-18)). RailMadad cleanliness complaints rose 50% in October–November ([The Week](https://www.theweek.in/wire-updates/national/2026/01/07/railway-asks-zones-to-firm-up-grievance-redressal-mechanism-as-cleanliness-complaints-rise-by-50.html)). AirSewa saw a winter surge from December to March ([Tribune](https://www.tribuneindia.com/news/india/amid-frequent-disruptions-flyers-filed-42000-plaints-in-3-5-months/)). CEIR phone recoveries set a record in October 2025, though the source does not attribute this to the festival. Two policy dates cut the calendar in two: LPG e-KYC from 1 October 2026, and the money-gaming ban from August 2025. National Lok Adalats sit on four fixed dates a year, so cheque-bounce, challan and bank-recovery rows should spike around them.

KCC query-type share by month (% of rows; June omitted because the mirror's June row is a sampling or coding artefact):

| month | weather | plant_protection | govt_schemes | market | fertilizer | nutrient | varieties | crop_insurance |
|---|---|---|---|---|---|---|---|---|
| Jan | 41.2 | 23.5 | 11.6 | 4.8 | 4.8 | 6.5 | 1.3 | 0.6 |
| Feb | 29.5 | 33.0 | 16.0 | 5.5 | 4.0 | 5.6 | 1.1 | 0.3 |
| Mar | 33.5 | 32.2 | 9.9 | 4.4 | 8.1 | 3.8 | 0.7 | 0.7 |
| Apr | 41.3 | 23.0 | 13.3 | 5.7 | 3.3 | 4.0 | 2.5 | 0.4 |
| May | 44.3 | 21.2 | 9.8 | 4.9 | 3.3 | 4.4 | 5.8 | 1.0 |
| Jul | 57.3 | 18.7 | 6.6 | 1.6 | 5.0 | 3.9 | 1.7 | 0.7 |
| Aug | 47.6 | 25.7 | 12.3 | 1.5 | 5.0 | 4.4 | 0.5 | 0.4 |
| Sep | 41.1 | 34.9 | 9.9 | 2.6 | 2.9 | 3.3 | 1.2 | 0.6 |
| Oct | 41.3 | 21.2 | 18.9 | 4.0 | 3.1 | 3.0 | 3.6 | 0.7 |
| Nov | 35.8 | 18.0 | 20.9 | 3.4 | 6.2 | 4.9 | 4.5 | 0.7 |
| Dec | 39.1 | 16.5 | 19.2 | 4.3 | 6.9 | 6.9 | 1.7 | 1.1 |

The cross-domain calendar below is a **design calendar** built from administrative dates and common knowledge. Items marked **(M)** have a measured or dated source cited in this report. Everything else is unmeasured, and exam and admission dates should be checked against current NTA, MCC, JoSAA and state notices.

| domain | Jan–Mar | Apr–Jun | Jul–Sep | Oct–Dec |
|---|---|---|---|---|
| Healthcare | board-exam anxiety calls; KFD in the Western Ghats; smog asthma (north) | heat stroke; Char Dham/Amarnath altitude sickness | monsoon diarrhoea; leptospirosis (Mumbai/Kerala); snakebite; dengue rising; Nipah alerts (Kerala) | dengue peak (M); Diwali burns; festival-feast gastritis and sugar spikes; smog from November |
| Government | tax-proof submission; property tax before 31 March; Haj applications | caste/income/domicile certificates for admissions; water tankers; Gulf-job PCC rush | ITR deadline 31 July; flood relief (Assam/Bihar); NSP scholarship window | festival train refunds; Jeevan Pramaan in November |
| Legal | Lok Adalat sitting; wedding-season noise and dowry tail | tenancy disputes in the moving season | scam waves year-round; Lok Adalat sitting | wedding-season dowry, noise and marriage registration; firecracker disputes (Delhi); festive consumer cases |
| Telecom | mela-ground congestion and lost phones; exam data packs | power-cut tower outages; student SIMs | flood outages; DTH rain fade; fibre cuts | phone-recovery record (M, Oct 2025); festive spam/fraud SMS; new-phone purchases; roaming in December |
| Retail & e-commerce | Republic Day sales; Holi quick-commerce; FY-end appliance deals | AC/cooler installs; school books and uniforms; wedding shopping | rakhi delivery delays; sale season begins late September | festive peak: non-delivery, wrong item, return refusals (M); Dhanteras gold; year-end gifting returns |
| Travel | fog delays (north); Magh Mela/Kumbh; Holi homecoming trains; AirSewa winter surge (M) | summer holidays; Char Dham opening; Amarnath registration; exam travel; wedding block bookings | landslides (Kedarnath/Himachal); flooded tracks; Kanwar yatra; monsoon trips | Chhath/Diwali trains and cleanliness complaints +50% (M); fare spikes; NYE hotel overbooking; airline disruption (M) |
| Agriculture | rabi pest peak (M); frost and hail | variety queries before kharif (M); cold-storage booking | weather peak at monsoon onset (M); kharif pest peak in September (M) | scheme/PM-KISAN queries 19–21% (M); crop-insurance high in December (M); marigold for Diwali |
| Education | RTE and nursery applications; Delhi EWS lottery (5 March 2025, M); board exams | results and re-evaluation; CUET; JEE/NEET counselling begins | new session: ragging, hostels; fee refunds to 30 September (M); scholarship portals | semester exams; scholarship deadlines |
| News | Union Budget on 1 February; state budgets; IPL from March | heatwaves; cyclones; results season; IPL | monsoon floods; cloudbursts; Olympics in Olympic years | AQI season; cyclones; festival prices; IPL auction |
| Daily life | Holi; tax and bill deadlines; winter geysers to February | water tankers (Bengaluru/Chennai/Delhi); AC servicing; high bills; moving and rent renewals | leaks and seepage; outages; waterlogging; dengue fogging; snakes (south); school reopening | Diwali deep-clean, pest control, maid bonus, kabadiwala; firecrackers and pets; LPG e-KYC peak from 1 Oct 2026 (M); wedding logistics |
| Food | Sankranti til-gud; Pongal; Holi thandai and gujiya; Ramzan in some years | mangoes, pickles, aam panna | pakoda weather; grain storage; hilsa (Bengal); Shravan fasting; Onam sadya | Navratri fasting; Durga Puja bhog; Diwali faral and mithai adulteration worries; Karva Chauth; Chhath thekua; wedding caterers; gajar halwa, saag; Christmas cake |
| Entertainment & sports | WPL (Feb–Mar); lit fests; marathons; IPL from March | IPL; summer camps; vacation gaming | rain-hit matches; Ganeshotsav prep; post-ban fantasy refunds (M, from Aug 2025) | garba passes; pandal hopping; Diwali releases and card parties; IPL auction; concert and Margazhi sabha season |

Regional switches matter as much as months. Two of them are measured. eSanjeevani volume is led by **Andhra Pradesh, West Bengal, Tamil Nadu, Karnataka and UP** ([PMC12558045](https://pmc.ncbi.nlm.nih.gov/articles/PMC12558045)). KCC rows are led by **UP (181k), Rajasthan (119k), Maharashtra (96k), MP (88k) and Haryana (70k)**, while the north-eastern states have under 1k each ([KCC HF mirror](https://huggingface.co/datasets/Omegaindebt/Kisan_Call_Centre_Transcripts)). The north-east is therefore a deliberate over-sampling target. The remaining switches are design:

| region | topics to switch on (design unless noted) |
|---|---|
| Kerala | Gulf migration and nurses' emigration paperwork; Nipah alerts; snakes in monsoon; Onam sadya; ISL football; boat races |
| Assam and the north-east | foreigners tribunals; floods; connectivity shutdowns and border roaming; duck and pig rearing; ginger/turmeric marketing; akhuni cooking; Hornbill; KCC under-coverage (M) |
| Delhi NCR | smog, purifiers and asthma; RERA; firecracker rows; EWS/DG lottery (M); RWA rules for domestic workers (M) |
| Maharashtra | housing societies and 7/12 extracts; MahaDBT schemes; RTE admissions (M); Ganpati; Nashik onion prices; Pandharpur wari; Diwali faral |
| Tamil Nadu, AP, Karnataka, Telangana | highest eSanjeevani use (M); KFD; Pongal and Jallikattu; Margazhi sabhas; Bengaluru/Chennai water tankers; FDFS fan clubs; Karnataka RTE refusals (M); shrimp ponds (coastal AP) |
| UP and Bihar | ration portability for migrants; MGNREGA wages; Chhath travel and thekua; largest KCC volumes (M) |
| Punjab and Haryana | stubble burning; paddy-to-maize switching; wheat urea timing |
| Rajasthan and Gujarat | locust; lumpy skin disease; mustard varieties; scorpion stings; garba |
| Himachal and Uttarakhand | apple scab and hail nets; landslides; Char Dham; monkeys (Shimla) |
| West Bengal and Odisha | Durga Puja; hilsa; potato cold storage; cyclones and fishing-harbour closures |

## What remains unknown

The largest gap is structural. **No Indian source measures the topics of everyday conversation**: what friends, families, neighbours or colleagues talk about, or how often. Every helpline share describes the service slice, not the 66% of rows that are conversational. Their weights are design choices. A month-by-topic distribution could be mined internally from the 2020–21 r/india dump or from search trends, but nobody has done it.

Within domains the gaps are specific. Healthcare lacks national 104, 108 and 14555 call-type shares and an eSanjeevani specialty mix, and its Tele-MANAS shares conflict. Government has no CPGRAMS grievance text. Legal has no Lok Adalat category counts for 2023–25 and no 1930 categories beyond the three scam types. Telecom has no 2025–26 operator complaint split, and the LocalCircles-for-TRAI PDF of December 2026 was not parsed. Retail's 2025 NCH shares come from a vendor blog citing a Lok Sabha reply that was not fetched. Travel has no national RailMadad head shares; the CAG report and the Railway Board letter that would supply them were not opened. Education has no NSP, e-Samadhaan or board-helpline counts. Daily life has no national electricity, water or LPG call-reason shares, and the LPG booking-gap rule rests on one outlet. Food has no FSSAI category split. In entertainment, the regional OTT share is unverified and the gaming Act's commencement date conflicts between sources (1 October 2025 vs 1 May 2026). The KCC mirror's June row is unusable, and the data.gov.in licence line could not be read directly. Licences for MedSumm, NLP4Health, IndicLegalQA, NyayaAnumana, FactDrill and HinFakeNews remain unknown.

## Conclusion

The research turns "find more unique scenarios" into a calibration problem. Uniqueness is now cheap: 1,013 tagged rows, crossed with persona, region and season, cover 30,000 dialogues per domain without repeating a situation. Realism is the harder half. The measured shares describe helpline traffic, which is the minority of what Indians actually talk about. The defensible design is a two-tier sampler. **Service and complaint slices follow the sourced shares** (KCC 2022+ mix, NCH 2025 split, eSanjeevani ranks, CPGRAMS, I4C), plus about 15–20% uniform mass for the tail. **Conversational slices follow declared design weights**, modulated by the calendar and region tables. Each design weight should be labelled as such, so it can be replaced when a measurement appears.

Two less obvious implications stand out. First, the freshest and most distinctive situations are policy shocks with dates: LPG biometric e-KYC (October 2026), the money-gaming ban (August 2025), the new criminal laws (2024), and Chakshu/CEIR fraud tooling. These need date-gating so that a dialogue set in 2024 does not mention 2026 rules. Second, real-text seeds supply slots, not voices. KCC's 38-character agent summaries and 2016 tweets tell the generator what people ask about, but not how they say it. Spoken Indian-English and Hinglish texture has to come from IndicVoices as the reference and from a dedicated spoken-style pass.
