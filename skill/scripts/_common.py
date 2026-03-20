#!/usr/bin/env python3
"""Shared utilities for the GSoC proposal corpus pipeline."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

try:
    from PyPDF2 import PdfReader
except Exception:  # pragma: no cover - optional dependency
    PdfReader = None


DEFAULT_CORPUS_ROOT = Path("/Users/nodesagar/Documents/Experiments/fos-proposals")
SKILL_ROOT = Path(__file__).resolve().parent.parent
GENERATED_DIR = SKILL_ROOT / "references" / "generated"
MANIFEST_PATH = GENERATED_DIR / "manifest.json"
CORPUS_DATA_PATH = GENERATED_DIR / "corpus_data.json"
PATTERNS_PATH = GENERATED_DIR / "patterns.json"
SCORES_PATH = GENERATED_DIR / "scores.json"
PROMPTS_PATH = GENERATED_DIR / "analysis_prompts.md"

TEXT_EXTENSIONS = {
    ".md": "markdown",
    ".markdown": "markdown",
    ".txt": "text",
    ".pdf": "pdf",
}
IGNORED_NAMES = {"README.md", "AUTHORS.md"}
STATUS_ALIASES = {
    "accepted": "accepted",
    "proposed": "proposed",
}
SECTION_KEYWORDS = {
    "abstract": (
        "abstract",
        "summary",
        "overview",
        "official overview",
    ),
    "motivation": (
        "motivation",
        "why me",
        "why us",
        "why mozilla",
        "why postgresql",
        "statement of motivation",
    ),
    "background": (
        "background",
        "introduction",
        "project description",
        "detailed description",
        "problem",
        "proposal",
        "approach",
        "plan of action",
    ),
    "experience": (
        "about me",
        "related experience",
        "programming skills",
        "open source development experience",
        "work/internship experience",
        "academic experience",
        "brief bio",
        "background work",
    ),
    "contributions": (
        "prototype",
        "references",
        "code samples",
        "open source",
        "contribution",
        "related work",
    ),
    "deliverables": (
        "deliverables",
        "goals",
        "tasks",
        "benefits",
        "schedule of deliverables",
        "proposed deliverables",
    ),
    "timeline": (
        "timeline",
        "schedule",
        "approximate schedule",
        "project timeline",
        "timeline tentative",
        "milestones",
        "phase 1",
        "phase 2",
    ),
    "availability": (
        "commitments",
        "availability",
        "time zone",
        "timezone",
        "other commitments",
        "personal information",
        "contact information",
    ),
    "testing": (
        "tests",
        "testing",
        "regression tests",
        "validation",
        "quality",
    ),
    "risks": (
        "risk",
        "risks",
        "challenge",
        "challenges",
        "mitigation",
        "fallback",
        "issue",
        "issues",
    ),
    "long_term": (
        "post gsoc",
        "post-gsoc",
        "post work program",
        "support and maintenance",
        "future work",
    ),
}
BODY_SIGNAL_PATTERNS = {
    "testing": re.compile(r"\b(test|tests|testing|validation|regression)\b", re.IGNORECASE),
    "documentation": re.compile(r"\b(documentation|docs|docguide|readme)\b", re.IGNORECASE),
    "community": re.compile(
        r"\b(community|mentor|mentors|mailing list|slack|irc|open source|organisation|organization)\b",
        re.IGNORECASE,
    ),
    "availability": re.compile(
        r"\b(hours?\s+per\s+week|availability|commitments?|time zone|timezone|utc|gmt)\b",
        re.IGNORECASE,
    ),
    "contributions": re.compile(
        r"\b(contribution|contributions|pull request|issue|issues|prototype|upstream|commit)\b",
        re.IGNORECASE,
    ),
    "deliverables": re.compile(r"\b(deliverable|deliverables|milestone|milestones|output|outputs)\b", re.IGNORECASE),
    "risks": re.compile(r"\b(risk|risks|challenge|challenges|mitigation|fallback)\b", re.IGNORECASE),
}
WEEK_RE = re.compile(r"\bweek\s*(\d{1,2})\b", re.IGNORECASE)
PHASE_RE = re.compile(r"\bphase\s*(\d{1,2})\b", re.IGNORECASE)
HOURS_RE = re.compile(r"\b(\d{1,2})\s*(?:-|to)\s*(\d{1,2})\s*hours?\s*(?:per\s*week|a week)?\b", re.IGNORECASE)
SINGLE_HOURS_RE = re.compile(r"\b(\d{1,2})\s*hours?\s*(?:per\s*week|a week)\b", re.IGNORECASE)
TIMEZONE_RE = re.compile(r"\b(?:utc|gmt)\s*[+-]?\s*\d{1,2}(?::\d{2})?\b", re.IGNORECASE)
GITHUB_RE = re.compile(r"https?://(?:www\.)?github\.com/[^\s)>\]]+", re.IGNORECASE)
ISSUE_RE = re.compile(r"https?://[^\s)>\]]+/(?:issues|pull)/\d+", re.IGNORECASE)
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
BARE_URL_RE = re.compile(r"https?://[^\s)>]+", re.IGNORECASE)
IMAGE_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
WORD_RE = re.compile(r"[A-Za-z0-9_]+")
TABLE_ROW_RE = re.compile(r"^\|.*\|$")
PLACEHOLDER_LINE_RE = re.compile(r"^\s*(?:\.\.\.|tbd|todo|none|n/a)\s*$", re.IGNORECASE)
MOCK_MARKER_RE = re.compile(r"\bmock proposal\b|\bplaceholder\b", re.IGNORECASE)


def iso_now() -> str:
    """Return the current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_parent(path: Path) -> None:
    """Create the parent directory for a file path."""
    path.parent.mkdir(parents=True, exist_ok=True)


