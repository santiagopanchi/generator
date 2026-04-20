"""
Post-process script_summarizegroupdiscussion.json with natural, contradictory panel dialogue.
Run after gen_group_discussion.py if you want this style (8 variants, round-robin turns).
"""
import json
import re
from pathlib import Path

SCRIPT = Path(__file__).parent / "script_summarizegroupdiscussion.json"
WITH_AUDIO = Path(__file__).parent / "script_summarizegroupdiscussion_with_audio.json"


def variant_lines(v: int, t: str) -> tuple[list[str], list[str], list[str]]:
    if v == 0:
        a = [
            f"Honestly, I'd start with {t} by asking who actually benefits when we measure success the same way for every job.",
            f"Fair, but the hybrid studies on {t} aren't worthless—they're just noisy, and noisy data still beats gut feeling sometimes.",
            f"Practically, I'd pilot it in one unit and publish attrition and wellbeing alongside output, not instead of it.",
            f"So I think we agree on testing, even if we disagree on how much to read into early numbers.",
        ]
        b = [
            f"I get the instinct, but I don't buy that {t} can be scored fairly across teams—some work only shows up when something breaks.",
            f"That 'noisy data' line worries me: it gets used to justify quick mandates without fixing who pays for equipment and quiet space.",
            f"If you pilot, fund IT and childcare support first, or you're measuring privilege, not policy.",
            f"I wouldn't call what we have 'agreement'—I'd call it a ceasefire until someone independent audits the pilot.",
        ]
        c = [
            f"You're talking past each other a bit: one wants metrics, the other wants humility about metrics. Both can be true.",
            f"International examples of {t} fall apart when agencies issue three different guidance documents in one quarter.",
            f"Communicate trade-offs in plain language—if you hide the losers, the losers will shout later.",
            f"I'll settle for that: publish the misses, not just the wins, and reconvene after one full evaluation cycle.",
        ]
    elif v == 1:
        a = [
            f"My worry with {t} is we keep treating symptoms while the incentives stay crooked.",
            f"Still, incremental rules beat paralysis—I've seen {t} move when regulators set a floor, not a sermon.",
            f"We should fund enforcement, not just paper; otherwise it's theatre.",
            f"I'll concede enforcement is the hinge—without it, we're debating a brochure.",
        ]
        b = [
            f"I disagree that incrementalism is enough; {t} needs a hard deadline or industry waits us out.",
            f"Floors help, but one-size rules crush small players—I'd rather see tiered compliance by firm size.",
            f"Deadlines without technical assistance just shift costs onto workers. That's not neutral.",
            f"So we're stuck: you want speed, I want cushioning. That's a real fight, not a misunderstanding.",
        ]
        c = [
            f"Both of you are half right: deadlines create momentum, but blunt deadlines create backlash.",
            f"Pair the date with a help desk and templates—boring, but it cuts non-compliance that isn't malicious.",
            f"And publish who gets exemptions, or people assume corruption.",
            f"Fine—date plus support plus sunlight. I'm still sceptical it'll survive politics.",
        ]
    elif v == 2:
        a = [
            f"I think {t} is overhyped in the press and underfunded in practice—classic mismatch.",
            f"That doesn't mean do nothing; it means match ambition to staffing budgets.",
            f"I'd ring-fence evaluation money so the programme can't eat its own measurement.",
            f"We can argue hype forever; I'd rather steal money from glossy launches and pay evaluators.",
        ]
        b = [
            f"You're underestimating urgency—delay on {t} has real casualties, not just 'implementation details'.",
            f"Ring-fencing sounds neat until finance raids it next year. I've watched that movie.",
            f"If we wait for perfect staffing, we wait forever. Start messy, fix while moving.",
            f"So no, I'm not signing up for slow pilot purism when people need relief now.",
        ]
        c = [
            f"Hot take: you're both describing the same organisation under stress—speed and rigour pull opposite ways.",
            f"Protect a tiny evaluation unit politically—give it a boss who reports outside the programme.",
            f"And be honest in public: partial fixes now, fuller fix next budget. People handle truth better than spin.",
            f"I'll back that compromise if the messy start includes a real appeals process. No appeals, no legitimacy.",
        ]
    elif v == 3:
        a = [
            f"Can we admit {t} isn't a technical fix only—it's values in disguise?",
            f"Which is why I want public deliberation, not just expert panels.",
            f"Experts matter, but they disagree too; hiding disagreement doesn't help citizens.",
            f"I'll keep pushing participation even if it slows the rollout slightly.",
        ]
        b = [
            f"Participation can slow things to death—sometimes you need a decision, not another workshop on {t}.",
            f"Democracy isn't a luxury, but neither is missing a legislative window.",
            f"I'd time-box consultation: eight weeks, then decide, with written reasons.",
            f"If you don't cap it, organised interests capture the process. I've seen it.",
        ]
        c = [
            f"Time-boxing is sensible; so is publishing raw comments, not cherry-picked summaries.",
            f"And pay participants for serious engagement—otherwise you hear only the loud and retired.",
            f"After the cap, allow one judicial or ombudsman review on process fairness—not on policy merits.",
            f"That's workable. I still think we'll argue about {t} next year, but at least it won't be covert.",
        ]
    elif v == 4:
        a = [
            f"I'll be blunt: {t} gets used as a slogan by people who won't pay for it.",
            f"Show me the line item, not the press release.",
            f"If the money isn't there, say so—voters aren't children.",
            f"Transparency on cost is the least we owe.",
        ]
        b = [
            f"Blunt is fine, but shaming doesn't move budgets—coalitions do, and you're not building any with that tone.",
            f"Revenue options exist: polluter pays, progressive fees—pick one and defend it.",
            f"I won't apologise for asking who gets taxed. Someone always does.",
            f"We can fight about fairness of funding without pretending it's free.",
        ]
        c = [
            f"Tone aside, you're circling the same point: {t} needs a visible funding mechanism.",
            f"Publish a ten-year cash-flow alongside the policy. If it goes red, say where you'll cut or tax.",
            f"Sunset clauses help—force a vote to renew instead of drifting forever.",
            f"Agreed on publishing cash-flow; I'm less sure sunset helps complex systems, but we can test it.",
        ]
    elif v == 5:
        a = [
            f"From the field, {t} fails when front-line staff get a new form every month.",
            f"Stabilise the rules for two years—let people learn the dance.",
            f"Churn in guidance is a hidden tax on compliance.",
            f"Stability isn't sexy; it's load-bearing.",
        ]
        b = [
            f"I hear you, but stable can mean frozen—sometimes {t} needs updates when evidence flips.",
            f"Two years of wrong rules is expensive too—ask anyone who implemented the old standard.",
            f"I'd rather version software-style: clear changelog, predictable cadence.",
            f"So I'm against a blanket freeze; I'm for predictable release rhythm.",
        ]
        c = [
            f"You're arguing cadence versus stability—publish a calendar: major review every 24 months, patch window quarterly.",
            f"Train helpdesks before each patch; don't dump on municipalities Friday afternoon.",
            f"And measure confusion directly—survey implementers, not just headlines.",
            f"I can live with that calendar. I still think politics will break it, but try.",
        ]
    elif v == 6:
        a = [
            f"I think we're underestimating how much {t} depends on trust in institutions that people already doubt.",
            f"Repair trust first—smaller promises kept beat grand promises broken.",
            f"That might mean slower visible progress. I'm okay with that.",
            f"Speed without trust is just louder failure.",
        ]
        b = [
            f"Trust isn't a prerequisite you can manufacture in a workshop—it's earned by delivering services.",
            f"Waiting for trust can become an excuse to stall {t} indefinitely.",
            f"I'd ship a narrow win fast, even modest, and point to it.",
            f"Small visible wins, yes—but don't pretend a ribbon-cutting fixes structural distrust.",
        ]
        c = [
            f"Maybe the sequence is parallel: deliver something tangible while running honest repair on process.",
            f"Name failures publicly—people respect that more than cheerleading.",
            f"Third-party verification helps—NGOs, auditors, not only government press offices.",
            f"I'll sign up for parallel delivery and honest failure logs. Still hard, but less insulting than spin.",
        ]
    else:
        a = [
            f"If we only talk about {t} in national averages, we'll miss who's getting crushed locally.",
            f"Disaggregate data by region and income or don't bother.",
            f"Uniform policy with unequal pain isn't fair policy.",
            f"I'll die on that hill—averages lie.",
        ]
        b = [
            f"Disaggregation is expensive and can be weaponised—every mayor will lobby for carve-outs.",
            f"You'll turn {t} into a patchwork that nobody can navigate.",
            f"Sometimes blunt national rules protect weaker regions from local elites.",
            f"I push back on romanticising local nuance—it's often inequality with a postcode.",
        ]
        c = [
            f"You're both pointing at real failure modes: hiding local pain versus fragmenting rules.",
            f"National floor, local add-ons with capped complexity—boring hybrid.",
            f"Publish a map of outcomes so citizens see variance without needing a law degree.",
            f"That's clunky but honest. I don't love it, but I prefer clunky to blind or chaotic.",
        ]

    return (a, b, c)


