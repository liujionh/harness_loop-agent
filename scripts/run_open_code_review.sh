#!/bin/bash
# Open Code Review 一键运行脚本

# 不要 set -e - 我们要手动处理错误
# 确保无论 runner 成功或失败，都打印 summary

echo "🔍 Open Code Review Runner"
echo "=========================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 1. 检查 Git
if ! command -v git &> /dev/null; then
    echo -e "${RED}❌ Git not found${NC}"
    echo "   Install Git: https://git-scm.com/"
    exit 1
fi

# 2. 检查 Python
if ! command -v python &> /dev/null && ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python not found${NC}"
    exit 1
fi

PYTHON_CMD="python"
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
fi

echo -e "${GREEN}✅ Git found${NC}"
echo -e "${GREEN}✅ Python found: $PYTHON_CMD${NC}"
echo ""

# 3. 检查 OCR CLI
if ! command -v ocr &> /dev/null; then
    echo -e "${YELLOW}⚠️ OCR CLI not found${NC}"
    echo ""
    echo "Install with:"
    echo "  npm install -g @alibaba-group/open-code-review"
    echo ""
    echo "After installation, configure:"
    echo "  ocr config provider <provider>"
    echo "  ocr config model <model>"
    echo ""
    echo "Runner will attempt to run and generate summary anyway..."
fi

echo ""
echo "Running OCR Runner..."
echo "===================="
echo ""

# 4. 运行 Runner
$PYTHON_CMD .harness/tools/open_code_review_runner.py "$@"
RUNNER_EXIT_CODE=$?

echo ""

# 5. 打印 Summary（始终）
if [ -f ".harness/outputs/open_code_review_summary.json" ]; then
    echo "📊 Summary:"
    echo "----------"
    cat .harness/outputs/open_code_review_summary.json
    echo ""

    # 检查是否有 CRITICAL 问题
    if command -v jq &> /dev/null; then
        CRITICAL_COUNT=$(jq -r '.by_severity.CRITICAL // 0' .harness/outputs/open_code_review_summary.json 2>/dev/null || echo "0")
        if [ "$CRITICAL_COUNT" -gt "0" ]; then
            echo -e "${RED}⚠️ Found $CRITICAL_COUNT CRITICAL issue(s)${NC}"
        fi
    fi
else
    echo -e "${YELLOW}⚠️ Summary file not found${NC}"
fi

# 6. 输出文件位置
echo ""
echo "Output files:"
echo "-------------"
echo "  Result: .harness/outputs/open_code_review_result.json"
echo "  Summary: .harness/outputs/open_code_review_summary.json"
echo ""

# 7. 返回 runner 的退出码
exit $RUNNER_EXIT_CODE
