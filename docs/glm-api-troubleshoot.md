# GLM API 配置指南

## 问题原因

OCR CLI 无法识别 GLM API 环境变量，需要额外配置。

## 解决方案

### 方式 1：使用 OCR 配置文件（推荐）

创建 `~/.opencodereview/config.json`：

```json
{
  "llmUrl": "https://open.bigmodel.cn/api/anthropic",
  "llmToken": "dac20ad456b94117ba3af842d653b175.qTpGSeNQTnb2oG1g",
  "llmModel": "claude-opus-4-7"
}
```

**创建步骤**：
```powershell
# 1. 创建目录
mkdir ~/.opencodereview

# 2. 创建配置文件
echo '{"llmUrl":"https://open.bigmodel.cn/api/anthropic","llmToken":"dac20ad456b94117ba3af842d653b175.qTpGSeNQTnb2oG1g","llmModel":"claude-opus-4-7"}' > ~/.opencodereview/config.json
```

### 方式 2：使用 OCR 配置命令

```powershell
# 配置 LLM 端点
ocr config llmUrl https://open.bigmodel.cn/api/anthropic

# 配置 Token
ocr config llmToken dac20ad456b94117ba3af842d653b175.qTpGSeNQTnb2oG1g

# 配置模型
ocr config llmModel claude-opus-4-7
```

### 方式 3：使用环境变量（推荐简单方式）

创建 `set-env.bat` 文件：

```powershell
@echo off
set ANTHROPIC_BASE_URL=https://open.bigmodel.cn/api/anthropic
set ANTHROPIC_AUTH_TOKEN=dac20ad456b94117ba3af842d653b175.qTpGSeNQTnb2oG1g
set ANTHROPIC_API_KEY=dac20ad456b94117ba3af842d653b175.qTpGSeNQTnb2oG1g
set ANTHROPIC_MODEL=claude-opus-4-7

echo "Environment variables set"
echo "Run: python .harness/tools/open_code_review_runner.py"
```

使用：
```powershell
.\set-env.bat
python .harness/tools/open_code_review_runner.py
```

## 验证

运行后应该看到：
```
[CHECK] Checking OCR CLI...
[OK] OCR CLI found
...
[OK] Parsed X issues
[OK] Summary: ...
```

## GLM API 配置说明

**环境变量优先级**：
1. OCR 配置文件 (`~/.opencodereview/config.json`)
2. 环境变量
3. 默认值

**推荐使用**：配置文件（更稳定，不易丢失）

## 测试

配置完成后，测试命令：
```powershell
# 查看配置
ocr config list

# 运行 OCR
python .harness/tools/open_code_review_runner.py
```
