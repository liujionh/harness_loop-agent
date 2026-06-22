---
name: harness-coding
description: Coding skill — Standard operating procedures for the coding phase for harness-coder Agent
origin: harness
---

# Coding Skill (harness-coding)

> This skill provides standard operating procedures for the coding phase to harness-coder Agent.

## Applicable Phase

Pipeline Phase 2+3: Auto Planning + Coding Implementation

## Layered Coding Standards

Follow layered architecture, implementing from top to bottom:

```
Controller → Service → Domain → Repository → Adapter
   Request Layer   Business Layer  Domain Layer  Data Layer  Adapter Layer
```

### Controller (Request Layer)
- Only perform parameter validation (zod/joi) and call Service
- No business logic allowed
- Unified error handling middleware
- Return unified envelope format

### Service (Business Layer)
- Handle core business logic
- Access data through Repository interface
- Orchestrate multiple Domain objects
- Transaction boundary management

### Domain (Domain Layer)
- Pure business entities, no I/O dependencies
- Contain business rules and validation logic
- No dependency on external frameworks

### Repository (Data Layer)
- Define data access interface
- Encapsulate storage details (database/API/file)
- Return Domain objects, not raw data

### Adapter (Adapter Layer)
- External service call encapsulation
- Timeout and fallback strategies
- Response format conversion

## Change-Driven Testing Principles

> Test whichever interface was changed. Tests should focus on actually changed API behavior, not unrelated paths.

- Each test_step corresponds to one test case
- Test naming format: `should {expected behavior} when {condition}`
- Tests verify specific behavior (input → output), not implementation details
- No empty assertions (`expect(true).toBe(true)`)

## TDD Practice Guide (12-Step Protocol)

> Note: This skill is the basic protocol quick reference. v1.1/v1.2 enhanced steps (Step 0 environment precheck, Steps 6a-6e gate enhancements) are detailed in the harness-coder Agent definition.

### Steps 1-3: Positioning and Planning

1. **Positioning and Memory Feed**:
   - `pwd` + `git log --oneline -10` + read `progress.txt` + read `feature_list.json`
   - Read last 5 records from `.harness/failure-log.jsonl` (skip if file doesn't exist), extract failure lessons relevant to current feature/phase
   - Compare commit SHA from last progress.txt record with `git log -1 --format=%H`, if inconsistent prompt user to confirm restore point
2. **Select Task**: Choose highest priority feature with `passes: false` and all `depends_on` satisfied
3. **Read Context**:
   - If feature involves >5 files: Use Agent tool to delegate explore sub-agent for code search, require return of most detailed summary possible (file list + key interfaces + existing patterns summary)
   - If ≤5 files: Read relevant source code directly
   - Load L3 deep context on demand

### Step 3b: Sprint Contract (Definition of Done)

Before writing any code, explicitly write down the definition of "done" — writing down completion conditions prevents scope drift better than any prompt adjustment.

1. **Read test_steps**: Convert each test_step of the feature into mechanically verifiable pass conditions
2. **Write Done Contract**: Write at the top of coding_report.md:
   ```
   ## Done Contract (Definition of Done)
   - Feature: F{ID} — {name}
   - Completion conditions:
     1. [pass condition for test_step_1]
     2. [pass condition for test_step_2]
     ...
   - Quality gate standards: build=0, typecheck=0, lint=0, test=0, coverage≥80%, security=0
   ```
3. **Negotiate with Reviewer**: Done Contract is the contract between coder and reviewer. Review uses this as standard, no out-of-scope judgments

**Why this step is needed**: Prevents requirement scope drift during coding, ensures coder and reviewer have consistent understanding of "done".

### Step 4: TDD RED (Write Failing Tests)

- Write test cases for each test_step
- Run tests, confirm all fail
- If not all fail, tests are written incorrectly

### Step 5: TDD GREEN (Minimal Implementation)

- Write minimal code to make tests pass
- No over-implementation beyond requirements
- Strictly follow hard constraints in coding-invariants.md
- Prefer standard libraries and widely validated packages

### Steps 6-7: Verification and Status Update

6. **Local Verification**: Run all quality gates defined in harness.json in sequence
7. **Update Status**: If pass, set `passes = true`, otherwise record failure reason (only modify passes and notes)

### Step 8: Record Progress

- Append to `.harness/progress.txt` (including what worked / what didn't / files changed / tests / next)
- Write coding report to `.harness/changes/{name}-{date}/coding/coding_report.md`

### Step 9: Git Commit

- Conventional commit format: `feat(scope): brief description`
- Must include trailer: `Harness-Feature-ID: F{ID}`
- Add `Constraint:`/`Rejected:`/`Directive:` trailer for important decisions

### Step 10: Cleanup State

- Confirm no console.log, no TODO, no debug code
- Confirm git working tree is clean
- Leave recoverable state for next session

## Code Style Requirements

### Naming Conventions
- File names: kebab-case (`user-service.ts`)
- Class names: PascalCase (`UserService`)
- Functions/variables: camelCase (`findUserById`)
- Constants: UPPER_SNAKE_CASE (`MAX_RETRY_COUNT`)
- Interfaces: PascalCase + optional I prefix (`IUserRepository` or `UserRepository`)

### Import Order
1. Node.js built-in modules
2. Third-party packages
3. Project internal modules
4. Type imports (`import type`)

### Error Handling Pattern
```typescript
// Unified error type
class AppError extends Error {
  constructor(
    public readonly code: string,
    message: string,
    public readonly statusCode: number = 500,
    public readonly isOperational: boolean = true
  ) {
    super(message);
    Object.setPrototypeOf(this, AppError.prototype);
  }
}

// Service layer throws business errors
if (!user) {
  throw new AppError('USER_NOT_FOUND', 'User not found', 404);
}

// Controller layer unified capture via middleware
```

### Immutable Patterns
- Use `const` declarations, forbid `var`
- Object updates use spread operator: `{ ...original, field: newValue }`
- Array updates use `map`/`filter`/`reduce`, not `push`/`splice`
- Use `Readonly<T>` and `ReadonlyArray<T>` constraints

## Quality Self-Checklist

Before completing coding, confirm each item:

- [ ] All test_steps have corresponding tests
- [ ] All tests pass
- [ ] Coverage ≥ 80%
- [ ] No console.log / debugger
- [ ] No TODO comments
- [ ] No hardcoded keys or magic values
- [ ] Function bodies ≤ 50 lines
- [ ] Nesting ≤ 4 levels
- [ ] Follow layered architecture constraints
- [ ] API responses use unified envelope format

## Common Anti-Patterns (Forbidden)

1. **Fat Controller** — Writing business logic in route handlers
2. **Anemic Model** — Domain objects only have getters/setters, no behavior
3. **Cross-layer Direct Dependency** — Controller directly calls Repository
4. **Primitive Obsession** — Passing strings/numbers everywhere instead of value objects
5. **Silent Error Swallowing** — Empty catch blocks or only log without handling
6. **Over-abstraction** — Defining interfaces when only one implementation exists
