# Team Conventions and Tacit Knowledge

> Records knowledge Agents need to know but cannot directly derive from code.

## Project Conventions

### File Naming
- Agent definitions: `harness-{role}.md`
- Command definitions: `harness-{command}.md`
- Skill definitions: `harness-{skill}/SKILL.md`
- Rule definitions: `{domain}.md` (e.g., `pipeline-gates.md`)
- Context files: `L1-core.md`, `L2-{stage}.md`, `L3-deep/{topic}.md`

### Directory Conventions
- `.claude/` — Claude Code native extensions (agents, commands, skills, rules)
- `.harness/` — Runtime state (config, context, wiki, changes, sessions)
- `src/` — Target project source code
- `tests/` — Target project tests

### State File Conventions
- `feature_list.json` — Initializer only creates structure, Coder only modifies passes/notes
- `progress.txt` — Append-only, don't delete old content (but will archive to sessions/)
- `change-log.jsonl` — Append-only JSON Lines, one record per line

### Git Conventions
- Commit format: `<type>(<scope>): <description>`
- Must include Trailer: `Harness-Feature-ID: F001`
- Optional Trailers: `Constraint:`, `Rejected:`, `Directive:`, `Confidence:`, `Scope-risk:`, `Not-tested:`
- Note: Git commit trailer is not equivalent to change-log.jsonl ChangeLogEntry, they are independent
- One independent commit per feature

### Tech Stack Conventions
- Runtime: Node.js
- Language: TypeScript (strict mode)
- Framework: Express
- Validation: Zod
- Testing: Jest + Supertest
- Package management: npm

## Tacit Knowledge

### Why use JSON not Markdown for feature_list.json?
Models won't arbitrarily modify JSON file field structures, but will arbitrarily modify Markdown file format and content. JSON format naturally constrains model behavior.

### Why is review Agent read-only?
The Agent that does and the Agent that judges must be separate. Shared context leads reviewers to "accommodate" implementer's results, letting the AI that writes code review its own code almost always lets its own issues pass.

### Why must gates be exit code?
Any rule that cannot be automatically checked by program, Agents will gradually deviate from. Natural language gate conditions (like "check if CI passes") are vague to Agents; only mechanized conditions like exit code = 0 can truly constrain behavior.

### control context fill rate below 40%?
Above 40%, output quality rapidly degrades — hallucinations increase, circular output, format errors. This is an inherent LLM limitation.

### Why is there a review loop limit?
Unlimited review loops lead to infinite Agent self-correction ("fix→review→fix again"), wasting massive tokens and time. With a limit, exceeding escalates to human, more efficient.

### Why "boring technology better"?
Prefer standard libraries and widely validated packages. New tech is interesting but higher risk, less documentation, Agents more error-prone.
