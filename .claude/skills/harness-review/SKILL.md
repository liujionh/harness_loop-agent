---
name: harness-review
description: Review skill — Provides standard operating procedures for the review phase for harness-reviewer Agent
origin: harness
---

# Review Skill (harness-review)

> This skill provides standard operating procedures for the review phase to harness-reviewer Agent.

## Applicable Phase

Pipeline Phase 4: Review Check

## Three-Stage Review Process

### Stage 1: Spec Compliance

**Goal**: Verify implementation matches requirement specifications

Check items:
1. Does implementation cover all functional points in feature description?
2. Does each test_step have corresponding test?
3. Is there over-implementation beyond requirement scope?
4. Are all acceptance criteria in spec.md satisfied?
5. Are hard constraints followed (from coding-invariants.md)?

Judgment criteria:
- All functional points covered → Pass
- Has omissions → CRITICAL
- Has over-implementation → HIGH
- Deviations not affecting functionality → MEDIUM

### Stage 2: Test Validity

**Goal**: Verify tests truly verify expected behavior

Check items:
1. Do tests verify behavior described by test_step (not just calling functions)?
2. Are there empty tests (only asserting true or no assertions)?
3. Are edge cases covered?
4. Are exception paths covered?
5. Are tests coupled to implementation details (shouldn't be)?
6. Are Mocks/Stubs reasonable (not over-mocked)?

Common test anti-patterns:
- `expect(true).toBe(true)` — meaningless assertion
- Tests only verify function was called, not return value
- Over-mocking makes tests meaningless
- Only test happy path, ignore error scenarios
- Test name doesn't match actual verified content

### Stage 3: Code Quality

**Goal**: Evaluate maintainability and security

**Error Handling**
- Are all errors handled explicitly?
- Is there silent error swallowing?
- Are error messages clear?

**Code Cleanliness**
- Are there hardcoded magic values?
- Is naming clear and consistent?
- Are functions small enough (≤50 lines)?
- Are files focused (≤800 lines)?

**Architecture Compliance**
- Follow layered architecture constraints?
- Cross-layer calls through interfaces?
- Any circular dependencies?

**Security Check**
- Hardcoded keys/credentials?
- User input validation?
- SQL queries parameterized?
- XSS/injection risks?

**Performance Concerns**
- N+1 queries?
- Missing pagination/limits?
- Unnecessary synchronous operations?

## Severity Rating Standards

### CRITICAL (Blocker)
- Security vulnerabilities (injection, XSS, key leakage)
- Data loss risk
- Complete functional failure
- Violation of core coding constraints (coding-invariants.md)

**Action**: Must fix, return to Phase 3

### HIGH (Warning)
- Important quality issues (missing error handling, invalid tests)
- Logic errors that may cause bugs
- Obvious performance issues

**Action**: Strongly recommend fix

### MEDIUM (Info)
- Maintainability issues (poor naming, overly long functions)
- Missing edge tests
- Minor architecture deviations

**Action**: Consider fixing

### LOW (Note)
- Style suggestions
- Comment improvements
- Minor refactoring opportunities

**Action**: Optional

## Review Report Template

```markdown
# Review Report — Feature {ID}

## Conclusion: APPROVED | NEEDS_CHANGES

## Findings

### [CRITICAL] Issue Description
- **File**: src/example.ts:42
- **Problem**: Specific problem description
- **Fix**: Specific fix suggestion
- **Reason**: Why this is a problem

### [HIGH] Issue Description
...

### [MEDIUM] Issue Description
...

### [LOW] Issue Description
...

## Positive Observations
- Worthwhile practices

## Statistics
- CRITICAL: N | HIGH: N | MEDIUM: N | LOW: N
- Recommendation: APPROVED / NEEDS_CHANGES
```

## Review Discipline

1. **Read-only principle**: Reviewer doesn't modify code, only outputs report
2. **Version increment**: review_v1.md → review_v2.md, don't delete old versions
3. **Objective description**: Each finding must include file path and line number
4. **Constructive**: Each issue must include fix suggestion
5. **Fair**: Record positive observations, not just problems
6. **Loop limit**: Coding review maximum 2 rounds, beyond that escalate to human decision
