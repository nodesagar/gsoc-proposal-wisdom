# GSoC Proposal Wisdom

Open-source packaging for a Codex skill that combines:

- corpus-based GSoC proposal distillation
- local codebase scanning
- GitHub issue and PR research
- proposal drafting and draft scoring

The goal is to help turn a real repository, real contributor activity, and a corpus of accepted proposals into a stronger GSoC proposal.

## What It Does

The packaged skill supports two layers of research:

1. Proposal wisdom
   - Learn recurring patterns from a local corpus of accepted and proposed GSoC applications.
   - Generate heuristics, prompt scaffolds, and draft scores.

2. Project intelligence
   - Scan a target repository locally.
   - Inspect GitHub issues and pull requests.
   - Separate activity from:
     - the applicant
     - maintainers
     - other contributors
   - Generate a project brief that is proposal-ready.

## Repo Layout

```text
gsoc-proposal-wisdom/
  README.md
  .gitignore
  install.sh
  bin/
    gsoc-wisdom-refresh
    gsoc-project-research
  skill/
    SKILL.md
    agents/openai.yaml
    scripts/
    references/
```

The actual Codex skill lives under `skill/`.

## Requirements

- Python 3.10+
- Codex, if you want to install this as a local skill
- `gh` CLI, if you want live GitHub issue and PR research
- `PyPDF2`, if your proposal corpus includes PDFs

## Quick Start

### Option 1: Run Directly From This Repo

Refresh proposal wisdom:

```bash
bin/gsoc-wisdom-refresh /path/to/proposal-corpus
```

Generate project research from a local repo and GitHub:

```bash
bin/gsoc-project-research --repo-path /path/to/repo --github owner/repo --user your-github-login
```

If you run `bin/gsoc-project-research` from inside the target repo, `--repo-path` is optional.

### Option 2: Install Into Codex

Install the skill and short commands:

```bash
./install.sh
```

After installation:

```bash
gsoc-wisdom-refresh /path/to/proposal-corpus
gsoc-project-research --repo-path /path/to/repo --github owner/repo --user your-github-login
```

## Recommended Workflow

1. Add new proposals to your local corpus.
2. Refresh corpus intelligence:

```bash
gsoc-wisdom-refresh /path/to/proposal-corpus
```

3. Generate repo and GitHub research:

```bash
gsoc-project-research --repo-path /path/to/repo --github owner/repo --user your-github-login
```

4. Use the skill in Codex:

```text
Use $gsoc-proposal-wisdom to draft my GSoC proposal using the refreshed corpus wisdom and the generated project research brief.
```

5. Score a draft if needed:

```bash
python3 skill/scripts/04_score_proposals.py \
  --patterns skill/references/generated/patterns.json \
  --input /path/to/draft.md
```

## Generated Outputs

When you refresh proposal wisdom, this repo writes:

- `skill/references/generated/manifest.json`
- `skill/references/generated/corpus_data.json`
- `skill/references/generated/patterns.json`
- `skill/references/generated/scores.json`
- `skill/references/generated/analysis_prompts.md`

When you generate project research, this repo writes:

- `skill/references/generated/project_research/<repo-slug>.json`
- `skill/references/generated/project_research/<repo-slug>.md`

These generated files are intentionally ignored by git in this repo so local research does not get committed by default.

## Notes

- The GitHub research layer uses a recent sampled window by default rather than blindly analyzing every issue and PR in repo history.
- The proposal corpus layer is designed to be rerun on the full corpus when new proposals are added.
- Generated project briefs can include local paths, issue links, and contributor activity, so review them before sharing publicly.

## 📫 Let's Connect!
If you like how this portfolio looks and performs, or if you just want to talk about front-end web development, feel free to reach out!

- **X (Twitter)**: [@nodesagar](https://x.com/nodesagar)
- **LinkedIn**: [in/nodesagar](https://www.linkedin.com/in/nodesagar/)
- **Instagram**: [@nodesagar](https://www.instagram.com/nodesagar/)
- **Github**: [@nodesagar](https://github.com/nodesagar)

<br/>

<p align="center">
  Built with ❤️ and ☕ by <b>Sagar</b><br>
  <i>If you found this project cool, consider giving it a ⭐!</i>
</p>
