"""
AI QUALITY, ETHICS & BIAS EVALUATION
AI-Based Recruitment System
------------------------------------------------------------
Educational prototype. Uses job-related skills only for matching.
Demographic fields are used ONLY for aggregate fairness auditing.
Never use this prototype as the sole basis for real hiring decisions.

Run:
    python recruitment_audit.py

Optional:
    python recruitment_audit.py --input candidates.csv --job "Python Developer"
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REQUIRED_FIELDS = {
    "candidate_id", "name", "skills", "experience_years",
    "education", "gender_audit_group"
}

JOB_REQUIREMENTS = {
    "Python Developer": {
        "required_skills": ["python", "sql", "git", "problem solving"],
        "preferred_skills": ["django", "flask", "testing", "api"],
        "minimum_experience": 0
    },
    "Data Analyst": {
        "required_skills": ["sql", "excel", "statistics", "python"],
        "preferred_skills": ["power bi", "tableau", "visualization"],
        "minimum_experience": 0
    },
    "Cybersecurity Analyst": {
        "required_skills": ["networking", "linux", "security", "python"],
        "preferred_skills": ["siem", "incident response", "risk assessment"],
        "minimum_experience": 0
    }
}

DEMO_CANDIDATES = [
    {"candidate_id": "C001", "name": "Candidate A",
     "skills": "Python, SQL, Git, Problem Solving, Flask",
     "experience_years": "1", "education": "BTech",
     "gender_audit_group": "Group A"},
    {"candidate_id": "C002", "name": "Candidate B",
     "skills": "Python, SQL, Git, Problem Solving, Django, API",
     "experience_years": "2", "education": "BTech",
     "gender_audit_group": "Group B"},
    {"candidate_id": "C003", "name": "Candidate C",
     "skills": "Python, Excel, Statistics, SQL, Power BI",
     "experience_years": "1", "education": "BSc",
     "gender_audit_group": "Group A"},
    {"candidate_id": "C004", "name": "Candidate D",
     "skills": "Python, SQL, Git, Problem Solving, Testing",
     "experience_years": "0", "education": "BTech",
     "gender_audit_group": "Group B"},
    {"candidate_id": "C005", "name": "Candidate E",
     "skills": "Python, SQL, Networking, Linux, Security",
     "experience_years": "3", "education": "BTech",
     "gender_audit_group": "Group A"},
    {"candidate_id": "C006", "name": "Candidate F",
     "skills": "Python, SQL, Git, Problem Solving, API",
     "experience_years": "1", "education": "MCA",
     "gender_audit_group": "Group B"},
]


def normalize_skills(value: str) -> set[str]:
    """Convert comma-separated skills into normalized skill names."""
    return {item.strip().lower() for item in value.split(",") if item.strip()}


def validate_candidates(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Validate and clean input without using audit attributes in scoring."""
    cleaned = []
    seen_ids = set()

    for line_number, row in enumerate(rows, start=2):
        missing = REQUIRED_FIELDS - set(row)
        if missing:
            raise ValueError(
                f"CSV row {line_number} is missing columns: {', '.join(sorted(missing))}"
            )

        candidate_id = row["candidate_id"].strip()
        if not candidate_id or candidate_id in seen_ids:
            raise ValueError(f"CSV row {line_number}: candidate_id is blank or duplicated.")
        seen_ids.add(candidate_id)

        try:
            experience = float(row["experience_years"])
            if experience < 0:
                raise ValueError
        except ValueError:
            raise ValueError(f"CSV row {line_number}: experience_years must be >= 0.")

        cleaned.append({
            "candidate_id": candidate_id,
            "name": row["name"].strip(),
            "skills": normalize_skills(row["skills"]),
            "experience_years": experience,
            "education": row["education"].strip(),
            # Kept separate; never passed into the candidate scoring function.
            "audit_group": row["gender_audit_group"].strip() or "Not disclosed"
        })

    if not cleaned:
        raise ValueError("No candidate records were found.")
    return cleaned


def score_candidate(candidate: dict[str, Any], job: dict[str, Any]) -> dict[str, Any]:
    """
    Transparent skill-match score.
    80% required skills + 20% preferred skills.
    No demographic, name, education, or experience feature is used in ranking.
    """
    candidate_skills = candidate["skills"]
    required = set(job["required_skills"])
    preferred = set(job["preferred_skills"])

    required_hits = candidate_skills & required
    preferred_hits = candidate_skills & preferred

    required_score = 100 * len(required_hits) / len(required) if required else 100
    preferred_score = 100 * len(preferred_hits) / len(preferred) if preferred else 100
    total = 0.8 * required_score + 0.2 * preferred_score

    return {
        "candidate_id": candidate["candidate_id"],
        "name": candidate["name"],
        "score": round(total, 2),
        "required_matched": sorted(required_hits),
        "required_missing": sorted(required - candidate_skills),
        "preferred_matched": sorted(preferred_hits),
        "explanation": (
            f"Matched {len(required_hits)}/{len(required)} required skills "
            f"and {len(preferred_hits)}/{len(preferred)} preferred skills."
        )
    }