def dump_json(path: Path, payload: object) -> None:
    """Write a JSON file with stable formatting."""
    ensure_parent(path)
    path.write_text(json.dumps(payload, indent=2, sort_keys=False, ensure_ascii=True) + "\n")


def load_json(path: Path) -> object:
    """Load a JSON file."""
    return json.loads(path.read_text())


def iter_documents(corpus_root: Path) -> Iterable[Path]:
    """Yield supported proposal files from a corpus."""
    for path in sorted(corpus_root.rglob("*")):
        if not path.is_file():
            continue
        if ".git" in path.parts:
            continue
        if path.name in IGNORED_NAMES:
            continue
        if path.suffix.lower() in TEXT_EXTENSIONS:
            yield path


def detect_status(parts: Iterable[str]) -> str:
    """Infer proposal status from path segments."""
    for part in parts:
        lowered = part.lower()
        if lowered in STATUS_ALIASES:
            return STATUS_ALIASES[lowered]
    return "other"


def detect_program(parts: Iterable[str]) -> tuple[str | None, int | None]:
    """Infer program label and year from path segments."""
    for part in parts:
        match = re.match(r"^(GSoC)-(\d{4})$", part, re.IGNORECASE)
        if match:
            return part, int(match.group(2))
    return None, None


def split_slug(path: Path) -> dict[str, str | None]:
    """Infer rough organization and applicant hints from the parent folder."""
    parent_name = path.parent.name
    tokens = [token for token in parent_name.split("-") if token]
    organization_hint = tokens[0] if tokens else None
    applicant_hint = tokens[1] if len(tokens) > 1 else None
    title_hint = "-".join(tokens[2:]) if len(tokens) > 2 else path.stem
    return {
        "folder_name": parent_name,
        "organization_hint": organization_hint,
        "applicant_hint": applicant_hint,
        "title_hint": title_hint or path.stem,
    }


def extract_text(path: Path) -> tuple[str, list[str]]:
    """Read text from markdown, txt, or PDF."""
    warnings: list[str] = []
    suffix = path.suffix.lower()
    if suffix in {".md", ".markdown", ".txt"}:
        return path.read_text(errors="ignore"), warnings
    if suffix == ".pdf":
        if PdfReader is None:
            warnings.append("PyPDF2 not available; PDF text extraction skipped.")
            return "", warnings
        try:
            reader = PdfReader(str(path))
            pages = []
            for page in reader.pages:
                pages.append(page.extract_text() or "")
            return "\n\n".join(pages), warnings
        except Exception as exc:  # pragma: no cover - extraction failure is environment-specific
            warnings.append(f"Failed to extract PDF text: {exc}")
            return "", warnings
    warnings.append(f"Unsupported file type: {suffix}")
    return "", warnings


def normalize_heading(raw_heading: str) -> str:
    """Normalize a markdown heading or heading-like string."""
    heading = raw_heading.strip()
    heading = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", heading)
    heading = re.sub(r"\[[^\]]+\]\(([^)]+)\)", r"\1", heading)
    heading = re.sub(r"[*_`>#]", "", heading)
    heading = re.sub(r"<[^>]+>", "", heading)
    heading = re.sub(r"\s+", " ", heading).strip(" :.-")
    return heading


def extract_headings(text: str) -> list[dict[str, object]]:
    """Extract markdown headings with normalized text."""
    headings: list[dict[str, object]] = []
    for line in text.splitlines():
        match = HEADING_RE.match(line)
        if not match:
            continue
        heading = normalize_heading(match.group(2))
        if not heading:
            continue
        headings.append(
            {
                "level": len(match.group(1)),
                "text": heading,
                "normalized": heading.lower(),
            }
        )
    return headings


