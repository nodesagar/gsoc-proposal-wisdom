#!/usr/bin/env python3
"""Score a corpus or a draft against the distilled proposal heuristics."""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import dump_json, extract_headings, extract_text, iso_now, load_json, proposal_features, score_band


def structure_score(features: dict[str, object], weights: dict[str, int]) -> tuple[float, list[str]]:
    """Score section completeness using weighted section presence."""
    total_weight = sum(weights.values())
    earned = 0
    missing = []
    for section, weight in weights.items():
        if features["section_presence"].get(section):
            earned += weight
        else:
            missing.append(section)
    return round((earned / total_weight) * 100, 1), missing


def specificity_score(features: dict[str, object]) -> float:
    """Score evidence of concrete planning and project familiarity."""
    score = 0.0
    if features["timeline_style"] == "weekly":
        score += 30
    elif features["timeline_style"] == "phased":
        score += 22
    elif features["timeline_style"] == "milestone":
        score += 14

    score += min(features["github_links"] * 8, 20)
    score += min(features["issue_or_pr_links"] * 6, 12)
    score += min(features["link_count"], 8)
    if features["code_block_count"]:
        score += 8
    if features["table_row_count"]:
        score += 8
    if features["body_signals"]["contributions"]:
        score += 8
    if features["body_signals"]["documentation"]:
        score += 7
    score -= min(features["placeholder_line_count"] * 6, 24)
    if features["mock_marker"]:
        score -= 18
    return round(min(score, 100.0), 1)


def feasibility_score(features: dict[str, object]) -> float:
    """Score evidence that the work plan is grounded and reviewable."""
    score = 0.0
    if features["body_signals"]["availability"] or features["hour_commitments"] or features["timezone_mentions"]:
        score += 24
    if features["body_signals"]["testing"] or features["section_presence"].get("testing"):
        score += 22
    if features["body_signals"]["community"]:
        score += 18
    if features["section_presence"].get("deliverables"):
        score += 18
    if features["section_presence"].get("risks"):
        score += 8
    if features["section_presence"].get("long_term"):
        score += 10
    return round(min(score, 100.0), 1)


def assemble_strengths(features: dict[str, object]) -> list[str]:
    """Summarize the draft's main strengths."""
    strengths = []
    if features["timeline_style"] == "weekly":
        strengths.append("Uses a week-by-week schedule.")
    elif features["timeline_style"] == "phased":
        strengths.append("Uses a phased execution plan.")
    if features["section_presence"].get("deliverables"):
        strengths.append("Includes explicit deliverables or milestones.")
    if features["github_links"] or features["issue_or_pr_links"]:
        strengths.append("References public code, issues, or pull requests.")
    if features["body_signals"]["testing"]:
        strengths.append("Mentions testing or validation.")
    if features["body_signals"]["availability"]:
        strengths.append("Clarifies availability or timezone.")
    return strengths


def assemble_suggestions(missing_sections: list[str], features: dict[str, object]) -> list[str]:
    """Return concrete ways to strengthen a draft."""
    suggestions = []
    if "motivation" in missing_sections:
        suggestions.append("Add a project-specific motivation section tied to the target organization and codebase.")
    if "experience" in missing_sections:
        suggestions.append("Show relevant experience, prior contributions, or a small prototype to establish fit.")
    if "deliverables" in missing_sections:
        suggestions.append("Translate goals into concrete deliverables with observable outputs.")
    if "timeline" in missing_sections:
        suggestions.append("Add a week-by-week or phase-based execution plan with milestone checkpoints.")
    if "availability" in missing_sections:
        suggestions.append("State hours per week, timezone, and any material commitments.")
    if not features["body_signals"]["testing"]:
        suggestions.append("Explain how testing, documentation, and review will protect quality.")
    if not features["github_links"] and not features["issue_or_pr_links"]:
        suggestions.append("Cite issues, PRs, specs, or code locations to demonstrate project familiarity.")
    if features["placeholder_line_count"] or features["mock_marker"]:
        suggestions.append("Replace template filler, placeholder lines, and mock text with real evidence and commitments.")
    return suggestions


def evaluate_document(document: dict[str, object], weights: dict[str, int]) -> dict[str, object]:
    """Compute an overall score for one proposal."""
    features = {
        key: document[key]
        for key in (
            "section_presence",
            "timeline_style",
            "github_links",
            "issue_or_pr_links",
            "link_count",
            "code_block_count",
            "table_row_count",
            "placeholder_line_count",
            "mock_marker",
            "body_signals",
            "hour_commitments",
            "timezone_mentions",
        )
    }
    structure, missing_sections = structure_score(features, weights)
    specificity = specificity_score(features)
    feasibility = feasibility_score(features)
    total = round((structure * 0.5) + (specificity * 0.3) + (feasibility * 0.2), 1)

    return {
        "doc_id": document["doc_id"],
        "relative_path": document["relative_path"],
        "status": document.get("status"),
        "timeline_style": document["timeline_style"],
        "total_score": total,
        "score_band": score_band(total),
        "component_scores": {
            "structure": structure,
            "specificity": specificity,
            "feasibility": feasibility,
        },
        "missing_sections": missing_sections,
        "strengths": assemble_strengths(features),
        "suggestions": assemble_suggestions(missing_sections, features),
    }


def score_corpus(corpus_data_path: Path, patterns_path: Path) -> dict[str, object]:
    """Score every proposal represented in corpus_data.json."""
    corpus = load_json(corpus_data_path)
    patterns = load_json(patterns_path)
    weights = patterns["scoring_weights"]
    scores = [evaluate_document(document, weights) for document in corpus["documents"]]
    scores.sort(key=lambda item: item["total_score"], reverse=True)
    return {
        "generated_at": iso_now(),
        "corpus_data_path": str(corpus_data_path),
        "patterns_path": str(patterns_path),
        "document_count": len(scores),
        "scores": scores,
    }


def score_single_input(input_path: Path, patterns_path: Path) -> dict[str, object]:
    """Score one standalone proposal file."""
    patterns = load_json(patterns_path)
    text, warnings = extract_text(input_path)
    headings = extract_headings(text)
    features = proposal_features(text, headings)
    document = {
        "doc_id": input_path.name,
        "relative_path": str(input_path),
        "status": "input",
        "warnings": warnings,
        **features,
    }
    result = evaluate_document(document, patterns["scoring_weights"])
    result["warnings"] = warnings
    return {
        "generated_at": iso_now(),
        "input_path": str(input_path),
        "patterns_path": str(patterns_path),
        "score": result,
    }


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Score a corpus or draft against proposal heuristics.")
    parser.add_argument("--patterns", required=True, help="Path to patterns.json")
    parser.add_argument("--corpus-data", help="Path to corpus_data.json")
    parser.add_argument("--input", help="Path to a draft file to score")
    parser.add_argument("--output", help="Optional path for JSON output")
    args = parser.parse_args()

    if not args.corpus_data and not args.input:
        parser.error("Provide either --corpus-data or --input.")

    patterns_path = Path(args.patterns).expanduser().resolve()
    if args.input:
        payload = score_single_input(Path(args.input).expanduser().resolve(), patterns_path)
    else:
        payload = score_corpus(Path(args.corpus_data).expanduser().resolve(), patterns_path)

    if args.output:
        output_path = Path(args.output).expanduser().resolve()
        dump_json(output_path, payload)
        print(f"Wrote scores to {output_path}")
    else:
        print(payload)


if __name__ == "__main__":
    main()