def build_summary(t: str, v: int) -> str:
    tones = [
        f"Panellists dispute how to measure and fund {t}, with one side stressing pilots and evidence and another warning about pace and unfair burdens. A third voice pushes transparency and independent review. They do not fully resolve the tension but agree bad implementation would waste trust.",
        f"The discussion on {t} turns contentious around deadlines, support for smaller actors, and whether incremental reform helps or delays. Speakers clash on metrics versus lived experience, then sketch a compromise involving clearer communication and accountability.",
        f"On {t}, one speaker attacks hype versus funding; another demands urgency over slow pilots. They argue about evaluation independence and appeals, then settle loosely on publishing failures as well as wins.",
        f"Values versus speed frames {t}: participation versus decision deadlines. They argue, then accept bounded consultation with published raw input and time limits.",
        f"Funding and honesty dominate {t}: blunt talk about line items clashes with coalition-building. They converge partly on publishing costs and renewal votes.",
        f"Rule stability versus evidence updates splits the panel on {t}. They land on a scheduled review calendar and training before changes.",
        f"Trust and delivery trade-offs shape {t}: repair versus action. They agree on parallel small wins and third-party verification, without pretending trust is fixed quickly.",
        f"Local disaggregation versus national simplicity drives debate on {t}. They sketch a national floor with transparent regional maps and capped local add-ons.",
    ]
    return tones[v % len(tones)]


