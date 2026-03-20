#!/usr/bin/env python3
"""Generate reusable drafting prompts from mined proposal patterns."""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import load_json


def render_prompts(patterns: dict[str, object]) -> str:
    """Render prompt scaffolds using mined corpus baselines."""
    baselines = patterns["baselines"]
    insights = patterns["insights"]
    red_flags = patterns["red_flags"]
    top_sections = [
        section
        for section, prevalence in patterns["section_prevalence"].items()
        if prevalence["accepted"] >= 50
    ]
    return f"""# Analysis Prompts

## Draft from scratch

Use $gsoc-proposal-wisdom to draft a Google Summer of Code proposal.
Project context:
- Organization:
- Project idea:
- Mentors:
- Existing contributions or codebase study:
- Constraints or dependencies:

Target structure:
- Include these recurring sections when relevant: {", ".join(top_sections)}.
- Aim for concrete deliverables and a grounded execution plan.
- Keep the final draft close to the corpus median scale of about {baselines['accepted_word_count_median']} words and {baselines['accepted_heading_count_median']} headings, adjusting for the org's required template.

## Critique an existing draft

Use $gsoc-proposal-wisdom to critique this proposal draft against the mined corpus.
Focus on:
- Missing high-value sections
- Weak or generic motivation
- Vague deliverables
- Timeline realism
- Evidence of project familiarity
- Testing, documentation, and communication signals

Return:
1. Top risks
2. Missing sections
3. Rewrite priorities
4. A tighter section order if needed

## Build a timeline

Use $gsoc-proposal-wisdom to turn these deliverables into a week-by-week or phase-based timeline.
Prefer weekly milestones for implementation-heavy work and phased milestones when early discovery or refactoring dominates.
Ensure each week or phase ends in an observable artifact, review checkpoint, or validation step.

## Contribution evidence audit

Use $gsoc-proposal-wisdom to strengthen the proposal's credibility.
Look for places to add:
- issue or PR references
- codebase files, APIs, specs, or architecture notes
- prototypes, experiments, or prior contributions
- testing and documentation commitments
- availability and communication details

## Corpus reminders

Recurring insights:
{chr(10).join(f"- {insight}" for insight in insights)}

Red flags:
{chr(10).join(f"- {flag}" for flag in red_flags)}
"""


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Generate analysis prompt scaffolds from proposal patterns.")
    parser.add_argument("--patterns", required=True, help="Path to patterns.json")
    parser.add_argument("--output", required=True, help="Path to write analysis_prompts.md")
    args = parser.parse_args()

    patterns_path = Path(args.patterns).expanduser().resolve()
    output_path = Path(args.output).expanduser().resolve()
    content = render_prompts(load_json(patterns_path))
    output_path.write_text(content)
    print(f"Wrote prompt scaffolds to {output_path}")


if __name__ == "__main__":
    main()
