# L2 Review Phase Context

> Phase 4 specific: Load this file when entering review.

## Review Checklist

### Stage 1: Spec Compliance

- [ ] Implementation covers all functional points in feature description
- [ ] Each test_step has corresponding test
- [ ] No over-implementation beyond requirements
- [ ] spec.md acceptance criteria all satisfied
- [ ] Hard constraints observed

### Stage 2: Test Validity

- [ ] Tests verify behavior described by test_step (not just calling functions)
- [ ] No empty assertions (expect(true).toBe(true))
- [ ] Edge cases covered
- [ ] Exception paths covered
- [ ] Mock usage reasonable (not over-mocked)
- [ ] Test naming clear

### Stage 3: Code Quality

- [ ] Error handling complete (no silent swallowing)
- [ ] No hardcoded magic values
- [ ] Naming clear and consistent
- [ ] Functions ≤ 50 lines
- [ ] Files ≤ 800 lines
- [ ] Nesting ≤ 4 levels
- [ ] Layered architecture compliant
- [ ] No security risks

## Severity Quick Reference

| Level | Trigger Condition | Action |
|-------|-------------------|--------|
| CRITICAL | Security vulnerabilities/data loss/functional failure | Block, return to Phase 3 |
| HIGH | Logic errors/invalid tests/important quality | Strongly recommend fix |
| MEDIUM | Maintainability/naming/minor architecture deviations | Consider fix |
| LOW | Style/comments/minor refactoring | Optional |

## Common Anti-Pattern Quick Reference

### Security Class
- Hardcoded keys/credentials → CRITICAL
- SQL concatenation → CRITICAL
- Unvalidated user input → CRITICAL
- Unescaped output → HIGH

### Testing Class
- Empty assertions → HIGH
- Over-mocking → MEDIUM
- Only test happy path → HIGH
- Tests coupled to implementation → MEDIUM

### Code Class
- Fat Controller → HIGH
- Cross-layer direct dependency → HIGH
- Silent error swallowing → CRITICAL
- Magic numbers → MEDIUM

### Architecture Class
- Circular dependency → HIGH
- Primitive obsession → MEDIUM
- Over-abstraction → LOW

## Review Conclusion Rules

- **APPROVED**: Zero CRITICAL, zero or few HIGH
- **NEEDS_CHANGES**: Any CRITICAL or many HIGH
- Coding review maximum 2 rounds, beyond that escalate to human decision