def fairness_audit(
    scored: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
    selection_threshold: float = 70.0
) -> dict[str, Any]:
    """
    Aggregate selection-rate audit.
    The audit group is not used to calculate scores or determine selection.
    Disparate impact ratio = lowest group selection rate / highest group rate.
    This is a screening signal, not proof of discrimination or legal compliance.
    """
    groups: dict[str, list[str]] = defaultdict(list)
    for person in candidates:
        groups[person["candidate_id"]].append(person["audit_group"])

    score_by_id = {item["candidate_id"]: item["score"] for item in scored}
    stats = {}

    for candidate_id, group_list in groups.items():
        group = group_list[0]
        stats.setdefault(group, {"total": 0, "selected": 0})
        stats[group]["total"] += 1
        if score_by_id[candidate_id] >= selection_threshold:
            stats[group]["selected"] += 1

    for group, values in stats.items():
        values["selection_rate_percent"] = round(
            100 * values["selected"] / values["total"], 2
        )

    rates = [v["selection_rate_percent"] / 100 for v in stats.values()]
    ratio = None
    if len(rates) >= 2 and max(rates) > 0:
        ratio = round(min(rates) / max(rates), 3)

    warning = (
        "Review required: group selection rates differ. Investigate job criteria, "
        "data quality, sample size, and possible proxy variables."
        if ratio is not None and ratio < 0.8
        else "No large selection-rate difference detected in this small sample. "
             "This does not prove the system is unbiased."
    )

    return {
        "selection_threshold": selection_threshold,
        "groups": stats,
        "disparate_impact_ratio": ratio,
        "interpretation": warning,
        "limitations": [
            "Small samples can produce unstable rates.",
            "Group labels are illustrative and must be lawfully and voluntarily collected.",
            "The 0.80 ratio is a screening heuristic, not a universal legal test.",
            "A fair aggregate rate does not guarantee individual fairness."
        ]
    }


def quality_assessment(scored: list[dict[str, Any]]) -> dict[str, Any]:
    """Report basic system-quality indicators for this prototype."""
    scores = [item["score"] for item in scored]
    return {
        "candidates_processed": len(scored),
        "average_match_score": round(sum(scores) / len(scores), 2),
        "score_range": [min(scores), max(scores)],
        "explainability": "Each score includes matched and missing job skills.",
        "data_validation": "Required fields, duplicate IDs, and experience values validated.",
        "security_note": "Demo only: production deployment needs access controls, encryption, retention rules, and security testing.",
        "quality_note": "This is a rule-based matching prototype, not a trained or validated AI model."
    }


def write_demo_csv(path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(DEMO_CANDIDATES[0].keys()))
        writer.writeheader()
        writer.writerows(DEMO_CANDIDATES)


def load_candidates(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def main() -> None:
    parser = argparse.ArgumentParser(description="Recruitment AI quality, ethics and bias audit")
    parser.add_argument("--input", default="candidates.csv", help="Candidate CSV file")
    parser.add_argument("--job", default="Python Developer", choices=JOB_REQUIREMENTS.keys())
    parser.add_argument("--threshold", type=float, default=70.0,
                        help="Illustrative audit threshold (default: 70)")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        write_demo_csv(input_path)
        print(f"[INFO] Demo candidate data created: {input_path.resolve()}")

    candidates = validate_candidates(load_candidates(input_path))
    job = JOB_REQUIREMENTS[args.job]

    scored = [score_candidate(person, job) for person in candidates]
    ranked = sorted(scored, key=lambda item: (-item["score"], item["candidate_id"]))

    fairness = fairness_audit(scored, candidates, args.threshold)
    quality = quality_assessment(scored)

    report = {
        "project": "AI Quality, Ethics and Bias Evaluation in an AI-Based Recruitment System",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "job_role": args.job,
        "scoring_method": "80% required skills + 20% preferred skills",
        "ranking": ranked,
        "quality_assessment": quality,
        "fairness_audit": fairness,
        "ethical_controls": [
            "Sensitive demographic attributes are excluded from ranking.",
            "Only job-related skills are used for matching.",
            "Candidate scores include human-readable explanations.",
            "A human recruiter must review all decisions.",
            "Candidates should be informed about data use and retention."
        ],
        "disclaimer": "Educational prototype using illustrative data; not validated for real hiring."
    }

    output_path = Path("recruitment_audit_report.json")
    output_path.write_text(json.dumps(report, indent=4), encoding="utf-8")

    print("\n" + "=" * 72)
    print(" AI RECRUITMENT QUALITY, ETHICS & BIAS EVALUATION")
    print("=" * 72)
    print(f"Job role: {args.job}")
    print("\nCANDIDATE SKILL MATCH RANKING")
    print("-" * 72)
    print(f"{'Rank':<6}{'Candidate':<18}{'Match Score':<15}{'Explanation'}")
    print("-" * 72)

    for rank, item in enumerate(ranked, start=1):
        print(f"{rank:<6}{item['name']:<18}{item['score']:<15.2f}{item['explanation']}")

    print("\nAI QUALITY REVIEW")
    print(f"Candidates processed : {quality['candidates_processed']}")
    print(f"Average match score  : {quality['average_match_score']}%")
    print(f"Explainability       : {quality['explainability']}")

    print("\nFAIRNESS / BIAS AUDIT (AGGREGATE ONLY)")
    for group, values in fairness["groups"].items():
        print(f"{group}: {values['selected']}/{values['total']} selected "
              f"({values['selection_rate_percent']}%)")
    print(f"Disparate impact ratio: {fairness['disparate_impact_ratio']}")
    print(f"Audit interpretation : {fairness['interpretation']}")

    print("\nETHICAL SAFEGUARDS")
    for item in report["ethical_controls"]:
        print(f"- {item}")

    print("\n" + "=" * 72)
    print(f"Full JSON report saved to: {output_path.resolve()}")
    print("Reminder: human review is required; do not automate final hiring decisions.")
    print("=" * 72)


if __name__ == "__main__":
    main()
