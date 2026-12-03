"""Find rows whose wording contradicts a soft-skill subject label.

`audit_subject_labels.py` compares each question with every subject centroid.
That catches a row that belongs to another *technical* subject, but it misses
the commonest defect here: a plainly technical question filed under
*Behavioral & Career*, whose centroid is itself a blend of behavioural prose and
technical Q&A, so the row looks at home.

This screen is lexical instead. It looks for the shape of the question - code
tokens, language and framework names, mechanism nouns - and asks whether a
behavioural marker is absent. It is deliberately simple: a candidate is a row
to *review*, not a proven mislabel, and the counts are upper bounds.

Read-only. Never writes the dataset.

Usage:
    python audit_soft_labels.py                  # summary + samples
    python audit_soft_labels.py --show 40        # longer sample per subject
    python audit_soft_labels.py --json out.csv   # every candidate, for review
"""
import argparse
import csv
import re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
CSV = BASE / "combined_dataset.csv"

# Subjects whose label is about a person or a practice, not a technology.
SOFT = ("Behavioral & Career", "Career Goals & Motivation", "Leadership & Teamwork",
        "Personal Information", "Education", "English Language")

TECH = re.compile(
    r"(`|\bJSX\b|\bReact\b|\bVue\b|\bAngular\b|\bJavaScript\b|\bPython\b|\bJava\b|\bPHP\b|\bC\+\+\b|"
    r"\bSQL\b|\bAPI\b|\buseState\b|\bhook\b|\bcomponent\b|\bcomponentDidMount\b|\bfunction\b|\barray\b|"
    r"\bobject\b|\bclass\b|\bvariable\b|\bquery\b|\bindex\b|\btable\b|\bdatabase\b|\bthread\b|\bmemory\b|"
    r"\bgpu\b|\bcuda\b|\bkernel\b|\bmodel\b|\btensor\b|\bdocker\b|\bkubernetes\b|\bgit\b|\bhttp\b|\brest\b|"
    r"\bexception\b|\bcompile\b|\bpointer\b|\bcache\b|\bdeep copy\b|\bNaN\b|\bclosure\b|\bpromise\b|"
    r"\basync\b|\bimmutable\b|\bmutation\b|\bprops\b|\bstate\b|\bvirtual dom\b|\bcss\b|\bhtml\b|\bdom\b|"
    r"\bmodule\b|\bimport\b|\bloop\b|\brecursion\b|\bbinary\b|\bsort\b|\bhash\b|\bstring\b|\bboolean\b|"
    r"\binteger\b|\bfloat\b|\bsession\b|\bcookie\b|\bheader\b|\bendpoint\b|\bjson\b|\bxml\b|\borm\b|"
    r"\btransaction\b|\bdeadlock\b|\bprocess\b|\bsocket\b|\btcp\b|\budp\b|\blatency\b|\bthroughput\b)",
    re.I)

BEHAV = re.compile(
    r"(tell me about a time|describe a time|describe a situation|have you ever|"
    r"how do you (handle|deal|manage|prioriti[sz]e|balance|stay|keep)|how would you handle|"
    r"what do you do when|why do you want|what motivates|greatest (strength|weakness)|"
    r"strength|weakness|conflict|disagree|feedback|failure|mistake|deadline|pressure|career|salary|"
    r"yourself|your (team|manager|colleague|goal|biggest)|leadership|mentor|proud|achiev|motivat|"
    r"where do you see|what are you (looking|hoping)|why (are you|should we)|"
    r"work (life|style)|relocat|notice period|start date|availability)", re.I)

STRONG_BEHAV = re.compile(
    r"(tell me about a time|describe a time|describe a situation|have you ever|"
    r"greatest (strength|weakness)|where do you see yourself|what motivates you|why do you want|"
    r"tell me about yourself|proudest|biggest (failure|mistake|challenge)|"
    r"your ideal work|salary expectation|notice period)", re.I)


def norm(text: str) -> str:
    return " ".join((text or "").split())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show", type=int, default=8, help="sample rows printed per subject")
    ap.add_argument("--json", help="write every candidate here as CSV")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(CSV, newline="", encoding="utf-8")))
    counts = Counter(r["subject"] for r in rows)
    candidates = []

    print(f"rows: {len(rows):,}   subjects: {len(counts)}")
    print("\nttechnical-looking rows inside soft-skill subjects")
    for subject in SOFT:
        pool = [r for r in rows if r["subject"] == subject]
        hits = [r for r in pool if TECH.search(r["question"]) and not BEHAV.search(r["question"])]
        candidates.extend(hits)
        share = 100 * len(hits) / len(pool) if pool else 0
        print(f"  {subject:28} {len(hits):4} / {len(pool):4}  ({share:.0f}%)")
        for r in hits[:args.show]:
            print(f"     [{r['difficulty']:6}] {norm(r['question'])[:96]}")

    others = [r for r in rows if r["subject"] not in SOFT and STRONG_BEHAV.search(r["question"])]
    print(f"\nstrong behavioural wording outside those subjects: {len(others)}")
    for r in others[:args.show]:
        print(f"  [{r['subject']}] {norm(r['question'])[:96]}")

    print(f"\ncandidates for review: {len(candidates)} "
          f"({100 * len(candidates) / len(rows):.1f}% of rows)")

    if args.json:
        with open(BASE / args.json, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["question", "subject", "difficulty", "data_flag"])
            w.writeheader()
            for r in candidates:
                w.writerow({k: r[k] for k in ("question", "subject", "difficulty", "data_flag")})
        print(f"wrote {args.json}")


if __name__ == "__main__":
    main()
