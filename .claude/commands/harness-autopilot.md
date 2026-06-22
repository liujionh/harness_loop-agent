---
description: Given a project description, I automatically complete the entire project from requirements to delivery without human intervention
---

# /harness-autopilot

Provide a project description, and I will automatically complete the entire process from requirements analysis to coding and delivery. No manual confirmation required.

## Usage

```
/harness-autopilot A user management system with JWT authentication, including registration, login, profile, and role permissions
```

## Parameters

- `$ARGUMENTS` — Project description (be as specific as possible, including feature list, tech stack, special requirements)

## Execution Steps (Fully Automated, No Pauses)

1. **Initialization** — Call harness-initializer to break down into features, generate feature_list.json
2. **Output Summary** — Display feature list, continue immediately
3. **Code Each Feature** — For each feature, execute:
   - Call harness-coder (TDD coding)
   - Call harness-reviewer (three-phase review)
   - Call harness-verifier (8-phase quality gates, including consistency check)
4. **Global Verification** — After all features complete, run full build/lint/test
5. **Delivery Report** — Output complete delivery report, automatically complete

## What You Need to Do

- Provide project description, then wait for completion
- No confirmation needed during the process

## Safety Mechanisms

- Retry limit per feature read from harness.json (separate limits for coding/review/verification)
- Consecutive failure limit read from harness.json, auto-stop when reached
- All quality gates mechanically verified (exit code = 0)
- Every commit creates a git commit, can rollback anytime

## $ARGUMENTS
