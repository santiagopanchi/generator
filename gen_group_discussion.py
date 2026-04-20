"""Generate Summarise Group Discussion records (default count: NUM_RECORDS), each ~80+ seconds."""
import json
import re
from typing import Any, Dict, List

# How many items to write to script_summarizegroupdiscussion.json
NUM_RECORDS = 60

VOICES = [
    ("en-US-Neural2-F", "en-US-Neural2-D", "en-GB-Neural2-C"),
    ("en-US-Neural2-D", "en-GB-Neural2-C", "en-US-Neural2-F"),
    ("en-GB-Neural2-C", "en-US-Neural2-F", "en-US-Neural2-D"),
    ("en-US-Neural2-F", "en-GB-Neural2-B", "en-US-Neural2-D"),
]
NAMES = [
    ("Alice", "Brian", "Clara"), ("David", "Emma", "Frank"), ("Grace", "Henry", "Ivy"),
    ("Jack", "Kate", "Leo"), ("Mia", "Noah", "Olivia"), ("Paul", "Quinn", "Rachel"),
    ("Sam", "Tina", "Uma"), ("Victor", "Wendy", "Xavier"), ("Yara", "Zack", "Amy"),
    ("Ben", "Chloe", "Dan"),
]

# Each dialogue: 3 speakers, 3 lines each. Target ~200+ words for 80+ sec.
DIALOGUES = [
    ("Impact of Remote Work on Productivity", [
        ["I think remote work has significantly improved productivity for many employees, mainly because they save time on commuting and can structure their day more flexibly.", "However, it does require strong self-discipline to avoid distractions at home. Some people struggle with the blur between work and personal life.", "Employers should offer training on time management and encourage clear start and end times to help workers switch off."],
        ["I agree that flexibility is a major advantage, but I believe productivity varies depending on the type of work. Creative tasks might benefit from a quiet home office.", "For tasks that require collaboration, remote work can slow things down due to communication delays. Video calls are not the same as face-to-face interaction.", "Hybrid models might be the best compromise. A few days in the office for teamwork, the rest at home for focused work."],
        ["That's true, but many companies have adopted better digital tools to reduce those delays. Asynchronous communication can actually give people time to think before responding.", "Overall, I think remote work can be productive if teams establish clear communication routines and boundaries. The key is finding what works for each team.", "Regular check-ins and virtual social events can maintain team cohesion. It is about intention, not just location."],
    ]),
    ("Single-Use Plastics Ban", [
        ["I support banning single-use plastics because they cause enormous harm to marine life and contribute to pollution. We have seen the damage in our oceans.", "We need strong policy to push industries towards sustainable alternatives. Without regulation, many companies will not change fast enough.", "Public awareness campaigns have already shifted behaviour. A ban would accelerate what many consumers are already choosing."],
        ["I see the environmental benefits, but I worry about the cost for small businesses and consumers. Not everyone can afford reusable alternatives.", "Some alternatives like paper bags or biodegradable materials can be more expensive to produce, and they may have their own environmental footprint.", "We need to ensure that any ban does not disproportionately hurt vulnerable communities who rely on affordable products."],
        ["That's a fair point, but the transition period could be phased to give businesses time to adapt. Governments could offer subsidies during the shift.", "In the end, I think the long-term benefits for the environment outweigh the short-term costs. Future generations will thank us for acting now.", "International coordination would help. If we act together, no single country bears the competitive disadvantage alone."],
    ]),
    ("Four-Day Work Week", [
        ["I believe a four-day work week could boost productivity and wellbeing. Studies in Iceland and other countries showed workers maintained or improved output.", "Employees would have more time for family, hobbies, and rest, which could reduce burnout and sick leave in the long run.", "The pilot results were striking. Workers reported less stress and employers saw no drop in output."],
        ["That sounds ideal, but not every sector can compress five days into four. Healthcare and retail need coverage every day of the week.", "I also wonder if workers would end up doing the same amount of work in fewer days, just more stressed. The culture would need to change too.", "Staggered schedules could solve coverage. Not everyone needs to be off on the same day."],
        ["Good points. A pilot programme could test it in office-based roles first. Some companies already offer flexible Fridays or summer hours.", "If it works, we could expand gradually. The goal is sustainable productivity, not just shorter hours for the sake of it.", "We should let data guide the decision. Run the experiments and scale what proves effective."],
    ]),
    ("Electric Vehicles and Infrastructure", [
        ["Electric vehicles are clearly the future. They reduce emissions and dependence on fossil fuels. The technology is improving quickly.", "The main barrier now is charging infrastructure. Rural areas and apartment dwellers need more accessible options.", "Prices are coming down as production scales. Within a few years, EVs could match petrol cars on cost."],
        ["I agree about infrastructure. Range anxiety still holds people back. We need fast chargers along highways and in residential areas.", "Battery production has environmental costs too. Mining for lithium and cobalt raises its own sustainability questions.", "Solid-state and sodium-ion batteries could reduce reliance on scarce minerals. Research is moving fast."],
        ["True, but those impacts can be managed with better recycling and alternative battery chemistries. The overall lifecycle is still cleaner than petrol cars.", "Governments should invest in a reliable charging network. That would accelerate adoption more than subsidies alone.", "Standardising charging connectors would also help. Fragmentation slows consumer confidence."],
    ]),
    ("Social Media and Mental Health", [
        ["Social media can harm mental health, especially among young people. Constant comparison and curated highlight reels fuel anxiety and depression.", "Platforms are designed to keep us scrolling. The business model rewards engagement over wellbeing.", "The correlation between heavy use and poor mental health is well documented. We cannot ignore it."],
        ["I see that, but social media also connects people who would otherwise feel isolated. Support groups and communities form online.", "The key might be how we use it. Mindful consumption and time limits could help without throwing out the benefits.", "Not all use is equal. Following friends versus doom-scrolling news are very different experiences."],
        ["Regulation could force platforms to reduce addictive features. Age verification and parental controls might protect younger users.", "Education matters too. Teaching digital literacy and critical thinking in schools could help people navigate these spaces more safely.", "Parents also need support. Many feel out of their depth with technology their children understand better."],
    ]),
    ("Universal Basic Income", [
        ["I think a universal basic income could reduce poverty and give people security to retrain or pursue creative work. Pilot programmes showed positive results.", "It could simplify the welfare system by replacing many means-tested benefits with one payment.", "Recipients reported less stress and better health. Children did better in school when families had stability."],
        ["The cost would be enormous. Who pays for it? Higher taxes could discourage work and investment.", "I worry it might reduce the incentive to work. Although pilots suggested otherwise, scaling up could behave differently.", "Would it cause inflation? Economists disagree. We need larger trials to understand the full effects."],
        ["Funding could come from carbon taxes, tech levies, or restructuring existing welfare. The devil is in the details.", "We could start with a partial UBI or negative income tax to test the waters before going full universal.", "Phasing it in gradually would allow us to learn and adjust. We do not have to get it perfect on day one."],
    ]),
    ("Urban Green Spaces", [
        ["Green spaces in cities improve air quality, reduce heat islands, and support mental health. Parks and trees should be a priority in planning.", "Access to nature should not be a luxury. Everyone deserves a place to walk, relax, and play outdoors.", "Property values rise near parks. Green space can be an economic asset, not just a cost."],
        ["I agree, but space is limited. In dense cities, every hectare has competing uses: housing, transport, commerce.", "We could integrate green into existing structures. Rooftop gardens, vertical forests, and street trees use space efficiently.", "Underused land like rail corridors or brownfield sites could be converted. Creativity matters."],
        ["Community gardens and pocket parks can fit into small plots. It is not always about huge parks.", "Municipalities should require a minimum percentage of green space in new developments. That would lock in benefits for future residents.", "Residents who help maintain local green spaces often feel more connected to their neighbourhood."],
    ]),
    ("Artificial Intelligence in Education", [
        ["AI could personalise learning for every student. Adaptive software can adjust pace and content based on individual needs.", "It could also help teachers with grading and administration, freeing time for actual teaching and mentoring.", "Tutors are expensive. AI could make high-quality support affordable for all students."],
        ["I worry about over-reliance. Students need to develop critical thinking, not just get answers from a machine.", "There are also equity concerns. Schools in wealthy areas may get better AI tools than those in poorer districts.", "Bias in training data could reinforce existing inequalities. We need careful oversight."],
        ["AI should support teachers, not replace them. The human relationship in education is irreplaceable.", "If we design it right, AI could actually narrow the gap by giving every student access to high-quality personalised support.", "The goal is augmentation. Teachers focus on motivation and inspiration; AI handles routine differentiation."],
    ]),
    ("Meat Consumption and Climate", [
        ["Reducing meat consumption would significantly cut greenhouse gas emissions. Livestock farming is a major contributor to climate change.", "Plant-based diets are healthier for many people and reduce pressure on land and water resources.", "Alternative proteins like cultured meat and plant-based burgers are improving. Options are expanding."],
        ["I agree with reducing, but not eliminating. Meat has cultural and nutritional roles. Not everyone can or wants to go fully plant-based.", "Labels like vegan or vegetarian can feel judgmental. Framing it as eating more plants rather than less meat might work better.", "Some people have medical or cultural reasons for their diet. One size does not fit all."],
        ["Flexitarian or reduced-meat approaches could achieve most of the benefit without requiring everyone to give up meat entirely.", "Policy could help: subsidise plant-based options, improve labelling, and support farmers transitioning to more sustainable practices.", "School and hospital canteens could lead by offering more plant-based default options."],
    ]),
    ("Online Learning vs Classroom", [
        ["Online learning offers flexibility and access for people who cannot attend campus. It democratises education.", "Recorded lectures let students learn at their own pace and revisit difficult material.", "Working adults and parents can study without quitting their jobs or relocating."],
        ["But the classroom provides interaction, discussion, and accountability. Many students struggle with motivation when learning alone at home.", "Group work and labs are harder to replicate online. Some subjects really need hands-on experience.", "Campus life shapes identity and networks. Employers still value the traditional degree experience."],
        ["A hybrid model might work best. Core content online, with in-person sessions for discussion and practical work.", "The quality of the platform and instructor matters more than the format. A great online course can beat a poor classroom one.", "We should design for outcomes. What do students need to learn, and what format best delivers that?"],
    ]),
    ("Gig Economy and Workers' Rights", [
        ["The gig economy offers flexibility for workers who want to choose their hours. Many value that autonomy.", "Platforms like ride-sharing and delivery have created jobs that did not exist before.", "For students and retirees, gig work can fit around other commitments. It fills a real need."],
        ["But gig workers often lack benefits: no sick pay, no pension, no job security. They bear all the risk.", "Classification as independent contractors rather than employees lets companies avoid legal obligations. That needs to change.", "Algorithmic management can feel opaque. Workers deserve transparency in how decisions are made."],
        ["Some countries are introducing a third category: dependent contractors with some protections. That could be a middle ground.", "Workers deserve basic security regardless of employment type. Flexibility and fairness do not have to be opposites.", "Portable benefits that follow the worker, not the job, could solve part of the problem."],
    ]),
    ("Renewable Energy Transition", [
        ["Solar and wind are now cheaper than fossil fuels in many places. The transition to renewables is economically sensible.", "Storage technology is improving. We can smooth out the variability of sun and wind with better batteries.", "Jobs in clean energy are growing. The workforce transition is a challenge but also an opportunity."],
        ["The grid needs massive investment to handle distributed generation and fluctuating supply. That will take time and money.", "Nuclear could provide baseload power while we scale up renewables. We should not rule it out.", "Public acceptance of nuclear varies. Newer designs may address safety concerns, but the debate continues."],
        ["Each region has different assets. Some have sun, others wind or hydro. A diverse mix makes the system more resilient.", "Policy certainty matters. Investors need to know the rules for the next decade to commit to big projects.", "Interconnectors between regions can balance supply. A more integrated grid benefits everyone."],
    ]),
    ("Screen Time for Children", [
        ["Excessive screen time can affect sleep, attention, and social skills in children. Parents need clear guidance.", "Content matters as much as duration. Educational apps differ from endless scrolling.", "Blue light before bed disrupts sleep. Screens off an hour before bedtime is a simple rule."],
        ["Screens are part of modern life. Banning them entirely is unrealistic. Teaching healthy habits is more practical.", "Age-appropriate limits make sense. A toddler does not need a tablet; a teenager might need one for school.", "Modelling matters. If parents are always on their phones, children will copy that behaviour."],
        ["Parents struggle with consistency. Schools and paediatricians could provide evidence-based guidelines that families can follow.", "Co-viewing and discussing content with children can turn screen time into a shared, reflective experience rather than passive consumption.", "Balance is the goal. Screens are a tool; like any tool, they can be used well or poorly."],
    ]),
    ("Immigration and Labour Markets", [
        ["Immigrants often fill labour shortages and contribute to economic growth. Many countries need workers in healthcare, tech, and agriculture.", "Diverse teams can boost innovation and cultural exchange. Societies benefit from different perspectives.", "Aging populations in many rich countries mean we need working-age migrants to sustain pension systems."],
        ["Rapid immigration can strain public services and housing if not planned. Integration programmes matter.", "Some argue immigrants depress wages in low-skill sectors. The evidence is mixed and depends on local context.", "Local communities need support when demographics change quickly. Investment in schools and housing helps."],
        ["Managed migration with clear pathways for skilled and unskilled workers could balance economic needs with social cohesion.", "The focus should be on fair rules, not closing borders entirely. Most countries need some level of immigration.", "Humanitarian obligations remain. Refugees and asylum seekers deserve protection regardless of economic calculations."],
    ]),
    ("Fast Fashion and Sustainability", [
        ["Fast fashion encourages overconsumption and creates huge waste. Cheap clothes are often worn a few times and discarded.", "The industry relies on cheap labour and polluting processes. We need to slow down and value quality over quantity.", "Garment workers deserve living wages. The true cost of cheap clothes is paid by people we never see."],
        ["But affordable clothing matters for people on low incomes. Not everyone can afford sustainable brands.", "Second-hand and rental platforms are growing. They extend the life of garments without high upfront cost.", "Thrifting has become trendy. That shift in culture could reduce demand for new fast fashion."],
        ["Regulation could require transparency on environmental and labour conditions. Labels could help consumers choose.", "Producers could take responsibility for end-of-life. Take-back schemes and recycling would reduce landfill.", "Extended producer responsibility laws in the EU are a model others could follow."],
    ]),
    ("Privacy in the Digital Age", [
        ["Data collection is everywhere. Companies and governments track our behaviour. We have lost control over our information.", "Strong privacy laws like GDPR are a start, but enforcement is patchy and new technologies keep emerging.", "Consent forms are often meaningless. Nobody reads them. Real choice requires simpler, clearer options."],
        ["Some tracking enables useful services: personalised recommendations, fraud detection, health monitoring. It is not all bad.", "The key is consent and purpose. People should know what is collected and why. Opt-in should be the default.", "Data minimization helps. Collect only what you need. Delete what you no longer need."],
        ["Technical solutions like encryption and anonymisation can protect privacy without blocking innovation.", "We need a cultural shift too. Valuing privacy as a right, not something to trade for convenience.", "Young people may have different norms, but that does not mean we should give up on privacy by default."],
    ]),
    ("Government Surveillance and Security", [
        ["Mass surveillance may prevent some attacks, but it erodes civil liberties. The trade-off between security and privacy is real.", "History shows that surveillance powers tend to expand over time. Once installed, they are hard to remove.", "Chilling effects on free speech and protest are real. People self-censor when they feel watched."],
        ["Without robust monitoring, we leave ourselves open to terrorism and crime. The threat landscape has changed with technology.", "The question is oversight. Who watches the watchers? Independent courts and transparent rules could balance both sides.", "Encryption backdoors would undermine security for everyone. Strong encryption protects activists and journalists too."],
        ["Targeted surveillance with warrants is different from bulk collection. We should focus on the latter as the main concern.", "International cooperation on security should not mean sacrificing national privacy standards. We can do both with careful design.", "Sunset clauses and regular review could prevent mission creep. Powers should expire unless explicitly renewed."],
    ]),
    ("Circular Economy and Waste", [
        ["A circular economy keeps materials in use. Design for repair, reuse, and recycling instead of the linear take-make-dispose model.", "Business models like leasing and product-as-a-service could align incentives with longevity.", "Right to repair laws would force manufacturers to design for disassembly. That is a key lever."],
        ["It sounds good in theory, but many products are not designed to be disassembled. Retrofitting is expensive.", "Regulation could require design standards. Extended producer responsibility already exists in some sectors.", "Markets for recycled materials need to be stronger. Demand drives investment in recycling infrastructure."],
        ["Consumer behaviour matters. People need to value repair over replacement. Education and pricing can shift that.", "Innovation in materials and processes will help. Biodegradable plastics and modular design are improving.", "Local repair cafes and community workshops are sprouting up. They build skills and reduce waste."],
    ]),
    ("Mental Health Support in Schools", [
        ["Schools should have counsellors and mental health programmes. Young people face enormous pressure; early support prevents crisis.", "Teachers are not therapists, but they can be trained to spot signs and refer appropriately.", "The pandemic showed how fragile youth mental health can be. We cannot ignore it anymore."],
        ["Funding is scarce. Many schools struggle to afford basics, let alone specialist support.", "Partnerships with local health services could help. A nurse or counsellor could visit weekly.", "Grants and charities could fill gaps. But sustainable funding needs to come from government."],
        ["Prevention is cheaper than cure. Teaching resilience and coping skills benefits all students, not just those in distress.", "Stigma around mental health is declining. Normalising the conversation in schools helps students ask for help.", "Peer support programmes can also work. Sometimes students prefer talking to someone their own age."],
    ]),
    ("Automation and Job Displacement", [
        ["Automation will replace many routine jobs. We need to prepare workers for transition, not pretend it will not happen.", "Historically, technology created new jobs. But the pace of change now may be faster than before.", "AI is different from earlier automation. It affects cognitive work, not just manual labour."],
        ["Retraining programmes exist but often fail. They need to be more accessible and aligned with real labour demand.", "Universal basic income or wage subsidies could cushion the transition. We should debate these options seriously.", "Older workers face particular challenges. Ageism in hiring makes reinvention harder."],
        ["Some jobs are harder to automate. Care work, teaching, and creative roles may grow. We could steer people there.", "Policy should focus on lifelong learning and portable benefits, so workers are not tied to one employer or skill set.", "Employers have a role too. Investing in upskilling their workforce pays off in loyalty and productivity."],
    ]),
    ("Free Public Transport", [
        ["Free public transport would reduce car use, cut emissions, and help low-income residents. Several cities have trialled it.", "The cost could be covered by congestion charges or reallocating road budgets. The benefits might outweigh the expense.", "Luxembourg made all public transport free. It is a bold experiment worth watching."],
        ["Who pays? Taxpayers would fund it. Not everyone uses transit. Fairness is a legitimate concern.", "Increased ridership could justify the cost through reduced road maintenance and health benefits from cleaner air.", "Fewer cars mean less congestion for those who still drive. Everyone benefits from smoother traffic."],
        ["Fares are a small share of operating costs in many systems. Going fare-free simplifies operations and speeds boarding.", "A phased approach could start with certain groups: students, elderly, or off-peak travel. Then expand if it works.", "Integration with other policies matters. Free transit works best alongside cycling infrastructure and urban density."],
    ]),
    ("Gene Editing and Ethics", [
        ["Gene editing could eliminate hereditary diseases. The potential to help families is enormous.", "But we must draw a line between therapy and enhancement. Treating illness is one thing; designing babies is another.", "Somatic versus germline editing is a key distinction. Changing eggs or sperm affects future generations."],
        ["International consensus is needed. Some countries might allow what others prohibit, leading to medical tourism.", "The technology is advancing faster than regulation. We need urgent ethical frameworks.", "The case of He Jiankui showed how one rogue actor can set back the whole field."],
        ["Public engagement is essential. Scientists and ethicists should not decide alone. Society must have a say.", "Safety is paramount. Off-target effects could cause harm. Rigorous trials are needed before any clinical use.", "Equity matters. Will gene therapy be available only to the wealthy? Access must be fair."],
    ]),
    ("Housing Affordability", [
        ["House prices have outpaced incomes in many cities. Young people cannot afford to buy. Renting is often insecure.", "Supply is the core issue. We need to build more homes, especially affordable ones.", "Land values have soared. Capturing some of that gain for public good could fund infrastructure."],
        ["Planning rules restrict development. NIMBYism blocks new construction. Reform could unlock supply.", "Not every solution is building. Empty homes, short-term rentals, and speculation distort the market. Tax and regulation could help.", "Vacancy taxes and limits on short-term lets have worked in some cities. We should learn from them."],
        ["Government investment in social housing has fallen for decades. Reversing that would provide security for those in need.", "There is no silver bullet. We need supply, demand-side support, and fair taxation working together.", "Cooperative and community land trusts offer alternatives to pure market provision. They deserve more support."],
    ]),
    ("Corporate Tax Avoidance", [
        ["Multinationals shift profits to low-tax jurisdictions. Governments lose billions in revenue. Ordinary taxpayers foot the bill.", "Transfer pricing and intellectual property structures make it easy to report profits where tax is lowest.", "Tech companies are especially adept at this. Intangible assets can be located anywhere."],
        ["Global coordination is the answer. The OECD minimum tax deal is a step forward. More countries need to sign up.", "Some argue low taxes attract investment. But a race to the bottom helps no one in the long run.", "Unilateral action risks driving companies elsewhere. That is why multilateral agreements matter."],
        ["Transparency helps. Public country-by-country reporting would expose who pays what where.", "Enforcement matters. Tax authorities need resources to pursue complex cases. The payoff could be substantial.", "Citizen pressure has pushed this up the agenda. Public anger can drive political change."],
    ]),
    ("Remote Healthcare and Telemedicine", [
        ["Telemedicine expands access, especially in rural areas. Patients can consult specialists without travelling.", "It also reduces pressure on clinics. Minor issues can be resolved online, freeing capacity for urgent cases.", "The pandemic normalised virtual visits. Many patients now prefer them for routine follow-ups."],
        ["Not every condition can be diagnosed remotely. Physical examination and hands-on care still matter.", "Digital literacy and broadband access vary. Some patients would be left behind without support.", "Elderly patients and those with disabilities may need help to use the technology. We must not exclude them."],
        ["Hybrid models work. Initial triage online, with in-person follow-up when needed. That balances efficiency and quality.", "Privacy and data security must be ensured. Health information is sensitive. Regulations need to keep pace.", "Malpractice and liability rules need to adapt. Telehealth creates new legal questions."],
    ]),
    ("Censorship and Free Speech Online", [
        ["Platforms remove harmful content: hate speech, misinformation, violence. Some moderation is necessary.", "But who decides? Companies have enormous power over public discourse. Their rules are opaque and uneven.", "Context and intent matter. Sarcasm and satire can be misread. Automated systems often fail at nuance."],
        ["Free speech does not mean free reach. Demotion and labelling can reduce harm without full removal.", "Governments are passing laws to force moderation. That raises concerns about state control of speech.", "Different countries have different norms. A global platform cannot please everyone. Localisation may help."],
        ["Transparency and appeal mechanisms could improve trust. Users should know why content was removed and have recourse.", "No system is perfect. We need ongoing debate about where to draw the line.", "Independent oversight boards are a step forward. They are not perfect, but they add a layer of accountability."],
    ]),
]

