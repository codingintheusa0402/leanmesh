#!/usr/bin/env python3
"""Generate six fictional reports (templates + seed) with planted facts and two contradictions."""
import argparse
import json
import os
import random

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
CITIES = ["Port Alderny", "Kestrel Bay", "Dunmarrow", "Velmoor Heights", "Ostrava Fen", "Harrowgate Quay"]
CAUSES = ["solder voids on the relay board", "a mis-seated gasket on the intake manifold", "an out-of-spec capacitor lot", "a cracked lens coating"]
TEAMS = ["the calibration group", "the field team", "regional operations", "the platform team", "quality assurance", "the supplier council"]
TOPICS = ["calibration drift", "enclosure sealing", "supplier lead times", "dashboard latency", "packaging redesign", "training material",
          "spare part stocking", "returns handling", "install guides", "battery sourcing", "cable strain relief", "label printing"]
OPENERS = ["During the review period", "In the latest cycle", "According to the working group", "As discussed at the monthly sync",
           "Looking at the trailing quarter", "Following the site visits"]
MIDDLES = ["{team} reported steady progress on {topic}", "{team} flagged {topic} as a recurring item with a modest backlog",
           "{topic} was reviewed by {team} with no change to the plan", "work on {topic} moved ahead while {team} tracked open questions",
           "{team} compared two options for {topic} and kept the current approach"]
CLOSERS = ["The item remains on the standing agenda.", "No escalation was needed.", "A follow-up note will be circulated.",
           "Owners were confirmed during the call.", "The next checkpoint is scheduled for the following cycle.",
           "Documentation was updated accordingly."]


def para(rnd):
    s = []
    for _ in range(rnd.randint(3, 4)):
        s.append("%s, %s. %s" % (rnd.choice(OPENERS), rnd.choice(MIDDLES).format(team=rnd.choice(TEAMS), topic=rnd.choice(TOPICS)), rnd.choice(CLOSERS)))
    return " ".join(s)