def build_keywords(t: str, v: int) -> list[str]:
    base = []
    for w in re.findall(r"[A-Za-z][a-z]+|[A-Za-z]+", t.replace("-", " ")):
        lw = w.lower()
        if len(lw) > 2 and lw not in base:
            base.append(lw)
    extra = [
        ["debate", "disagree", "evidence", "tradeoffs", "pilots", "fairness", "trust"],
        ["deadline", "compliance", "small", "firms", "enforcement", "audit", "tension"],
        ["urgency", "evaluation", "funding", "appeals", "transparency", "compromise"],
        ["consultation", "time", "citizens", "process", "review", "fairness"],
        ["budget", "revenue", "cost", "tax", "sunset", "cashflow"],
        ["rules", "guidance", "stability", "updates", "cadence", "training"],
        ["trust", "delivery", "failure", "verification", "institutions", "honesty"],
        ["local", "national", "data", "inequality", "floor", "complexity"],
    ][v % 8]
    for e in extra:
        if e not in base and len(base) < 12:
            base.append(e)
    return base[:12]


def main() -> None:
    data = json.loads(SCRIPT.read_text(encoding="utf-8"))
    voices_cycle = [
        ("en-US-Neural2-F", "en-US-Neural2-D", "en-GB-Neural2-C"),
        ("en-US-Neural2-D", "en-GB-Neural2-B", "en-US-Neural2-F"),
        ("en-GB-Neural2-C", "en-US-Neural2-F", "en-US-Neural2-D"),
    ]
    names_cycle = [
        ("Alice", "Brian", "Clara"),
        ("David", "Emma", "Frank"),
        ("Grace", "Henry", "Ivy"),
        ("Jack", "Kate", "Leo"),
        ("Mia", "Noah", "Olivia"),
        ("Paul", "Quinn", "Rachel"),
        ("Sam", "Tina", "Uma"),
        ("Victor", "Wendy", "Xavier"),
    ]

    for item in data:
        topic = item.get("topic") or item.get("name", "")
        i = int(item.get("id", 1)) - 1
        v = i % 8
        a, b, c = variant_lines(v, topic)
        n1, n2, n3 = names_cycle[i % len(names_cycle)]
        v1, v2, v3 = voices_cycle[i % len(voices_cycle)]
        item["speakers"] = [
            {"id": "speaker_1", "name": n1, "voice": v1, "lines": a},
            {"id": "speaker_2", "name": n2, "voice": v2, "lines": b},
            {"id": "speaker_3", "name": n3, "voice": v3, "lines": c},
        ]
        item["summary"] = build_summary(topic, v)
        item["keywords"] = build_keywords(topic, v)
        item["title"] = f"PTE Summarise Group Discussion - {topic}"

    SCRIPT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if WITH_AUDIO.exists():
        old = json.loads(WITH_AUDIO.read_text(encoding="utf-8"))
        by_id = {x.get("id"): x for x in data}
        out = []
        for row in old:
            rid = row.get("id")
            if rid in by_id:
                merged = dict(row)
                src = by_id[rid]
                merged["speakers"] = src["speakers"]
                merged["summary"] = src["summary"]
                merged["keywords"] = src["keywords"]
                merged["title"] = src["title"]
                out.append(merged)
            else:
                out.append(row)
        WITH_AUDIO.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Applied natural dialogue to {len(data)} records.")


if __name__ == "__main__":
    main()
