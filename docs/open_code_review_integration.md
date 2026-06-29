# Open Code Review 集成文档

> 本文档说明如何在 Harness 项目中使用阿里 Open Code Review (OCR) 工具。

---

## 概述

Open Code Review 是阿里内部经过大规模验证的 AI 代码评审工具：

- **月活用户**: 2 万
- **评审任务**: 370 万次
- **定位准确率**: 97%
- **误报拦截率**: 52.63%

### 集成方式

本项目采用**工具适配层**方式集成 OCR：
- ✅ 不修改 Harness 核心流程
- ✅ 独立工具，可随时运行
- ✅ 统一输出格式
- ✅ 易于调试和回滚

---

## 安装

### 1. 安装 OCR CLI

```bash
npm install -g @alibaba-group/open-code-review
```

### 2. 验证安装

```bash
ocr --version
```

### 3. 配置端点

```bash
# 配置 LLM 提供商
ocr config provider anthropic

# 配置模型
ocr config model claude-opus-4-7

# 设置 API 密钥
export ANTHROPIC_API_KEY="your-api-key"
```

---

## 配置

### 规则文件

OCR 规则配置位于 `.harness/rules/open_code_review_rule.json`。

#### 规则覆盖领域

1. **Python 代码异常处理**
   - 禁止裸 except
   - 要求具体异常类型
   - 要求异常日志记录
   - 资源清理检查

2. **日志和 evidence 保存**
   - 禁止 print()，要求 logging 模块
   - 关键操作日志检查
   - 异常堆栈记录
   - 敏感信息脱敏

3. **配置文件字段完整性**
   - 必需字段检查
   - 类型检查
   - 数值范围检查
   - 格式验证

4. **Markdown 协议清晰度**
   - 标题层级检查
   - 代码块语言标识
   - 列表格式统一
   - 链接格式正确

#### 自定义规则

你可以编辑 `.harness/rules/open_code_review_rule.json` 添加自定义规则：

```json
{
  "rules": [
    {
      "path": "src/**/*.py",
      "rule": "你的自定义规则描述"
    }
  ]
}
```

---

## 运行

### 方式 1: 一键运行 (推荐)

```bash
./scripts/run_open_code_review.sh
```

### 方式 2: 直接调用 Runner

```bash
python .harness/tools/open_code_review_runner.py \
    --from main \
    --to HEAD \
    --rule .harness/rules/open_code_review_rule.json
```

### 方式 3: 自定义参数

```bash
# 只检查特定分支
./scripts/run_open_code_review.sh --from feature-branch --to main

# 使用自定义规则文件
./scripts/run_open_code_review.sh --rule .harness/rules/custom_rules.json
```

---

## 输出文件

### 1. open_code_review_result.json

原始输出，包含完整的 OCR 运行信息：

```json
{
  "timestamp": "2026-06-29T12:00:00Z",
  "command": "ocr review --from main --to HEAD ...",
  "returncode": 0,
  "duration": 15.3,
  "stdout": "{OCR JSON 输出}",
  "stderr": ""
}
```

**字段说明**:
- `timestamp`: 运行时间
- `command`: 实际执行的命令
- `returncode`: 退出码 (0 = 成功)
- `duration`: 运行时长 (秒)
- `stdout`: OCR 的标准输出 (JSON 格式)
- `stderr`: OCR 的错误输出

### 2. open_code_review_summary.json

标准摘要，便于快速查看：

```json
{
  "timestamp": "2026-06-29T12:00:00Z",
  "total_issues": 5,
  "by_severity": {
    "HIGH": 2,
    "MEDIUM": 2,
    "LOW": 1
  },
  "files_with_issues": [
    "src/main.py",
    ".harness/config/harness.json"
  ],
  "rules_triggered": [
    "Python 代码异常处理检查",
    "配置文件字段完整性检查"
  ],
  "has_critical": true
}
```

**字段说明**:
- `total_issues`: 发现的问题总数
- `by_severity`: 按严重级别分组统计
- `files_with_issues`: 有问题的文件列表
- `rules_triggered`: 触发的规则列表
- `has_critical`: 是否存在 HIGH 级别问题

---

## 输出示例

### 成功运行

```bash
$ ./scripts/run_open_code_review.sh

🔍 Open Code Review Runner
==========================

✅ OCR CLI found
✅ Python found: python

Running OCR Runner...
====================

🔍 Running: ocr review --from main --to HEAD --rule .harness/rules/open_code_review_rule.json --format json

✅ Raw output saved to: .harness/outputs/open_code_review_result.json

📊 Parsing OCR output...
✅ Summary saved to: .harness/outputs/open_code_review_summary.json
   Total issues: 3
   HIGH: 1, MEDIUM: 1, LOW: 1

==================================================
✅ Open Code Review completed successfully
==================================================

📊 Summary:
-----------
{
  "total_issues": 3,
  "by_severity": {
    "HIGH": 1,
    "MEDIUM": 1,
    "LOW": 1
  },
  ...
}

⚠️ Found 1 HIGH severity issue(s)

Full output:
------------
  Result: .harness/outputs/open_code_review_result.json
  Summary: .harness/outputs/open_code_review_summary.json
```