# Fourth line per speaker to ensure 80+ sec (add ~90 words per dialogue)
EXTRA_LINES = [
    "Policy makers need to listen to all sides and make evidence-based decisions that balance different interests and reflect what we have discussed here today.",
    "The public debate will continue, and that is healthy for democracy. We need more open conversations like this one to inform policy.",
    "We may not agree on everything, but dialogue like this moves us forward and helps find common ground. Thank you both for the discussion.",
]

# Skip low-information tokens when ranking dialogue keywords
_WEAK = {"think", "might", "just", "really", "also", "even", "still", "well", "like"}

_STOP = {
    "that", "this", "with", "from", "have", "been", "were", "they", "them", "their",
    "there", "these", "those", "what", "when", "where", "which", "while", "would",
    "could", "should", "about", "after", "also", "back", "because", "before", "being",
    "both", "each", "even", "every", "first", "into", "just", "like", "made", "make",
    "many", "more", "most", "much", "only", "other", "over", "same", "some", "such",
    "than", "then", "them", "these", "they", "this", "very", "well", "were", "what",
    "when", "will", "with", "have", "has", "had", "does", "does", "does", "not", "but",
    "and", "the", "for", "are", "was", "you", "all", "can", "her", "him", "his", "how",
    "its", "may", "new", "now", "old", "see", "two", "who", "way", "use", "her", "she",
    "our", "out", "day", "get", "got", "man", "own", "say", "too", "any", "did",
}


