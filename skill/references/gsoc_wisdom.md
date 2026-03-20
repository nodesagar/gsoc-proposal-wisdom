# Distilled GSoC Proposal Wisdom

## Core Reading

Treat this file as the human-readable playbook. Use `generated/patterns.json` for corpus frequencies and weights, and `generated/scores.json` when you want comparative examples.

## What the corpus rewards

- Show project fit early. Strong proposals usually explain why this organization and this project, not just why GSoC sounds exciting.
- Make the work legible. Accepted proposals repeatedly turn ambition into deliverables, milestones, and reviewable checkpoints.
- Reduce mentor risk. Availability, timezone, testing plans, documentation, and communication signals make a draft feel safer to accept.
- Demonstrate codebase contact. Issues, PRs, specs, prototypes, or concrete subsystem references make motivation believable.
- Separate goals from outputs. "Learn X" is not a deliverable; a merged feature, tutorial, API, migration, benchmark, or documented module is.
- Keep scope credible. Narrow and sharp beats broad and hand-wavy.

## Canonical proposal blueprint

Use this order unless the target organization requires a different template:

1. Project snapshot
   - title, organization, mentors, applicant, timezone, expected hours
2. Abstract
   - problem, proposed intervention, expected outcome
3. Motivation and fit
   - why this org, why this project, why now, why this applicant
4. Problem statement or background
   - current gap, constraints, technical context
5. Proposed approach
   - architecture, phases, tradeoffs, out-of-scope boundaries
6. Deliverables
   - concrete outputs and success signals
7. Relevant experience and contributions
   - prior work, OSS history, prototypes, technical strengths
8. Testing and documentation
   - validation plan, review loops, user or maintainer docs
9. Timeline
   - weeks or phases tied to observable milestones
10. Availability and communication
   - hours per week, timezone, other commitments, preferred sync habits
11. Post-program plan
   - maintenance, follow-up contributions, adoption path

## Drafting heuristics

- Open with the project's problem and intended impact. Biography should support the pitch, not replace it.
- Mention named tools, files, APIs, specs, or issue links when possible.
- Convert each major objective into an artifact a mentor could review.
- Add fallback thinking where uncertainty is real: a reduced milestone, a staged rollout, or a deferred nice-to-have.
- Keep the testing story near the implementation plan. Reviewers want to know how correctness will be protected.
- If prior contributions are light, compensate with a smaller scope and stronger codebase analysis.
- If the project is docs-heavy, make learning outcomes secondary and user-facing documentation outputs primary.

## Revision checklist

- Can a mentor tell what will exist by week 4, week 8, and the final week?
- Does the proposal explain why the applicant is a credible fit for this exact project?
- Are the deliverables phrased as outputs instead of intentions?
- Is there a visible testing and documentation plan?
- Are availability and timezone details explicit?
- Does the draft reference real project context instead of generic OSS language?
- Does the scope look finishable by one student in one summer?

## Cautions

- The corpus is heavily biased toward accepted proposals, so use "red flags" as soft warnings, not deterministic rejection logic.
- Structure patterns generalize better than domain details. Copy the decision-making shape, not the topic-specific implementation.