### OCR CLI 未安装

```bash
$ ./scripts/run_open_code_review.sh

🔍 Open Code Review Runner
==========================

❌ OCR CLI not found!

Install with:
  npm install -g @alibaba-group/open-code-review

After installation, configure:
  ocr config provider <provider>
  ocr config model <model>
```

---

## 故障排查

### 问题 1: OCR CLI 未找到

**症状**: `❌ OCR CLI not found`

**解决**:
```bash
npm install -g @alibaba-group/open-code-review
```

### 问题 2: API 密钥未配置

**症状**: OCR 返回认证错误

**解决**:
```bash
export ANTHROPIC_API_KEY="your-api-key"
# 或添加到 ~/.bashrc 或 ~/.zshrc
```

### 问题 3: 规则文件不存在

**症状**: `⚠️ Rule file not found`

**解决**:
- 检查路径是否正确
- OCR 将使用内置规则
- 或创建规则文件: `.harness/rules/open_code_review_rule.json`

### 问题 4: Git 仓库未初始化

**症状**: OCR 无法比较代码差异

**解决**:
```bash
git init
git add .
git commit -m "Initial commit"
```

### 问题 5: JSON 解析失败

**症状**: `⚠️ Failed to parse OCR JSON output`

**解决**:
- 检查 `open_code_review_result.json` 中的 stderr
- 可能是 OCR CLI 版本不兼容
- 或 OCR 输出格式不是标准 JSON

---

## 集成到 CI/CD

### GitHub Actions

```yaml
# .github/workflows/ocr.yml
name: Open Code Review

on:
  pull_request:
    branches: [main]

jobs:
  ocr:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Install OCR CLI
        run: npm install -g @alibaba-group/open-code-review

      - name: Configure OCR
        run: |
          ocr config provider anthropic
          ocr config model claude-opus-4-7

      - name: Run OCR
        run: ./scripts/run_open_code_review.sh
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}

      - name: Upload Results
        uses: actions/upload-artifact@v3
        with:
          name: ocr-results
          path: .harness/outputs/
```

---

## 规则详解

### Python 异常处理

**检查项**:
- 禁止裸 `except:`
- 禁止过于宽泛的 `except Exception:`
- 要求异常日志记录
- 要求资源清理 (with 语句)
- 要求网络调用超时

**示例**:
```python
# ❌ 错误
try:
    data = requests.get(url)
except:
    pass

# ✅ 正确
try:
    data = requests.get(url, timeout=3)
except requests.Timeout:
    logger.error(f"Request timeout: {url}")
    raise
except requests.RequestException as e:
    logger.error(f"Request failed: {url}", exc_info=True)
    raise
```

### 日志和 Evidence

**检查项**:
- 禁止 `print()`，要求 `logging`
- 关键操作日志检查
- 异常堆栈记录
- 敏感信息脱敏

**示例**:
```python
# ❌ 错误
print("Processing data...")
except Exception as e:
    print(f"Error: {e}")

# ✅ 正确
logger.info("Processing data...")
except Exception as e:
    logger.error("Processing failed", exc_info=True)
```

### 配置文件完整性

**检查项**:
- 必需字段存在性
- 字段类型正确性
- 数值范围合理性
- 格式规范性

**字段清单**:
- `version`: 语义化版本号
- `project.*`: 项目信息
- `agents.timeout_seconds.*`: 超时配置 (30-3600)
- `quality_gates.min_coverage`: 覆盖率 (0-100)

### Markdown 清晰度

**检查项**:
- 标题层级正确
- 代码块语言标识
- 列表格式统一
- 链接格式正确

**格式要求**:
- 使用 `#` 标题格式
- 代码块指定语言: \```python
- 列表使用统一格式 (`-` 或 `1.`)
- 链接使用 `[text](url)` 格式

---

## 高级用法

### 1. 仅检查特定文件

```bash
# 使用 Git 路径规范
./scripts/run_open_code_review.sh --from main --to HEAD -- .harness/config/
```

### 2. 忽略特定文件

创建 `.ocrignore`:
```
*.min.js
node_modules/
dist/
.harness/outputs/
```

### 3. 自定义输出格式

```bash
python .harness/tools/open_code_review_runner.py --format json --output-dir custom_output/
```

---

## 后续扩展

### 深度集成 (可选)

如果需要将 OCR 集成到 Harness 流水线，可以：

1. 修改 `harness-autopilot.md` 阶段 B.4
2. 添加配置到 `harness.json`
3. 使 OCR 成为评审阶段的默认工具

### CI/CD 门禁

可以将 OCR 设置为 PR 门禁：
- HIGH 级别问题阻塞合并
- 自动评论 PR
- 生成评审报告

---

## 参考

- [Open Code Review GitHub](https://github.com/alibaba-group/open-code-review)
- [Harness 文档](../CLAUDE.md)
- [规则配置](../.harness/rules/open_code_review_rule.json)
