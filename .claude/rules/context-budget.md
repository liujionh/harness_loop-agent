# Context Budget Rules

## Core Principle

When context window fill rate exceeds 40%, output quality rapidly deteriorates (hallucinations, circular output, format errors). Token consumption is not the constraint — better to spend more tokens than to compromise context completeness and accuracy.

## Context Layered Loading

### L1 — Session Resident Layer
- **Loading Method**: Automatically loaded via CLAUDE.md
- **Content**: Project name, tech stack, Harness index table, feature statistics
- **Principle**: Only include immutable or rarely changing information, but do not compress just to save tokens

### L2 — Phase Triggered Layer
- **Loading Method**: Actively read when Agent enters specific phase
- **Files**:
  - `L2-analyze.md`: Requirements decomposition guide
  - `L2-coding.md`: Coding standards
  - `L2-review.md`: Review checklist
- **Principle**: Only load knowledge needed for current phase, but do not limit detail level of each file

### L3 — Deep Context
- **Loading Method**: Read only when Agent determines need
- **Files**: `L3-deep/api-reference.md`, `L3-deep/testing-patterns.md`
- **Principle**: Load whenever it helps improve implementation quality, no length limit

## Context Discipline

1. **Don't read all files at once** — Load on-demand (this is a quality principle, not cost-saving)
2. **Archive stale progress.txt content to session files** — Keep information fresh
3. **Only read needed features from feature_list.json** — Reduce interference, improve focus
4. **Prioritize reading interfaces/type definitions for code files** — Read implementation details on-demand
5. **Consider compressing context at phase boundaries** — When transitioning from coding to review phase, can discard temporary exploration results from coding phase