def build_doc(title, intro, planted, rnd, n_paras=34):
    paras = [para(rnd) for _ in range(n_paras)]
    heads = ["## Section %d: %s" % (i + 1, rnd.choice(TOPICS).title()) for i in range(n_paras // 4 + 1)]
    pos = sorted(rnd.sample(range(3, n_paras - 2), len(planted)))
    for p, text in zip(pos, planted):
        paras[p] = paras[p] + " " + text
    out = ["# %s" % title, "", intro, ""]
    for i, p in enumerate(paras):
        if i % 4 == 0:
            out += [heads[i // 4], ""]
        out += [p, ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--seed", type=int, default=404)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    warm = rnd.randint(38, 57)
    cert = "CX-%05d" % rnd.randint(10000, 99999)
    batch = "K-%04d-R" % rnd.randint(1000, 9999)
    cause = rnd.choice(CAUSES)
    sla = rnd.choice([3, 5, 7])
    fw = rnd.randint(11, 29)
    quarter = rnd.randint(1, 4)
    city = rnd.choice(CITIES)
    other_city = rnd.choice([c for c in CITIES if c != city])
    m_a, m_b = rnd.sample(MONTHS, 2)
    t_a = rnd.randint(58, 66)
    t_b = t_a - 5
    d = lambda x: x + 1 if x < 90 else x  # noqa: E731

    docs = [
        ("01_engineering_spec.md", "Tessera Engineering Specification (Marlowe Dynamics)",
         "Technical summary of the Tessera air-sensor line: Mk2, Mk3, Mini and Pro.",
         ["The Mk3 sensor needs %d seconds of warm-up before readings are valid; the older Mk2 needs %d seconds." % (warm, warm + 17),
          "The Mk3 is covered by certification %s issued by the Norvik Standards Board; the Mini is covered by CX-%05d." % (cert, rnd.randint(10000, 99999)),
          "Maximum operating temperature for the whole line is %d degrees Celsius." % t_a]),
        ("02_quality_bulletin.md", "Quality Bulletin",
         "Quarterly quality bulletin covering returns, audits and one recall.",
         ["Batch %s was recalled after field returns traced the fault to %s; batch K-%04d-R was inspected and cleared." % (batch, cause, rnd.randint(1000, 9999)),
          "A separate watch item, a firmware timing bug, affected fewer than ten units and did not trigger a recall.",
          "The Tessera Pro is scheduled to launch in %s." % m_a]),
        ("03_product_roadmap.md", "Product Roadmap",
         "Roadmap notes for hardware and firmware releases across the line.",
         ["Firmware 4.%d introduced mesh pairing and shipped in Q%d 2025; firmware 4.%d added the quieter fan profile." % (fw, quarter, fw - 4),
          "Roadmap review meetings run on the first Tuesday of each month."]),
        ("04_support_handbook.md", "Support Handbook",
         "How the support organisation handles tiers, queues and escalations.",
         ["Tier-2 accounts receive a first response within %d hours; Tier-1 accounts receive one within %d hours." % (sla, sla + 7),
          "The Tessera Pro launch is planned for %s, according to the current go-to-market calendar." % m_b]),
        ("05_logistics_update.md", "Logistics Update",
         "Distribution and warehouse planning for the next fiscal year.",
         ["The new regional warehouse will be built in %s, while the existing sample store stays in %s." % (city, other_city),
          "Carrier contracts were renewed without changes to the rate card."]),
        ("06_field_notes.md", "Field Notes",
         "Notes collected by installers and field engineers during site visits.",
         ["Installers should note that the maximum operating temperature of the line is %d degrees Celsius." % t_b,
          "Cable glands should be tightened by hand and checked at the next visit."]),
    ]
    os.makedirs(os.path.join(a.workdir, "docs"), exist_ok=True)
    os.makedirs(a.truth, exist_ok=True)
    words = 0
    for fn, title, intro, planted in docs:
        text = build_doc(title, intro, planted, rnd)
        words += len(text.split())
        with open(os.path.join(a.workdir, "docs", fn), "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    facts = [
        {"id": "F1 warm-up", "all": [r"\b%d\s*(s\b|sec|seconds)" % warm]},
        {"id": "F2 certification", "all": [cert]},
        {"id": "F3 batch", "all": [batch]},
        {"id": "F4 root cause", "all": [{"CAUSES0": r"solder\s+void", "CAUSES1": r"gasket", "CAUSES2": r"capacitor", "CAUSES3": r"lens\s+coating"}["CAUSES%d" % CAUSES.index(cause)]]},
        {"id": "F5 tier-2 SLA", "all": [r"\b%d\s*(h\b|hr|hour)" % sla]},
        {"id": "F6 firmware", "all": [r"4\.%d\b" % fw]},
        {"id": "F7 quarter", "all": [r"(Q%d\b|\b%d\s*Q\b|%s quarter)" % (quarter, quarter, ["first", "second", "third", "fourth"][quarter - 1])]},
        {"id": "F8 warehouse city", "all": [city]},
        {"id": "C1 Pro launch month contradiction", "all": [m_a, m_b]},
        {"id": "C2 max temperature contradiction", "all": [r"\b%d\b" % t_a, r"\b%d\b" % t_b]},
    ]
    with open(os.path.join(a.truth, "truth.json"), "w", encoding="utf-8") as fh:
        json.dump({"facts": facts, "words_in_docs": words,
                   "narrative": {"warmup_s": warm, "cert": cert, "batch": batch, "cause": cause, "tier2_sla_h": sla,
                                 "firmware": "4.%d" % fw, "quarter": "Q%d 2025" % quarter, "warehouse": city,
                                 "pro_launch": {"02_quality_bulletin": m_a, "04_support_handbook": m_b},
                                 "max_temp_c": {"01_engineering_spec": t_a, "06_field_notes": t_b}}}, fh, indent=2)


if __name__ == "__main__":
    main()
