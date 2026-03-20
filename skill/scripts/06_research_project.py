#!/usr/bin/env python3
"""Research a target repository for GSoC proposal preparation."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

from _common import GENERATED_DIR, dump_json, iso_now

try:  # Python 3.11+
    import tomllib
except Exception:  # pragma: no cover - optional in some interpreters
    tomllib = None


SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "dist",
    "build",
    "coverage",
    "playwright-report",
    "test-results",
    ".next",
    ".cache",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
}
NOISY_EXTENSIONS = {
    ".csv",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".pdf",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".ico",
}
MANIFEST_FILES = {
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "pyproject.toml",
    "requirements.txt",
    "poetry.lock",
    "Pipfile",
    "Cargo.toml",
    "go.mod",
    "Dockerfile",
    "docker-compose.yml",
    "Makefile",
    "justfile",
    "README.md",
    "CONTRIBUTING.md",
    ".github/workflows",
}
DOC_CANDIDATES = [
    "README.md",
    "README.rst",
    "CONTRIBUTING.md",
    "docs/README.md",
    "docs/index.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
]
LANGUAGE_BY_EXTENSION = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".kt": "Kotlin",
    ".rb": "Ruby",
    ".php": "PHP",
    ".c": "C",
    ".cc": "C++",
    ".cpp": "C++",
    ".h": "C/C++",
    ".hpp": "C++",
    ".cs": "C#",
    ".swift": "Swift",
    ".scala": "Scala",
    ".sql": "SQL",
    ".sh": "Shell",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".toml": "TOML",
    ".json": "JSON",
    ".md": "Markdown",
}
MAINTAINER_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}
STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "into",
    "that",
    "this",
    "your",
    "their",
    "about",
    "issue",
    "issues",
    "pull",
    "request",
    "requests",
    "repo",
    "project",
    "add",
    "use",
    "using",
    "update",
    "support",
    "implement",
    "fix",
    "allow",
    "improve",
    "make",
    "new",
    "api",
    "docs",
}
GOOD_LABEL_HINTS = {
    "enhancement",
    "feature",
    "documentation",
    "docs",
    "good first issue",
    "help wanted",
    "refactor",
    "testing",
    "performance",
    "bug",
}


def slugify(value: str) -> str:
    """Convert free-form text into a filesystem-safe slug."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "project"


def run_command(command: list[str], cwd: Path | None = None) -> tuple[int, str, str]:
    """Run a subprocess and capture output."""
    completed = subprocess.run(
        command,
        cwd=str(cwd) if cwd else None,
        text=True,
        capture_output=True,
        check=False,
    )
    return completed.returncode, completed.stdout.strip(), completed.stderr.strip()


def read_text(path: Path, max_chars: int = 4000) -> str:
    """Read a text file defensively and trim it."""
    try:
        return path.read_text(errors="ignore")[:max_chars]
    except Exception:
        return ""


def parse_github_repo(value: str | None) -> tuple[str | None, str | None]:
    """Split owner/repo strings into components."""
    if not value:
        return None, None
    cleaned = value.strip().strip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    parts = cleaned.split("/")
    if len(parts) != 2:
        return None, None
    return parts[0], parts[1]


