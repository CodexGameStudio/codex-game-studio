---
name: verify-milestone
description: Review a release candidate or playable milestone for build integrity, smoke tests, target performance and player-facing risks.
---

# Verify Milestone

For games with an approved master plan, compare the playtest with the full game goals and the scope approved for this milestone. Separate defects from new feature proposals. Bring significant additions back to the user with evidence, tradeoffs and a recommendation before expanding scope. Respect deferred and rejected ideas.

Read the active milestone ID and acceptance cases in docs/Project.md. Read its approved chunk with `python studio.py roadmap M25` using the active ID, or read the relevant plan section in older projects. Check the intended revision and outstanding changes. Use `python studio.py doctor` when tools or the environment need checking. At playable handoff run `python studio.py verify --require-playtest` once on the integrated revision. When packaging is part of the milestone, build that revision and identify the fresh output. If the pipeline already builds the required artifact, reuse it. Otherwise run `python studio.py run build` when configured, use documented native commands, or report the gap.

The Director is accountable for acceptance. Assign a QA or build owner to execute and report the stage. Check that the evidence covers the intended revision, artifact, environment and acceptance cases. Rerun only when inputs change or evidence is missing, stale or insufficient. Use independent review for meaningful risks.

Start the actual target from normal entry. Check controls, the goal, a recovery path, persistence across restart where applicable and relevant display sizes. Compare performance on the same device and settings with warm-up. Keep headless results separate from physical-device measurements. For creative polish, present short evidence for human review.

Preserve logs and the playable artifact locally. Report the tested revision, controls, what passed, what failed and which checks remain. Do not sign, publish or distribute the result unless asked.
