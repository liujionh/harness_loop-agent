#!/bin/bash
# Open Code Review 一键运行脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "🔍 Open Code Review Runner"
echo "=========================="
echo ""

# 检查 OCR CLI
if ! command -v ocr &> /dev/null; then
    echo -e "${RED}❌ OCR CLI not found${NC}"
    echo ""
    echo "Install with:"
    echo "  npm install -g @alibaba-group/open-code-review"
    echo ""
    echo "After installation, configure:"
    echo "  ocr config provider <provider>"
    echo "  ocr config model <model>"
    exit 1
fi

echo -e "${GREEN}✅ OCR CLI found${NC}"
echo ""

# 检查 Python
if ! command -v python &> /dev/null && ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python not found${NC}"
    exit 1
fi

PYTHON_CMD="python"
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
fi

echo -e "${GREEN}✅ Python found: $PYTHON_CMD${NC}"
echo ""

# 检查 Git 仓库
if ! git rev-parse --git-head > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️ Not in a Git repository${NC}"
    echo "   Some OCR features may not work correctly"
fi

# 运行 Runner
echo ""
echo "Running OCR Runner..."
echo "===================="
echo ""

$PYTHON_CMD .harness/tools/open_code_review_runner.py "$@"

# 显示摘要
echo ""
echo "📊 Summary:"
echo "-----------"
if [ -f ".harness/outputs/open_code_review_summary.json" ]; then
    cat .harness/outputs/open_code_review_summary.json
    echo ""
else
    echo -e "${YELLOW}⚠️ Summary file not found${NC}"
fi

# 检查是否有 CRITICAL 问题
if [ -f ".harness/outputs/open_code_review_summary.json" ]; then
    HIGH_COUNT=$(grep -o '"HIGH": [0-9]*' .harness/outputs/open_code_review_summary.json | grep -o '[0-9]*' || echo "0")
    if [ "$HIGH_COUNT" -gt "0" ]; then
        echo ""
        echo -e "${RED}⚠️ Found $HIGH_COUNT HIGH severity issue(s)${NC}"
    else
        echo ""
        echo -e "${GREEN}✅ No HIGH severity issues found${NC}"
    fi
fi

echo ""
echo "Full output:"
echo "------------"
echo "  Result: .harness/outputs/open_code_review_result.json"
echo "  Summary: .harness/outputs/open_code_review_summary.json"
echo ""
