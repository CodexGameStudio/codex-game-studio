# Playable acceptance checklist

Choose checks that exercise this change. Keep a short repeatable test plus a normal route through actual controls.

| Question | Record |
|---|---|
| What should happen? | Input, visible feedback and expected state. |
| What could break? | An invalid input, repeat, collision, interrupted animation or reload. |
| Can a player reach it? | Enter from the real menu or spawn without teleporting or setting the reward directly. |
| Is presentation correct? | A target-size frame, short motion clip or observed audio behavior. |
| Can the player recover? | Retry, clean restart, saved progress and no duplicated rewards where relevant. |
| Which performance claims are justified? | Same hardware, quality, scene, resolution and warm-up for before and after. Report frame-time distribution and sample length. |
| Is this ready to share? | Fresh package, target startup, controls, goal, known issues and revision. Keep subjective playtest notes separate. |

**Example** — Collect a coin, leave its trigger and return. The balance rises once and the HUD matches. Save to an isolated slot, relaunch and repeat. Check that the coin stays gone. Exercise one normal route from spawn alongside the short checkpoint test.

## Compare workflow efficiency

Use the same starting revision, model, effort, inputs, acceptance tests and hardware. Alternate the order of repeat runs. Change one variable at a time, such as adding the editor bridge. Track accepted tasks out of assigned, total wall minutes, human intervention and total tokens or credits including retries and helpers. Divide each total by the number of accepted tasks. Use “unavailable” for missing usage or zero acceptances. Record cache and billing differences. Elapsed test time in a studio report only covers the check itself.

| Revision and task | Workflow | Passed / assigned | Total minutes | Total tokens or credits | Human fixes | Regressions |
|---|---|---:|---:|---:|---:|---|
| | | | | | | |