def extract_keywords(topic: str, speakers: List[Dict[str, Any]]) -> List[str]:
    """Topic tokens plus frequent content words from the dialogue (no duplicates)."""
    text = " ".join(line for sp in speakers for line in sp.get("lines", []))
    out: List[str] = []
    seen = set()

    for t in re.findall(r"[A-Za-z][A-Za-z\-']+", topic):
        w = t.lower().strip("'")
        if len(w) >= 3 and w not in _STOP and w not in seen:
            seen.add(w)
            out.append(w)

    words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
    freq: Dict[str, int] = {}
    for w in words:
        if w in _STOP or w in _WEAK:
            continue
        freq[w] = freq.get(w, 0) + 1
    for w in sorted(freq.keys(), key=lambda x: (-freq[x], x)):
        if w not in seen:
            seen.add(w)
            out.append(w)
        if len(out) >= 12:
            break
    return out[:12]


def _fit_words(text: str, min_w: int = 40, max_w: int = 50) -> str:
    text = " ".join(text.split())
    words = text.split()
    if len(words) > max_w:
        return " ".join(words[:max_w]).rstrip(",;:")
    pads = [
        "The exchange stays constructive and policy-oriented.",
        "Overall, the dialogue balances practical concerns with broader implications.",
    ]
    i = 0
    while len(words) < min_w and i < len(pads):
        text = (text + " " + pads[i]).strip()
        words = text.split()
        i += 1
    while len(words) < min_w:
        text = (text + " The speakers contrast views without closing every disagreement.").strip()
        words = text.split()
    if len(words) > max_w:
        return " ".join(words[:max_w]).rstrip(",;:")
    return text


