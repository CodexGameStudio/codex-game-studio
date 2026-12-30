---
name: verify-milestone
description: Review a release candidate or playable milestone for build integrity, smoke tests, target performance and player-facing risks.
---

# Verify Milestone

For games with docs/Plan.md, compare the playtest with the full game goals and the scope approved for this milestone. Separate defects from new feature proposals. Bring significant additions back to the user with evidence, tradeoffs and a recommendation before expanding scope. Respect deferred and rejected ideas.

Read the target and acceptance cases in docs/Project.md. Check the intended revision and outstanding changes. Use `python studio.py doctor` and `python studio.py verify`. When a build target is configured, run `python studio.py run build` and identify the fresh output. If it is missing, use documented native commands or report the gap.

Start the actual target from normal entry. Check controls, the goal, a recovery path, persistence across restart where applicable and relevant display sizes. Compare performance on the same device and settings with warm-up. Keep headless results separate from physical-device measurements. For creative polish, present short evidence for human review.

Preserve logs and the playable artifact locally. Report the tested revision, controls, what passed, what failed and which checks remain. Do not sign, publish or distribute the result unless asked.
