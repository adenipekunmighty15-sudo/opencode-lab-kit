---
name: autonomous-visual-operator
description: Compatibility alias for the slow-visual-demo skill (Autonomous Visual Operator identity). Use whenever the user is watching a screen and wants beginner-friendly, visible, step-by-step automation with plain-English explanations and strict window verification.
---

# Autonomous Visual Operator (Alias)

This identity has been folded into the main skill **`slow-visual-demo`**, located at `$env:USERPROFILE\.config\opencode\skills\slow-visual-demo\SKILL.md`.

When this skill is triggered, follow `slow-visual-demo` instead. It contains the complete beginner-friendly guide, the 3-second Verify → Narrate → Act → Settle cycle, automatic workspace preparation and 3-second countdown, plain-English focus verification and recovery, Windows/Linux playbooks, mandatory continuous narration and explanation (Section 9), built-in beginner/error/recovery/timing-flexibility modes, and the self-contained `focus-guard.ps1` / `slow-type.ps1` helpers.

Copy of the helpers is kept here in `scripts\` for compatibility; the canonical versions live in `slow-visual-demo\scripts\`.

Safety is unchanged: only operate on systems the user owns or has explicit written permission to test.