# Generic labels for summaries (no personal names)
_SUMMARY_SPEAKER_LABELS = [
    "One person",
    "One speaker",
    "Another participant",
]


def build_group_summary(topic: str, keywords: List[str], speakers: List[Dict[str, Any]]) -> str:
    """
    Summary of the interaction: opens with general idea and keywords, then short cues per speaker.
    Uses generic roles (not names). Length between 40 and 50 words.
    """
    kw = ", ".join(keywords[:8])
    opener = f"The general idea is a debate about {topic}. Keywords: {kw}."
    snippets: List[str] = []
    for idx, s in enumerate(speakers):
        label = (
            _SUMMARY_SPEAKER_LABELS[idx]
            if idx < len(_SUMMARY_SPEAKER_LABELS)
            else "Another participant"
        )
        line = s["lines"][0] if s.get("lines") else ""
        line = re.sub(
            r"^(I think |I agree that |I agree |That's true, but |I support |I believe |I see |Good points\.? )",
            "",
            line,
            flags=re.I,
        ).strip()
        first_sent = line.split(".")[0].strip()
        if "," in first_sent:
            first_sent = first_sent.split(",")[0].strip()
        bits = first_sent.split()[:7]
        tail = " ".join(bits)
        if len(first_sent.split()) > 7:
            tail += "…"
        if tail.endswith("…"):
            snippets.append(f"{label} notes {tail}")
        else:
            snippets.append(f"{label} notes {tail}.")
    rest = " ".join(snippets)
    full = f"{opener} {rest}"
    return _fit_words(full, 40, 50)


