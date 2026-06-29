# Open Code Review Integration

> Alibaba Open Code Review tool adapter for Harness project

## Overview

Open Code Review (OCR) is an AI-powered code review tool validated at scale:
- **Monthly Active Users**: 20,000+
- **Review Tasks**: 3.7 million
- **Localization Accuracy**: 97%
- **False Positive Filter**: 52.63%

### Integration Approach

This integration uses a **tool adapter layer**:
- ✅ No OCR source code copied
- ✅ No Harness core flow modified
- ✅ Independent tool, runnable anytime
- ✅ Standardized output format
- ✅ Easy to debug and rollback

---

## Files Added

| File | Size | Description |
|------|------|-------------|
| `.harness/tools/__init__.py` | - | Tools module init |
| `.harness/tools/open_code_review_runner.py` | 7.8KB | Core runner (subprocess wrapper) |
| `.harness/rules/open_code_review_rule.json` | 6.2KB | 5 domain rules |
| `.harness/outputs/.gitkeep` | - | Output directory placeholder |
| `scripts/run_open_code_review.sh` | 1.8KB | One-click runner script |
| `docs/open_code_review_integration.md` | This file | Integration documentation |
| `.gitignore` (modified) | +2 lines | Ignore output files |

---

## Install Open Code Review

### Step 1: Install OCR CLI

```bash
npm install -g @alibaba-group/open-code-review
```

### Step 2: Verify Installation

```bash
ocr --version
```

Expected output: `ocr version x.x.x`

---

## Configure LLM Provider

### Configure Provider

```bash
# Set LLM provider
ocr config provider anthropic

# Or other providers
ocr config provider openai
ocr config provider qwen
```

### Configure Model

```bash
# Set model
ocr config model claude-opus-4-7

# Or other models
ocr config model gpt-4
ocr config model qwen-max
```

### Set API Key

```bash
# Set environment variable
export ANTHROPIC_API_KEY="your-api-key"

# Or add to ~/.bashrc or ~/.zshrc
echo 'export ANTHROPIC_API_KEY="your-api-key"' >> ~/.bashrc
```

---

## Run Review

### Method 1: One-Click (Recommended)

```bash
./scripts/run_open_code_review.sh
```

This will:
- Check Git repository
- Check Python and OCR CLI
- Run the runner with all arguments
- Display summary

### Method 2: Direct Runner Call

```bash
# Default: review current workspace changes
python .harness/tools/open_code_review_runner.py

# Review specific range
python .harness/tools/open_code_review_runner.py --from main --to HEAD

# Review single commit
python .harness/tools/open_code_review_runner.py --commit abc123

# Custom rule file and timeout
python .harness/tools/open_code_review_runner.py \
    --rule custom_rules.json \
    --timeout 600
```

### Method 3: Custom Arguments

```bash
# All available arguments
./scripts/run_open_code_review.sh --from main --to HEAD --timeout 600
```

---

## Output Files

### 1. open_code_review_result.json

Raw output containing complete OCR run information:

```json
{
  "timestamp": "2026-06-29T15:30:00Z",
  "command": "ocr review --from main --to HEAD ...",
  "returncode": 0,
  "duration_sec": 15.3,
  "stdout": "{OCR JSON output}",
  "stderr": ""
}
```

**Fields**:
- `timestamp`: Run time
- `command`: Actual command executed
- `returncode`: Exit code (0 = success)
- `duration_sec`: Duration in seconds
- `stdout`: OCR standard output (JSON format)
- `stderr`: OCR error output

### 2. open_code_review_summary.json

Standardized summary for quick viewing:

```json
{
  "tool": "open-code-review",
  "timestamp": "2026-06-29T15:30:00Z",
  "status": "success",
  "parse_ok": true,
  "returncode": 0,
  "duration_sec": 15.3,
  "total_issues": 5,
  "by_severity": {
    "CRITICAL": 1,
    "HIGH": 0,
    "MEDIUM": 2,
    "LOW": 2,
    "UNKNOWN": 0
  },
  "files_with_issues": [
    "src/main.py",
    ".harness/config/harness.json"
  ],
  "result_file": ".harness/outputs/open_code_review_result.json",
  "error": null
}
```

**Fields**:
- `tool`: Tool identifier
- `timestamp`: Run time
- `status`: One of: `success`, `failed`, `timeout`, `no_ocr`, `no_git`, `no_rule`, `no_output`
- `parse_ok`: Whether JSON parsing succeeded
- `returncode`: Exit code
- `duration_sec`: Duration in seconds
- `total_issues`: Total number of issues found
- `by_severity`: Issue count by severity level
- `files_with_issues`: List of files with issues
- `result_file`: Path to result file
- `error`: Error message (if any)

---

## Summary Status

The `status` field indicates the outcome:

| Status | Description | Exit Code |
|--------|-------------|-----------|
| `success` | OCR ran successfully, issues found | 0 |
| `failed` | OCR ran but failed (non-zero exit) | 1+ |
| `timeout` | OCR command timed out | 1 |
| `no_ocr` | OCR CLI not found | 1 |
| `no_git` | Not in a Git repository | 1 |
| `no_rule` | Rule file not found (uses built-in) | 0 |
| `no_output` | OCR produced no stdout | 1 |
| `error` | Unexpected error | 1 |

