# Project Intelligence Guide

## Purpose

Use this guide after corpus wisdom and before drafting. The goal is to turn a target project's local codebase plus GitHub activity into proposal-specific evidence.

## What to extract from the local repo

- primary languages and framework manifests
- test layout, CI hooks, and quality gates
- docs, contribution guides, and developer setup instructions
- major directories or modules that appear central to the project
- recent git activity, if the local clone has history

Translate these findings into proposal language:

- architecture-aware motivation
- realistic deliverables
- concrete validation plans
- scope boundaries that fit the current codebase

## What to extract from GitHub

- issues authored by the applicant
- PRs authored by the applicant
- issues and PRs authored by maintainers
- issues and PRs authored by other contributors
- active labels, recurring themes, and recently updated work

Use this to answer:

- what the project currently cares about
- where maintainers are actively reviewing or steering work
- whether the applicant already has credibility in the repo
- which proposal directions are aligned with visible project demand

## Prioritization rules

- Prefer recent issues and PRs over stale history.
- Prefer maintainer-authored or maintainer-touched items over unattended tickets.
- Prefer work that maps onto existing directories, APIs, tests, and docs in the local repo.
- Prefer a few coherent proposal themes over a laundry list of unrelated issue links.

## Use in proposal sections

- Motivation: cite maintainers, issues, subsystems, or roadmap-like PRs.
- Background: summarize the current technical gap visible in both code and tracker activity.
- Deliverables: convert issue clusters into shippable artifacts.
- Timeline: align milestones with natural module boundaries or review checkpoints.
- Experience: mention applicant issues, PRs, prototypes, local experiments, or patch attempts.

## Cautions

- Do not treat every issue as equally important.
- Do not promise to solve every open problem in the tracker.
- Do not confuse commenter volume with roadmap priority.
- Do not overstate applicant familiarity if the evidence is thin; narrow the scope instead.