def count_words(text: str) -> int:
    """Count approximate words."""
    return len(WORD_RE.findall(text))


def count_links(text: str) -> int:
    """Count inline markdown and bare URL links."""
    return len(set(LINK_RE.findall(text))) + len(set(BARE_URL_RE.findall(text)))


def count_code_blocks(text: str) -> int:
    """Count fenced code blocks."""
    return text.count("```") // 2


def count_images(text: str) -> int:
    """Count markdown images."""
    return len(IMAGE_RE.findall(text))


def count_tables(text: str) -> int:
    """Count markdown-style table rows."""
    return sum(1 for line in text.splitlines() if TABLE_ROW_RE.match(line.strip()))


def count_lists(text: str) -> int:
    """Count list-like lines."""
    return sum(
        1
        for line in text.splitlines()
        if re.match(r"^\s*(?:[-*+]|\d+\.)\s+", line)
    )


def section_presence(headings: list[dict[str, object]], text: str) -> dict[str, bool]:
    """Infer canonical section presence from headings and body text."""
    normalized_headings = [heading["normalized"] for heading in headings]
    lowered_text = text.lower()
    presence: dict[str, bool] = {}
    for section, keywords in SECTION_KEYWORDS.items():
        heading_hit = any(
            keyword in heading
            for heading in normalized_headings
            for keyword in keywords
        )
        body_hit = any(keyword in lowered_text for keyword in keywords)
        presence[section] = heading_hit or body_hit
    return presence


def signal_counts(text: str) -> dict[str, int]:
    """Count concrete proposal signals inside body text."""
    github_links = len(set(GITHUB_RE.findall(text)))
    issue_or_pr_links = len(set(ISSUE_RE.findall(text)))
    weeks = sorted({int(match) for match in WEEK_RE.findall(text)})
    phases = sorted({int(match) for match in PHASE_RE.findall(text)})
    hour_ranges = [
        (int(first), int(second))
        for first, second in HOURS_RE.findall(text)
    ]
    single_hours = [int(match) for match in SINGLE_HOURS_RE.findall(text)]
    hour_mentions = single_hours + [max(pair) for pair in hour_ranges]

    return {
        "github_links": github_links,
        "issue_or_pr_links": issue_or_pr_links,
        "week_mentions": len(weeks),
        "phase_mentions": len(phases),
        "availability_mentions": len(TIMEZONE_RE.findall(text)) + len(hour_mentions),
    }


def detect_timeline_style(text: str, section_presence_map: dict[str, bool]) -> str:
    """Infer the dominant planning style used by a draft."""
    week_mentions = WEEK_RE.findall(text)
    phase_mentions = PHASE_RE.findall(text)
    if len(week_mentions) >= 4:
        return "weekly"
    if phase_mentions:
        return "phased"
    if section_presence_map.get("timeline"):
        return "milestone"
    return "none"


def proposal_features(text: str, headings: list[dict[str, object]]) -> dict[str, object]:
    """Compute structural features for a proposal document."""
    presence = section_presence(headings, text)
    signals = signal_counts(text)
    weeks = sorted({int(match) for match in WEEK_RE.findall(text)})
    phases = sorted({int(match) for match in PHASE_RE.findall(text)})
    hours = [int(match) for match in SINGLE_HOURS_RE.findall(text)]

    placeholder_line_count = sum(
        1
        for line in text.splitlines()
        if PLACEHOLDER_LINE_RE.match(line)
    )

    return {
        "word_count": count_words(text),
        "char_count": len(text),
        "heading_count": len(headings),
        "list_count": count_lists(text),
        "link_count": count_links(text),
        "image_count": count_images(text),
        "code_block_count": count_code_blocks(text),
        "table_row_count": count_tables(text),
        "placeholder_line_count": placeholder_line_count,
        "mock_marker": bool(MOCK_MARKER_RE.search(text)),
        "section_presence": presence,
        "timeline_style": detect_timeline_style(text, presence),
        "weeks_mentioned": weeks,
        "phases_mentioned": phases,
        "hour_commitments": hours,
        "timezone_mentions": TIMEZONE_RE.findall(text),
        "github_links": signals["github_links"],
        "issue_or_pr_links": signals["issue_or_pr_links"],
        "body_signals": {
            name: bool(pattern.search(text))
            for name, pattern in BODY_SIGNAL_PATTERNS.items()
        },
    }


def score_band(score: float) -> str:
    """Convert a numeric score into a human-readable label."""
    if score >= 85:
        return "excellent"
    if score >= 70:
        return "strong"
    if score >= 55:
        return "promising"
    if score >= 40:
        return "fragile"
    return "thin"
