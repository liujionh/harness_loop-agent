---
name: harness-debugging
description: Debugging skill — Provides systematic problem localization and fixing processes for Agents
origin: harness
---

# Debugging Skill (harness-debugging)

## Applicable Scenarios

- Quality gate failures (build/typecheck/lint/test errors)
- Test case failures
- Runtime errors or abnormal behavior
- Agent implementation results don't match expectations

## 5-Step Debugging Protocol

### Step 1: Confirm Problem

**Goal**: Accurately describe "what behavior is wrong"

```
1. Read full error message (don't just look at first line)
2. Confirm exact location of error (file:line number)
3. Confirm error type:
   - Compile error → Type mismatch, missing import, syntax error
   - Test failure → Assertion mismatch, Mock configuration error, async issue
   - Runtime error → Null pointer, out of bounds, permission issue
   - Logic error → Output doesn't match expectation but no error
4. Record: Expected behavior vs actual behavior
```

### Step 2: Minimize Reproduction

**Goal**: Find minimal trigger condition

```
1. Confirm if reproduction steps are stable (happens every time? intermittent?)
2. Remove irrelevant code, find minimal trigger scenario
3. Compare: what code changed before this appeared? (git diff)
4. If test failure: run test alone `npx jest path/to/test -t "test name"`
```

### Step 3: Analyze Root Cause

**Goal**: Find "why it's wrong"

```
Method A — Binary Search (most effective):
  1. Comment out half the code
  2. Problem still exists → Problem in remaining half
  3. Problem disappears → Problem in commented half
  4. Repeat until located to specific line

Method B — Log Tracing:
  1. Insert logger.info outputs at key paths to output variable values
  2. Trace data flow: input → processing → output
  3. Find location where data first "goes wrong"

Method C — Hypothesis Verification:
  1. List 3 most likely root cause hypotheses
  2. Design verification experiment for each hypothesis
  3. Verify from highest to lowest probability
  4. Narrow scope by elimination
```

### Step 4: Minimal Fix

**Goal**: Only change what must be changed, no more

```
1. Only modify the single point causing the problem
2. No "convenience refactoring" — fixing and refactoring are two independent operations
3. Immediately run failing tests after fix to confirm pass
4. Run complete test suite to confirm no regression
```

### Step 5: Verification and Recording

**Goal**: Ensure fix is effective and doesn't introduce new problems

```
1. Run complete quality gate (build + typecheck + lint + test)
2. Check coverage hasn't decreased
3. Record in progress.txt:
   - Problem: One-sentence description
   - Root cause: Why it happened
   - Fix: What was done
   - Lesson: How to avoid in future
```

## Common Error Quick Reference

### TypeScript Compile Errors

| Error | Common Cause | Quick Fix |
|-------|--------------|-----------|
| `Cannot find module 'xxx'` | Package not installed or missing @types | `npm install xxx @types/xxx` |
| `Type 'X' is not assignable to type 'Y'` | Type mismatch | Check interface definition, add type assertion or fix type |
| `Property 'xxx' does not exist on type 'Y'` | Missing property definition | Check interface definition, extend type |
| `Cannot find name 'xxx'` | Missing import | Add `import` statement |

### Jest Test Errors

| Error | Common Cause | Quick Fix |
|-------|--------------|-----------|
| `expected received` | Actual value doesn't match expectation | Use `console.log` to output actual value for comparison |
| `TypeError: xxx is not a function` | Mock not correctly configured | Check `jest.fn()` or `jest.mock()` |
| `Cannot read property of undefined` | Async data not awaited | Add `await` or `resolves` |
| `Timeout - Async callback not invoked` | Test timeout | Check if Promise resolves |
| `Jest did not exit one second after the test` | Uncleaned timer/connection | Add `afterEach` cleanup |

### Express Runtime Errors

| Error | Common Cause | Quick Fix |
|-------|--------------|-----------|
| `Cannot read property of undefined` | Request body not parsed | Check `express.json()` middleware |
| `Cannot set headers after they are sent` | Multiple res.send calls | Ensure each request only sends response once |
| `ECONNREFUSED` | External service not started | Check service address and port |
| `UnhandledPromiseRejection` | Missing async error handling | Add try-catch or `.catch()` |

## Debugging Discipline

1. **Don't guess**: First reproduce, then analyze, finally fix
2. **Don't change multiple places at once**: Only change one place at a time, verify before changing next
3. **Don't skip tests**: Must run tests to confirm after fix
4. **Don't over-fix**: Only fix bugs, no extra refactoring
5. **Record lessons**: Root cause and fix plan for every bug should be recorded in progress.txt