The `parse_ok` field indicates JSON parsing:
- `true`: JSON parsed successfully
- `false`: JSON parsing failed (raw output saved to result file)

---

## Troubleshooting

### Problem 1: OCR CLI Not Found

**Symptom**: `❌ OCR CLI not found`

**Solution**:
```bash
npm install -g @alibaba-group/open-code-review
```

### Problem 2: API Key Not Configured

**Symptom**: OCR returns authentication error

**Solution**:
```bash
export ANTHROPIC_API_KEY="your-api-key"
# Or add to ~/.bashrc
```

### Problem 3: Rule File Not Found

**Symptom**: `⚠️ Rule file not found`

**Solution**:
- Check file path: `.harness/rules/open_code_review_rule.json`
- OCR will use built-in rules if file missing
- Or create custom rule file

### Problem 4: Not a Git Repository

**Symptom**: `❌ Not a Git repository`

**Solution**:
```bash
git init
git add .
git commit -m "Initial commit"
```

### Problem 5: JSON Parse Failed

**Symptom**: `⚠️ Failed to parse OCR JSON output`

**Solution**:
- Check `open_code_review_result.json` stderr field
- May be OCR CLI version incompatibility
- Or OCR output not in JSON format

### Problem 6: Command Timeout

**Symptom**: `⏱️ OCR command timed out`

**Solution**:
- Increase timeout: `--timeout 600`
- Or check if OCR is stuck on large diff

---

## Rule File

The rule file `.harness/rules/open_code_review_rule.json` contains 5 domain rules:

### 1. Python Exception Handling

**Checks**:
- No bare `except:`
- No `except Exception: pass`
- subprocess calls must check returncode
- File writes must ensure parent directory exists
- JSON parse failures must preserve output

### 2. Logging and Evidence

**Checks**:
- Key tool calls must save: command, stdout, stderr, returncode, duration
- Exceptions must log error with stack trace
- No sensitive info (token, password, secret) in logs
- Use logging module, not print()

### 3. JSON Configuration

**Checks**:
- Valid JSON format
- Consistent field naming
- Invalid path fields
- Correct types (boolean, number, array, object)
- Clear version number format

### 4. Markdown Documentation

**Checks**:
- Installation, configuration, run, output, troubleshooting sections
- Commands in code blocks
- Code blocks with language tags
- Consistent file paths

### 5. Runner Self-Check

**Checks**:
- Runner must handle all failure scenarios gracefully:
  - OCR CLI missing → generate summary, status="no_ocr"
  - Rule file missing → warn, use built-in rules
  - Not Git repo → generate summary, status="no_git"
  - JSON parse fail → generate summary, parse_ok=false
  - Timeout → generate summary, status="timeout"
  - No stdout → generate summary, status="no_output"

---

## Notes

### Design Principles

This integration follows these principles:

1. **Stability First**: All exception scenarios generate summary
2. **Output Consistency**: Fixed summary fields regardless of success/failure
3. **Failure Visibility**: Clear error messages and status codes
4. **Ease of Use**: Default behavior (review workspace) works intuitively
5. **Self-Check**: Rules include runner self-validation

### Severity Normalization

OCR outputs are normalized to 5 standard levels:

| OCR Severity | Normalized Severity |
|-------------|---------------------|
| HIGH | CRITICAL |
| MEDIUM | HIGH |
| LOW | MEDIUM |
| INFO | LOW |
| (unknown) | UNKNOWN |

### Output Compatibility

The runner supports multiple OCR output formats:
- `comments` (most common)
- `findings`
- `issues`
- `reviews`
- `results`

Both list and dict outputs are supported.

### Default Behavior

When called without arguments, the runner reviews current workspace changes:

```bash
python .harness/tools/open_code_review_runner.py
# Equivalent to: ocr review --rule ... --format json
```

This makes it easy to run without specifying commit ranges.

### Exit Codes

The runner returns meaningful exit codes:
- `0`: Success (issues may exist)
- `1`: Failure (any error condition)
- `-1`: Timeout or unexpected error

---

## Usage Examples

### Daily Development

```bash
# Quick review of current changes
./scripts/run_open_code_review.sh
```

### Pre-Commit

```bash
# Review before committing
python .harness/tools/open_code_review_runner.py

# Check if CRITICAL issues exist
if grep -q '"CRITICAL": [^0]' .harness/outputs/open_code_review_summary.json; then
    echo "CRITICAL issues found, aborting commit"
    exit 1
fi
```

### CI/CD Integration

```yaml
# .github/workflows/ocr.yml
- name: Run OCR
  run: ./scripts/run_open_code_review.sh
  env:
    ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}

- name: Check Results
  run: |
    CRITICAL=$(jq -r '.by_severity.CRITICAL // 0' .harness/outputs/open_code_review_summary.json)
    if [ "$CRITICAL" -gt "0" ]; then
      echo "CRITICAL issues found"
      exit 1
    fi
```

---

## Reference

- [Open Code Review GitHub](https://github.com/alibaba-group/open-code-review)
- [Harness Documentation](../CLAUDE.md)
- [Rule File](../.harness/rules/open_code_review_rule.json)
