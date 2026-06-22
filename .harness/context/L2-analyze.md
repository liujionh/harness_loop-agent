# L2 Requirements Analysis Phase Context

> Phase 1 specific: Load this file when entering requirements analysis.

## Requirements Decomposition Guide

### Feature Granularity Standards

Each feature should satisfy:
- **Independently verifiable**: Can be verified by running tests alone
- **2-5 test_steps**: Too many → split, too few → merge
- **Single responsibility**: One feature does one thing
- **Clear boundaries**: No vague overlap with other features

### Granularity Reference Examples

| Too Coarse (Need Split) | Just Right | Too Fine (Need Merge) |
|------------------------|-----------|----------------------|
| User management functionality | User registration endpoint | Create users table |
| CRUD endpoints | Get single user endpoint | Add email field |
| Authentication system | JWT token generation | Password hash function |

### test_steps Writing Standards

Each test_step must:
1. Describe specific input and expected output
2. Be mechanically verifiable (has clear expected result)
3. Cover normal path and at least one exception path

**Good test_step**:
```
"POST /api/users valid data (name+email+password) returns 201 and user ID"
"POST /api/users missing email field returns 400 and error message"
```

**Bad test_step**:
```
"Registration function works normally" — Too vague, cannot be mechanically verified
"API returns correct" — What does "correct" mean?
```

### Dependency Analysis

- `depends_on` only contains hard dependencies (must complete first)
- Soft dependencies (optional enhancements) not written in depends_on
- Avoid circular dependencies
- Try to keep dependency graph linear (F001→F002→F003)

### Requirements Specification Template (spec.md)

```markdown
# Requirements Specification

## Feature Description
One paragraph describing what needs to be implemented.

## Acceptance Criteria
- [ ] Criterion 1
- [ ] Criterion 2

## Impact Scope
- Modules involved: xxx
- Files involved: xxx

## Hard Constraints
- [Quote relevant constraints from coding-invariants.md]

## Open Decisions (Allow Agent Freedom)
- [List parts that can be handled flexibly]
```

### Self-Review Checklist

After requirements analysis complete, Initializer self-check:
1. Are each feature's test_steps truly verifiable?
2. Are dependencies reasonable (no cycles, no omissions)?
3. Any missing edge cases?
4. Are spec.md acceptance criteria clear and unambiguous?
5. Are hard constraints explicitly listed?
