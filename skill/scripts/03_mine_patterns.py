#!/usr/bin/env python3
"""Aggregate corpus-level proposal patterns and scoring heuristics."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from _common import dump_json, iso_now, load_json


SECTION_WEIGHTS = {
    "abstract": 8,
    "motivation": 10,
    "background": 8,
    "experience": 12,
    "contributions": 10,
    "deliverables": 14,
    "timeline": 16,
    "availability": 8,
    "testing": 8,
    "risks": 3,
    "long_term": 3,
}


def prevalence(documents: list[dict[str, object]], section: str) -> float:
    """Return section prevalence inside a document slice."""
    if not documents:
        return 0.0
    hits = sum(1 for document in documents if document["section_presence"].get(section))
    return round((hits / len(documents)) * 100, 1)


def top_headings(documents: list[dict[str, object]], limit: int = 30) -> list[dict[str, object]]:
    """Return the most common normalized headings."""
    counter: Counter[str] = Counter()
    for document in documents:
        for heading in document["headings"]:
            counter[heading["normalized"]] += 1
    return [
        {"heading": heading, "count": count}
        for heading, count in counter.most_common(limit)
    ]


def build_patterns(corpus_data_path: Path) -> dict[str, object]:
    """Aggregate proposal-wide baselines and guidance."""
    corpus = load_json(corpus_data_path)
    documents = corpus["documents"]
    accepted = [document for document in documents if document["status"] == "accepted"]
    proposed = [document for document in documents if document["status"] == "proposed"]
    other = [document for document in documents if document["status"] == "other"]

    timeline_counter = Counter(document["timeline_style"] for document in accepted)
    years = sorted({document["year"] for document in documents if document.get("year")})
    word_counts = [document["word_count"] for document in accepted]
    heading_counts = [document["heading_count"] for document in accepted]
    link_counts = [document["link_count"] for document in accepted]
    github_link_counts = [document["github_links"] for document in accepted]

    section_prevalence = {
        section: {
            "accepted": prevalence(accepted, section),
            "proposed": prevalence(proposed, section),
            "other": prevalence(other, section),
        }
        for section in SECTION_WEIGHTS
    }

    accepted_signal_rates = {
        "testing_mentions": round(
            sum(1 for document in accepted if document["body_signals"]["testing"]) / max(len(accepted), 1) * 100,
            1,
        ),
        "documentation_mentions": round(
            sum(1 for document in accepted if document["body_signals"]["documentation"]) / max(len(accepted), 1) * 100,
            1,
        ),
        "community_mentions": round(
            sum(1 for document in accepted if document["body_signals"]["community"]) / max(len(accepted), 1) * 100,
            1,
        ),
        "availability_mentions": round(
            sum(1 for document in accepted if document["body_signals"]["availability"]) / max(len(accepted), 1) * 100,
            1,
        ),
        "contribution_mentions": round(
            sum(1 for document in accepted if document["body_signals"]["contributions"]) / max(len(accepted), 1) * 100,
            1,
        ),
    }

    insights = [
        "Accepted proposals commonly combine motivation, deliverables, timeline, and applicant-fit sections instead of relying on enthusiasm alone.",
        "Week-by-week planning is the dominant scheduling style in implementation-heavy proposals, with phased plans used when architecture or discovery work leads.",
        "Testing, documentation, and community contact repeatedly appear as feasibility signals in accepted drafts.",
        "Availability and timezone details appear often enough to matter because they reduce coordination uncertainty for mentors.",
        "The archive has many more accepted proposals than rejected ones, so negative guidance must be framed as cautionary heuristics rather than hard rejection rules.",
    ]

    red_flags = [
        "Generic motivation that praises open source without referencing the target project, codebase, or community.",
        "Deliverables stated as effort only, such as 'learn X' or 'explore Y', with no observable output.",
        "A schedule that exists in name only and never ties weeks or phases to concrete milestones.",
        "No evidence of prior codebase study, issues read, prototypes built, or upstream interaction.",
        "No mention of testing, documentation, review loops, or communication cadence.",
    ]

    return {
        "generated_at": iso_now(),
        "corpus_data_path": str(corpus_data_path),
        "summary": {
            "document_count": len(documents),
            "accepted_count": len(accepted),
            "proposed_count": len(proposed),
            "other_count": len(other),
            "year_span": years,
        },
        "baselines": {
            "accepted_word_count_median": round(median(word_counts), 1) if word_counts else 0,
            "accepted_heading_count_median": round(median(heading_counts), 1) if heading_counts else 0,
            "accepted_link_count_median": round(median(link_counts), 1) if link_counts else 0,
            "accepted_github_link_median": round(median(github_link_counts), 1) if github_link_counts else 0,
            "dominant_timeline_styles": dict(timeline_counter.most_common()),
        },
        "section_prevalence": section_prevalence,
        "accepted_signal_rates": accepted_signal_rates,
        "top_headings": top_headings(accepted),
        "scoring_weights": SECTION_WEIGHTS,
        "insights": insights,
        "red_flags": red_flags,
        "corpus_limits": [
            "The corpus is acceptance-heavy, so comparative failure analysis is weak.",
            "The archive spans multiple years and organizations, so structure patterns are more reliable than domain-specific implementation choices.",
        ],
    }


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Mine reusable patterns from extracted proposal structure.")
    parser.add_argument("--corpus-data", required=True, help="Path to corpus_data.json")
    parser.add_argument("--output", required=True, help="Path to write patterns.json")
    args = parser.parse_args()

    corpus_data_path = Path(args.corpus_data).expanduser().resolve()
    output_path = Path(args.output).expanduser().resolve()
    patterns = build_patterns(corpus_data_path)
    dump_json(output_path, patterns)
    print(f"Wrote mined patterns to {output_path}")


if __name__ == "__main__":
    main()
