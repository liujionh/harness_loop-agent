# 如何获取和设置 Anthropic API 密钥

## 1. 获取 API 密钥

### 访问 Anthropic 控制台

1. 打开浏览器，访问：https://console.anthropic.com/

2. 登录或注册账号

3. 进入 API Keys 页面：
   - 左侧菜单点击 "API Keys"
   - 或直接访问：https://console.anthropic.com/settings/keys

4. 创建新的 API 密钥：
   - 点击 "Create Key"
   - 命名你的密钥（如 "Harness OCR"）
   - 选择权限（通常选 "All"）
   - 点击 "Create Key"

5. **复制密钥**：
   - 密钥格式：`sk-ant-api03-...`
   - **立即复制保存**（只显示一次！）

---

## 2. 设置 API 密钥

### 方式 A：临时设置（快速测试）

**PowerShell**：
```powershell
$env:ANTHROPIC_API_KEY="sk-ant-api03-你的密钥"
```

**测试**：
```powershell
python .harness/tools/open_code_review_runner.py
```

### 方式 B：系统环境变量（永久）

1. 按 `Win + X`，选择"系统"
2. 点击"高级系统设置"
3. 点击"环境变量"
4. 在"用户变量"中新建：
   - 变量名：`ANTHROPIC_API_KEY`
   - 变量值：你的密钥
5. 点击"确定"
6. **重启 PowerShell**

### 方式 C：项目 .env 文件（推荐）

1. 复制示例文件：
```powershell
cp .env.example .env
```

2. 编辑 `.env` 文件，填入你的密钥：
```env
ANTHROPIC_API_KEY=sk-ant-api03-你的密钥
```

3. **重要**：确保 `.env` 文件不会被提交到 Git
   - 已在 `.gitignore` 中（确认）

---

## 3. 验证设置

**检查密钥是否设置成功**：
```powershell
# 方式 A 或 B
echo $env:ANTHROPIC_API_KEY

# 方式 C
Get-Content .env | Select-String "API_KEY"
```

**测试 OCR**：
```powershell
python .harness/tools/open_code_review_runner.py
```

---

## 4. 常见问题

### Q: 密钥格式是什么？
A: `sk-ant-api03-` 开头的字符串

### Q: 密钥泄露了怎么办？
A: 
1. 立即在 Anthropic 控制台删除该密钥
2. 创建新的密钥
3. 更新环境变量

### Q: .env 文件会被提交吗？
A: 不会，已在 `.gitignore` 中忽略

### Q: 需要多少钱？
A: Anthropic 按使用量计费，新用户有免费额度

---

## 5. 快速参考

**获取密钥**：https://console.anthropic.com/settings/keys

**设置密钥**：
```powershell
# 临时
$env:ANTHROPIC_API_KEY="你的密钥"

# 永久（系统环境变量）
# 通过 GUI 设置

# 项目级
# 编辑 .env 文件
```

**测试**：
```powershell
python .harness/tools/open_code_review_runner.py
```

---

**需要帮助？**
- Anthropic 文档：https://docs.anthropic.com/
- API 参考：https://docs.anthropic.com/claude/reference/getting-started-with-the-api