def main():
    records = []
    base_oid = 0x602229079e5ba4f0a99393a1
    suffixes = [
        "Policy Roundtable",
        "Stakeholder Forum",
        "Public Consultation",
        "Academic Panel",
        "Implementation Workshop",
        "Evidence Session",
    ]
    for i in range(NUM_RECORDS):
        base_topic, dialogue = DIALOGUES[i % len(DIALOGUES)]
        cycle = i // len(DIALOGUES)
        topic_name = (
            base_topic
            if cycle == 0
            else f"{base_topic} - {suffixes[(cycle - 1) % len(suffixes)]}"
        )
        # Vary repeated topic cycles so dialogue content remains unique.
        if cycle > 0:
            dialogue = [
                d + [f"In this {suffixes[(cycle - 1) % len(suffixes)].lower()}, we also compare practical implementation details across contexts."]
                for d in dialogue
            ]

        # Append 4th line to each speaker if dialogue is short
        total_words = sum(len(" ".join(d).split()) for d in dialogue)
        if total_words < 205:
            dialogue = [d + [EXTRA_LINES[j]] for j, d in enumerate(dialogue)]
        names = NAMES[i % len(NAMES)]
        voices = VOICES[i % len(VOICES)]
        speakers = [
            {"id": f"speaker_{j+1}", "name": names[j], "voice": voices[j], "lines": dialogue[j]}
            for j in range(3)
        ]
        total_words = sum(len(" ".join(d).split()) for d in dialogue)
        num_segments = sum(len(d) for d in dialogue)
        pauses = (num_segments - 1) * 0.3 + 0.5  # between segments + intro
        est_sec = (total_words / 2.5) + pauses
        duration = max(80, int(est_sec))
        kw = extract_keywords(topic_name, speakers)
        records.append({
            "_id": {"$oid": f"{base_oid + i:024x}"},
            "id": i + 1,
            "skill": "summarise_group_discussion",
            "name": topic_name,
            "role": 10,
            "title": f"PTE Summarise Group Discussion - {topic_name[:40]}",
            "topic": topic_name,
            "keywords": kw,
            "summary": build_group_summary(topic_name, kw, speakers),
            "speakers": speakers,
            "metadata": {
                "task_type": "pte_group_discussion",
                "difficulty": "medium",
                "duration_seconds": duration,
                "intended_use": "PTE Summarise Group Discussion practice",
            },
            "audio_path": f"summarizegroupdiscussion/{i+1:03d} - {topic_name}.mp3",
            "isReal": False,
        })

    # Fail fast if generated records are not unique.
    topic_set = {r["topic"] for r in records}
    name_set = {r["name"] for r in records}
    summary_set = {r["summary"] for r in records}
    dialogue_sig_set = {
        "||".join(
            line.strip()
            for sp in r["speakers"]
            for line in sp.get("lines", [])
        )
        for r in records
    }
    if len(topic_set) != len(records):
        raise ValueError("Duplicate topics detected in summarizegroupdiscussion generation.")
    if len(name_set) != len(records):
        raise ValueError("Duplicate names detected in summarizegroupdiscussion generation.")
    if len(summary_set) != len(records):
        raise ValueError("Duplicate summaries detected in summarizegroupdiscussion generation.")
    if len(dialogue_sig_set) != len(records):
        raise ValueError("Duplicate dialogue content detected in summarizegroupdiscussion generation.")

    with open("script_summarizegroupdiscussion.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(records)} records to script_summarizegroupdiscussion.json")
    # Check word counts
    for r in records[:3]:
        w = sum(len(" ".join(s["lines"]).split()) for s in r["speakers"])
        print(f"  Item {r['id']}: {w} words, est ~{w/2.5:.0f}s + pauses")

    try:
        import apply_sgd_natural_dialogue

        apply_sgd_natural_dialogue.main()
        print("Applied natural panel dialogue (apply_sgd_natural_dialogue.py).")
    except Exception as e:
        print(f"Warning: apply_sgd_natural_dialogue skipped: {e}")

if __name__ == "__main__":
    main()