def github_repo_from_remote_url(url: str) -> tuple[str | None, str | None]:
    """Extract owner/repo from common GitHub remote URL formats."""
    patterns = [
        r"github\.com[:/](?P<owner>[^/]+)/(?P<repo>[^/.]+)(?:\.git)?$",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group("owner"), match.group("repo")
    return None, None


def detect_github_repo(repo_path: Path) -> str | None:
    """Infer owner/repo from the local git remotes."""
    for remote_name in ("upstream", "origin"):
        code, stdout, _ = run_command(["git", "remote", "get-url", remote_name], cwd=repo_path)
        if code != 0 or not stdout:
            continue
        owner, repo = github_repo_from_remote_url(stdout)
        if owner and repo:
            return f"{owner}/{repo}"
    return None


def parse_package_json(path: Path) -> dict[str, Any]:
    """Extract useful package.json fields."""
    try:
        payload = json.loads(path.read_text())
    except Exception:
        return {}
    return {
        "name": payload.get("name"),
        "scripts": sorted((payload.get("scripts") or {}).keys())[:20],
        "dependencies": sorted((payload.get("dependencies") or {}).keys())[:20],
        "dev_dependencies": sorted((payload.get("devDependencies") or {}).keys())[:20],
    }


def parse_pyproject(path: Path) -> dict[str, Any]:
    """Extract useful pyproject.toml fields."""
    if tomllib is None:
        return {}
    try:
        payload = tomllib.loads(path.read_text())
    except Exception:
        return {}
    project = payload.get("project") or {}
    tool = payload.get("tool") or {}
    return {
        "name": project.get("name"),
        "dependencies": (project.get("dependencies") or [])[:20],
        "optional_dependency_groups": sorted((project.get("optional-dependencies") or {}).keys())[:10],
        "tooling": sorted(tool.keys())[:20],
    }


def parse_requirements(path: Path) -> list[str]:
    """Extract requirement names from requirements-style files."""
    dependencies = []
    for line in read_text(path, max_chars=6000).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        dependencies.append(re.split(r"[<>=~! ]", stripped, maxsplit=1)[0])
    return dependencies[:30]


def top_counter(counter: Counter[str], limit: int = 10) -> list[dict[str, Any]]:
    """Convert a Counter into a stable top-N list."""
    return [
        {"name": name, "count": count}
        for name, count in counter.most_common(limit)
    ]


def scan_local_repo(repo_path: Path, user: str | None) -> dict[str, Any]:
    """Inspect a local repository for proposal-relevant context."""
    extension_counter: Counter[str] = Counter()
    language_counter: Counter[str] = Counter()
    top_dir_counter: Counter[str] = Counter()
    manifest_hits: list[str] = []
    doc_hits: list[str] = []
    test_hits: list[str] = []
    file_count = 0

    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [
            name
            for name in dirs
            if name not in SKIP_DIRS and not (name.startswith(".") and name != ".github")
        ]
        root_path = Path(root)
        for filename in files:
            path = root_path / filename
            relative = path.relative_to(repo_path).as_posix()
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            if filename.startswith(".") and not relative.startswith(".github/"):
                continue
            file_count += 1
            suffix = path.suffix.lower()
            codeish_file = suffix in LANGUAGE_BY_EXTENSION or filename in {"Dockerfile", "Makefile", "justfile"}
            if suffix and suffix not in NOISY_EXTENSIONS:
                extension_counter[suffix] += 1
                language = LANGUAGE_BY_EXTENSION.get(suffix)
                if language:
                    language_counter[language] += 1
            if "/" in relative:
                first_part = relative.split("/", 1)[0]
                top_dir_counter[first_part] += 1
            if filename in MANIFEST_FILES or relative in MANIFEST_FILES:
                manifest_hits.append(relative)
            if relative in DOC_CANDIDATES or filename.upper().startswith("README") or filename.upper().startswith("CONTRIBUTING"):
                doc_hits.append(relative)
            lowered = relative.lower()
            if codeish_file and ("test" in lowered or "spec" in lowered or "/e2e/" in lowered):
                test_hits.append(relative)

    parsed_manifests: dict[str, Any] = {}
    if (repo_path / "package.json").exists():
        parsed_manifests["package_json"] = parse_package_json(repo_path / "package.json")
    if (repo_path / "pyproject.toml").exists():
        parsed_manifests["pyproject"] = parse_pyproject(repo_path / "pyproject.toml")
    if (repo_path / "requirements.txt").exists():
        parsed_manifests["requirements"] = parse_requirements(repo_path / "requirements.txt")
    if (repo_path / "go.mod").exists():
        parsed_manifests["go_mod"] = read_text(repo_path / "go.mod", max_chars=1200)
    if (repo_path / "Cargo.toml").exists():
        parsed_manifests["cargo_toml"] = read_text(repo_path / "Cargo.toml", max_chars=1200)

    git_summary: dict[str, Any] = {"available": False}
    code, stdout, _ = run_command(["git", "rev-parse", "--is-inside-work-tree"], cwd=repo_path)
    if code == 0 and stdout == "true":
        git_summary["available"] = True
        _, branch, _ = run_command(["git", "branch", "--show-current"], cwd=repo_path)
        _, remotes, _ = run_command(["git", "remote", "-v"], cwd=repo_path)
        _, authors, _ = run_command(["git", "shortlog", "-sn", "HEAD"], cwd=repo_path)
        _, commits, _ = run_command(
            ["git", "log", "--date=short", "--pretty=format:%h%x09%ad%x09%an%x09%s", "-n", "20"],
            cwd=repo_path,
        )
        git_summary.update(
            {
                "branch": branch,
                "remotes": remotes.splitlines(),
                "top_authors": authors.splitlines()[:10],
                "recent_commits": commits.splitlines()[:20],
            }
        )
        if user:
            _, user_commits, _ = run_command(
                ["git", "log", f"--author={user}", "--date=short", "--pretty=format:%h%x09%ad%x09%s", "-n", "20"],
                cwd=repo_path,
            )
            git_summary["user_recent_commits"] = user_commits.splitlines()[:20]

    readme_excerpt = ""
    for candidate in DOC_CANDIDATES:
        candidate_path = repo_path / candidate
        if candidate_path.exists() and candidate_path.is_file():
            readme_excerpt = read_text(candidate_path, max_chars=2500)
            break

    return {
        "repo_path": str(repo_path),
        "file_count": file_count,
        "top_languages": top_counter(language_counter, limit=8),
        "top_extensions": top_counter(extension_counter, limit=10),
        "top_directories": top_counter(top_dir_counter, limit=12),
        "manifest_files": sorted(set(manifest_hits))[:40],
        "documentation_files": sorted(set(doc_hits))[:20],
        "test_files_sample": sorted(set(test_hits))[:30],
        "readme_excerpt": readme_excerpt,
        "parsed_manifests": parsed_manifests,
        "git": git_summary,
    }


def gh_api(endpoint: str) -> Any:
    """Run gh api and parse JSON."""
    code, stdout, stderr = run_command(["gh", "api", endpoint])
    if code != 0:
        raise RuntimeError(stderr or f"gh api failed for {endpoint}")
    return json.loads(stdout)


def gh_paginated(endpoint: str, limit: int) -> list[dict[str, Any]]:
    """Fetch paginated REST resources via gh api."""
    items: list[dict[str, Any]] = []
    page = 1
    while len(items) < limit:
        per_page = min(100, limit - len(items))
        separator = "&" if "?" in endpoint else "?"
        payload = gh_api(f"{endpoint}{separator}per_page={per_page}&page={page}")
        if not isinstance(payload, list) or not payload:
            break
        items.extend(payload)
        if len(payload) < per_page:
            break
        page += 1
    return items


def gh_paginated_search(endpoint: str, limit: int) -> list[dict[str, Any]]:
    """Fetch paginated GitHub search results via gh api."""
    items: list[dict[str, Any]] = []
    page = 1
    while len(items) < limit:
        per_page = min(100, limit - len(items))
        separator = "&" if "?" in endpoint else "?"
        payload = gh_api(f"{endpoint}{separator}per_page={per_page}&page={page}")
        if not isinstance(payload, dict):
            break
        page_items = payload.get("items") or []
        if not page_items:
            break
        items.extend(page_items)
        if len(page_items) < per_page:
            break
        page += 1
    return items


def compact_issue(item: dict[str, Any]) -> dict[str, Any]:
    """Trim issue objects to proposal-relevant fields."""
    return {
        "number": item.get("number"),
        "title": item.get("title"),
        "state": item.get("state"),
        "updated_at": item.get("updated_at"),
        "created_at": item.get("created_at"),
        "author": (item.get("user") or {}).get("login"),
        "author_association": item.get("author_association"),
        "comments": item.get("comments", 0),
        "labels": sorted(label.get("name") for label in item.get("labels", []) if isinstance(label, dict)),
        "url": item.get("html_url"),
    }


def compact_pr(item: dict[str, Any]) -> dict[str, Any]:
    """Trim PR objects to proposal-relevant fields."""
    return {
        "number": item.get("number"),
        "title": item.get("title"),
        "state": item.get("state"),
        "updated_at": item.get("updated_at"),
        "created_at": item.get("created_at"),
        "merged_at": item.get("merged_at"),
        "draft": item.get("draft"),
        "author": (item.get("user") or {}).get("login"),
        "author_association": item.get("author_association"),
        "comments": item.get("comments", 0),
        "commits": item.get("commits"),
        "labels": sorted(label.get("name") for label in item.get("labels", []) if isinstance(label, dict)),
        "url": item.get("html_url"),
    }


def bucket_for_author(author: str | None, association: str | None, user: str | None, repo_owner: str) -> str:
    """Categorize issue/PR authors into user, maintainer, or other buckets."""
    lowered_author = (author or "").lower()
    if user and lowered_author == user.lower():
        return "user"
    if lowered_author == repo_owner.lower() or (association or "").upper() in MAINTAINER_ASSOCIATIONS:
        return "maintainer"
    return "other"


def keyword_counts(items: list[dict[str, Any]], limit: int = 15) -> list[dict[str, Any]]:
    """Extract crude recurring keywords from titles."""
    counter: Counter[str] = Counter()
    for item in items:
        title = (item.get("title") or "").lower()
        for token in re.findall(r"[a-z0-9_+-]{3,}", title):
            if token in STOPWORDS or token.isdigit():
                continue
            counter[token] += 1
    return top_counter(counter, limit=limit)


def label_counts(items: list[dict[str, Any]], limit: int = 15) -> list[dict[str, Any]]:
    """Count labels across issues or PRs."""
    counter: Counter[str] = Counter()
    for item in items:
        for label in item.get("labels", []):
            counter[label] += 1
    return top_counter(counter, limit=limit)


def select_opportunities(issues: list[dict[str, Any]], prs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Select the most proposal-relevant issues and PRs."""
    ranked: list[tuple[int, dict[str, Any]]] = []
    for issue in issues:
        if issue["state"] != "open":
            continue
        labels = {label.lower() for label in issue["labels"]}
        label_bonus = sum(2 for label in labels if label in GOOD_LABEL_HINTS)
        score = 5 + label_bonus + min(issue["comments"], 5)
        ranked.append((score, {"kind": "issue", **issue}))
    for pr in prs:
        labels = {label.lower() for label in pr["labels"]}
        label_bonus = sum(2 for label in labels if label in GOOD_LABEL_HINTS)
        score = 3 + label_bonus + min(pr["comments"], 5)
        if pr["state"] == "open":
            score += 2
        ranked.append((score, {"kind": "pull_request", **pr}))
    ranked.sort(key=lambda item: (-item[0], item[1].get("updated_at") or ""))
    return [item for _, item in ranked[:12]]


def scan_github(github_repo: str, user: str | None, limit: int) -> dict[str, Any]:
    """Inspect GitHub issues and PRs for one repository."""
    if shutil.which("gh") is None:
        raise RuntimeError("gh CLI is not installed.")

    owner, repo = parse_github_repo(github_repo)
    if not owner or not repo:
        raise RuntimeError(f"Invalid GitHub repo '{github_repo}'. Expected owner/repo.")

    repository = gh_api(f"repos/{owner}/{repo}")
    contributors = gh_paginated(f"repos/{owner}/{repo}/contributors", limit=min(limit, 50))
    issue_items = [
        compact_issue(item)
        for item in gh_paginated_search(
            f"search/issues?q=repo:{owner}/{repo}+is:issue&sort=updated&order=desc",
            limit=limit,
        )
    ]
    pr_items = [
        compact_pr(item)
        for item in gh_paginated(
            f"repos/{owner}/{repo}/pulls?state=all&sort=updated&direction=desc",
            limit=limit,
        )
    ]

    issue_buckets = {"user": [], "maintainer": [], "other": []}
    pr_buckets = {"user": [], "maintainer": [], "other": []}
    for issue in issue_items:
        bucket = bucket_for_author(issue["author"], issue["author_association"], user, owner)
        issue_buckets[bucket].append(issue)
    for pr in pr_items:
        bucket = bucket_for_author(pr["author"], pr["author_association"], user, owner)
        pr_buckets[bucket].append(pr)

    return {
        "repo": github_repo,
        "repository": {
            "full_name": repository.get("full_name"),
            "description": repository.get("description"),
            "default_branch": repository.get("default_branch"),
            "stargazers_count": repository.get("stargazers_count"),
            "forks_count": repository.get("forks_count"),
            "open_issues_count": repository.get("open_issues_count"),
            "html_url": repository.get("html_url"),
        },
        "contributors": [
            {
                "login": item.get("login"),
                "contributions": item.get("contributions"),
            }
            for item in contributors[:20]
        ],
        "issue_counts": {
            "total": len(issue_items),
            "user": len(issue_buckets["user"]),
            "maintainer": len(issue_buckets["maintainer"]),
            "other": len(issue_buckets["other"]),
            "open": sum(1 for issue in issue_items if issue["state"] == "open"),
        },
        "pr_counts": {
            "total": len(pr_items),
            "user": len(pr_buckets["user"]),
            "maintainer": len(pr_buckets["maintainer"]),
            "other": len(pr_buckets["other"]),
            "open": sum(1 for pr in pr_items if pr["state"] == "open"),
            "merged": sum(1 for pr in pr_items if pr["merged_at"]),
        },
        "label_counts": {
            "issues": label_counts(issue_items),
            "pull_requests": label_counts(pr_items),
        },
        "title_keywords": {
            "issues": keyword_counts(issue_items),
            "pull_requests": keyword_counts(pr_items),
        },
        "user_activity": {
            "issues": issue_buckets["user"][:20],
            "pull_requests": pr_buckets["user"][:20],
        },
        "maintainer_activity": {
            "issues": issue_buckets["maintainer"][:20],
            "pull_requests": pr_buckets["maintainer"][:20],
        },
        "other_contributor_activity": {
            "issues": issue_buckets["other"][:20],
            "pull_requests": pr_buckets["other"][:20],
        },
        "candidate_opportunities": select_opportunities(issue_items, pr_items),
    }


def local_insights(local_scan: dict[str, Any]) -> list[str]:
    """Turn local repo signals into high-level bullets."""
    insights = []
    if local_scan["top_languages"]:
        languages = ", ".join(item["name"] for item in local_scan["top_languages"][:3])
        insights.append(f"Primary local stack appears to center on {languages}.")
    if local_scan["documentation_files"]:
        insights.append("The repo includes onboarding or contributor docs that can be cited for project familiarity.")
    if local_scan["test_files_sample"]:
        insights.append("Test coverage and test entry points are visible in the repo, which supports a concrete validation plan.")
    if local_scan["git"].get("available") and local_scan["git"].get("recent_commits"):
        insights.append("Recent local git history is available, so the proposal can reference active code areas instead of guessing.")
    return insights


def github_insights(github_scan: dict[str, Any], user: str | None) -> list[str]:
    """Turn GitHub activity signals into proposal-ready bullets."""
    insights = []
    repo_meta = github_scan.get("repository") or {}
    if repo_meta.get("description"):
        insights.append(f"GitHub describes the project as: {repo_meta['description']}")
    if github_scan["maintainer_activity"]["issues"] or github_scan["maintainer_activity"]["pull_requests"]:
        insights.append("Maintainer-authored tracker activity is available and should anchor project fit and roadmap claims.")
    if user and (github_scan["user_activity"]["issues"] or github_scan["user_activity"]["pull_requests"]):
        insights.append("The applicant already has repo-visible activity that can be turned into credibility signals.")
    if github_scan["candidate_opportunities"]:
        insights.append("Recent open issues and active PRs provide concrete proposal directions instead of speculative ideas.")
    return insights


def build_proposal_angles(local_scan: dict[str, Any], github_scan: dict[str, Any] | None, user: str | None) -> list[str]:
    """Suggest concrete proposal angles from local and GitHub evidence."""
    angles = []
    top_dirs = [item["name"] for item in local_scan["top_directories"][:4] if "/" not in item["name"]]
    if top_dirs:
        angles.append(f"Scope deliverables around real repo surfaces such as {', '.join(top_dirs[:3])}.")
    parsed = local_scan.get("parsed_manifests") or {}
    package_json = parsed.get("package_json") or {}
    if package_json.get("scripts"):
        angles.append(f"Reference existing dev scripts like {', '.join(package_json['scripts'][:4])} when describing setup, testing, or release work.")
    if github_scan:
        issue_labels = [item["name"] for item in github_scan["label_counts"]["issues"][:5]]
        pr_labels = [item["name"] for item in github_scan["label_counts"]["pull_requests"][:5]]
        if issue_labels:
            angles.append(f"Use recurring issue labels such as {', '.join(issue_labels)} to justify demand for the proposal scope.")
        if user and (github_scan["user_activity"]["pull_requests"] or github_scan["user_activity"]["issues"]):
            angles.append("Promote the applicant's prior repo activity into a dedicated credibility or prior contributions section.")
        if github_scan["candidate_opportunities"]:
            top_item = github_scan["candidate_opportunities"][0]
            angles.append(f"Anchor the draft in an active tracker item such as #{top_item['number']} ({top_item['title']}).")
        if pr_labels:
            angles.append(f"Review active PR themes such as {', '.join(pr_labels[:3])} to avoid proposing work that conflicts with ongoing efforts.")
    return angles[:6]


def render_markdown(payload: dict[str, Any]) -> str:
    """Render a readable project research brief."""
    local_scan = payload.get("local_scan")
    github_scan = payload.get("github_scan")
    lines = ["# Project Research Brief", ""]

    lines.extend(["## Snapshot", ""])
    if local_scan:
        lines.append(f"- Local repo: `{local_scan['repo_path']}`")
    if github_scan:
        repo_meta = github_scan["repository"]
        lines.append(f"- GitHub repo: `{repo_meta['full_name']}`")
        if repo_meta.get("description"):
            lines.append(f"- Description: {repo_meta['description']}")
        lines.append(f"- Stars: {repo_meta.get('stargazers_count', 0)}")
        lines.append(f"- Open issues count: {repo_meta.get('open_issues_count', 0)}")
    if payload.get("user"):
        lines.append(f"- Applicant GitHub login: `{payload['user']}`")
    lines.extend(["", "## Local Codebase", ""])

    if local_scan:
        if local_scan["top_languages"]:
            languages = ", ".join(f"{item['name']} ({item['count']})" for item in local_scan["top_languages"][:5])
            lines.append(f"- Top languages: {languages}")
        if local_scan["manifest_files"]:
            lines.append(f"- Manifest/docs signals: {', '.join(local_scan['manifest_files'][:10])}")
        if local_scan["test_files_sample"]:
            lines.append(f"- Test/sample files: {', '.join(local_scan['test_files_sample'][:10])}")
        if local_scan["top_directories"]:
            directories = ", ".join(item["name"] for item in local_scan["top_directories"][:8])
            lines.append(f"- Dominant directories: {directories}")
        for insight in payload.get("local_insights", []):
            lines.append(f"- {insight}")

    if github_scan:
        lines.extend(["", "## GitHub Activity", ""])
        lines.append(
            f"- Issue counts: total {github_scan['issue_counts']['total']}, user {github_scan['issue_counts']['user']}, maintainer {github_scan['issue_counts']['maintainer']}, others {github_scan['issue_counts']['other']}"
        )
        lines.append(
            f"- PR counts: total {github_scan['pr_counts']['total']}, user {github_scan['pr_counts']['user']}, maintainer {github_scan['pr_counts']['maintainer']}, others {github_scan['pr_counts']['other']}, merged {github_scan['pr_counts']['merged']}"
        )
        if github_scan["label_counts"]["issues"]:
            labels = ", ".join(item["name"] for item in github_scan["label_counts"]["issues"][:8])
            lines.append(f"- Recurring issue labels: {labels}")
        if github_scan["title_keywords"]["issues"]:
            keywords = ", ".join(item["name"] for item in github_scan["title_keywords"]["issues"][:8])
            lines.append(f"- Recurring issue themes: {keywords}")
        for insight in payload.get("github_insights", []):
            lines.append(f"- {insight}")

        lines.extend(["", "## Candidate Tracker Anchors", ""])
        for item in github_scan["candidate_opportunities"][:8]:
            lines.append(
                f"- {item['kind']} #{item['number']}: {item['title']} ({item['state']}) {item['url']}"
            )

    lines.extend(["", "## Proposal Angles", ""])
    for angle in payload.get("proposal_angles", []):
        lines.append(f"- {angle}")

    lines.extend(["", "## Applicant Activity", ""])
    if github_scan and (github_scan["user_activity"]["issues"] or github_scan["user_activity"]["pull_requests"]):
        for item in github_scan["user_activity"]["pull_requests"][:5]:
            lines.append(f"- User PR #{item['number']}: {item['title']} {item['url']}")
        for item in github_scan["user_activity"]["issues"][:5]:
            lines.append(f"- User issue #{item['number']}: {item['title']} {item['url']}")
    else:
        lines.append("- No explicit applicant GitHub activity was found in the scanned repo context.")

    if github_scan:
        lines.extend(["", "## Maintainer Activity", ""])
        if github_scan["maintainer_activity"]["pull_requests"] or github_scan["maintainer_activity"]["issues"]:
            for item in github_scan["maintainer_activity"]["pull_requests"][:5]:
                lines.append(f"- Maintainer PR #{item['number']}: {item['title']} {item['url']}")
            for item in github_scan["maintainer_activity"]["issues"][:5]:
                lines.append(f"- Maintainer issue #{item['number']}: {item['title']} {item['url']}")
        else:
            lines.append("- No maintainer-authored issues or PRs were found in the sampled GitHub window.")

        lines.extend(["", "## Other Contributor Activity", ""])
        if github_scan["other_contributor_activity"]["pull_requests"] or github_scan["other_contributor_activity"]["issues"]:
            for item in github_scan["other_contributor_activity"]["pull_requests"][:5]:
                lines.append(f"- Community PR #{item['number']}: {item['title']} {item['url']}")
            for item in github_scan["other_contributor_activity"]["issues"][:5]:
                lines.append(f"- Community issue #{item['number']}: {item['title']} {item['url']}")
        else:
            lines.append("- No non-maintainer contributor activity was found in the sampled GitHub window.")

    return "\n".join(lines) + "\n"


def build_payload(
    repo_path: Path | None,
    github_repo: str | None,
    user: str | None,
    limit: int,
    use_local: bool,
    use_github: bool,
) -> dict[str, Any]:
    """Run local and GitHub research and return a combined payload."""
    warnings: list[str] = []
    local_scan = scan_local_repo(repo_path, user) if repo_path and use_local else None
    if use_github and not github_repo and repo_path:
        github_repo = detect_github_repo(repo_path)
    github_scan = None
    if use_github and github_repo:
        try:
            github_scan = scan_github(github_repo, user, limit=limit)
        except Exception as exc:
            warnings.append(f"GitHub scan failed: {exc}")

    return {
        "generated_at": iso_now(),
        "repo_path": str(repo_path) if repo_path else None,
        "github_repo": github_repo,
        "user": user,
        "warnings": warnings,
        "local_scan": local_scan,
        "github_scan": github_scan,
        "local_insights": local_insights(local_scan) if local_scan else [],
        "github_insights": github_insights(github_scan, user) if github_scan else [],
        "proposal_angles": build_proposal_angles(local_scan, github_scan, user) if local_scan else [],
    }


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Research a target project for GSoC proposal work.")
    parser.add_argument("--repo-path", help="Local repository path. Defaults to the current working directory.")
    parser.add_argument("--github", help="GitHub repository in owner/repo form. Auto-detected from git remotes when omitted.")
    parser.add_argument("--user", help="Applicant GitHub login to highlight their issues and PRs.")
    parser.add_argument("--limit", type=int, default=120, help="Maximum number of issues and PRs to inspect from GitHub.")
    parser.add_argument("--no-github", action="store_true", help="Skip GitHub issue/PR research.")
    parser.add_argument("--skip-local", action="store_true", help="Skip local codebase scanning.")
    parser.add_argument("--output", help="Optional JSON output path.")
    parser.add_argument("--markdown-output", help="Optional Markdown brief output path.")
    args = parser.parse_args()

    repo_path = Path(args.repo_path).expanduser().resolve() if args.repo_path else Path.cwd().resolve()
    if repo_path and not repo_path.exists():
        parser.error(f"Repo path does not exist: {repo_path}")
    if args.skip_local and args.no_github and not args.github:
        parser.error("Nothing to do: local scanning is skipped and no GitHub repo was provided.")

    payload = build_payload(
        repo_path,
        args.github,
        args.user,
        limit=max(args.limit, 20),
        use_local=not args.skip_local,
        use_github=not args.no_github,
    )
    slug_source = payload.get("github_repo") or repo_path.name
    slug = slugify(str(slug_source))
    default_dir = GENERATED_DIR / "project_research"
    default_dir.mkdir(parents=True, exist_ok=True)
    json_output = Path(args.output).expanduser().resolve() if args.output else default_dir / f"{slug}.json"
    md_output = Path(args.markdown_output).expanduser().resolve() if args.markdown_output else default_dir / f"{slug}.md"

    dump_json(json_output, payload)
    md_output.write_text(render_markdown(payload))
    print(f"Wrote project research JSON to {json_output}")
    print(f"Wrote project research brief to {md_output}")
    if payload["warnings"]:
        for warning in payload["warnings"]:
            print(f"Warning: {warning}")


if __name__ == "__main__":
    main()
