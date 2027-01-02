---
name: verify-gameplay
description: Test playable changes, reproduce player bugs or verify state, controls, visuals and restart behavior in the active engine.
---

# Verify Gameplay

Identify the starting scene or isolated save, control sequence, expected visible effect and game-state transition. For timing changes record the target hardware and settings. Use an expendable profile and preserve real player saves.

Run the closest focused check. A test scene may shorten setup. Separately exercise the changed behavior with the actual binding. For visual changes inspect a rendered frame at target size. For animation or responsiveness inspect motion. For multiplayer compare server and client observations. Include a relevant failure, repeated action or restart.

Run `python studio.py verify` on the integrated revision when configured. If this check is part of a playable milestone handoff, use its strict verification stage instead of running both pipelines. A QA owner assigned by the director can execute the stage. Record the tested revision and environment, then check the steps in .studio/latest.json or game_studio.latest_report. The director reviews that evidence and repeats only missing or affected checks. Seek an independent check for risks such as save compatibility, regressions across systems or performance changes whose effects are hard to judge. Read only the relevant failure log or evidence. Check what the configured tests actually prove. Observe choice variety, feedback, recovery and whether repeated play loses interest. Record subjective observations and the play conditions that produced them. A successful import or a logic check alone cannot verify gameplay. Add a narrow regression case, fix and replay if requested to implement.

Give the observed result and decisive evidence. Label simulation, missing hardware, subjective feel and uncovered paths.
