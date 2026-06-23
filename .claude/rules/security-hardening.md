# 安全加固规则

> 安全是底线。以下规则为机械化强制执行,不可绕过。

## OWASP Top 10 清单

### A01:2021 — 失效的访问控制
- 所有 API 端点必须有认证校验(公开端点除外,且必须显式标记 `@public`)
- 角色权限校验必须在业务逻辑之前执行
- 资源访问必须校验所有权(不能仅校验登录状态)
- 禁止在 URL 中传递敏感参数(改用 POST body 或 Header)

### A02:2021 — 加密失败
- 密码必须使用 bcrypt(cost factor ≥ 12)或 Argon2 哈希
- 禁止使用 MD5/SHA1/SHA256 进行密码哈希
- 敏感数据传输必须使用 TLS
- JWT 密钥必须为 ≥ 256 位的随机生成值
- 禁止在 JWT payload 中存储敏感信息

### A03:2021 — 注入
- SQL 查询必须参数化,禁止字符串拼接
- 使用 ORM(如 Prisma/TypeORM)替代原生 SQL
- 用户输入必须通过 Zod schema 校验
- HTML 输出必须自动转义(禁用 `v-html`、`dangerouslySetInnerHTML`)

### A04:2021 — 不安全的设计
- 每个接口必须定义最大请求体大小(默认 1MB)
- 文件上传必须白名单校验扩展名 + 魔数(magic number)校验
- 支付金额必须在服务端重新计算(不得信任客户端的值)
- 批量操作必须有上限(默认 100 项)

### A05:2021 — 安全配置错误
- 禁止在错误响应中暴露堆栈信息(生产环境)
- 禁止开启目录列表
- HTTP 响应头必须包含:X-Content-Type-Options、X-Frame-Options、Content-Security-Policy
- 禁止使用默认密钥/密码

### A06:2021 — 易受攻击和过时的组件
- 所有依赖必须使用最新稳定版本(或显式版本锁定)
- `npm audit` 必须零 critical/high 漏洞
- 定期检查 `npm outdated`,及时升级过时组件
- 新增依赖必须评估维护状态(近期提交时间、issue 响应率、npm 下载量)
- 禁止使用已归档/不再维护的包

### A07:2021 — 身份识别和认证失败
- 登录失败不应区分"用户名不存在"与"密码错误"(统一返回"凭证无效")
- 密码重置令牌有效期 ≤ 15 分钟
- 连续 5 次登录失败锁定 15 分钟
- 会话超时:活跃 30 分钟,空闲 15 分钟

### A08:2021 — 软件和数据完整性失败
- npm install 之前必须运行 `npm audit`
- 禁止使用 `--ignore-scripts`
- CI/CD 流水线必须有完整性校验

### A09:2021 — 安全日志和监控失败
- 登录成功/失败必须记录日志
- 权限变更必须记录日志
- 敏感数据访问必须记录日志
- 日志中不得包含:密码、令牌、密钥、信用卡号

### A10:2021 — 服务器端请求伪造(SSRF)
- 外部 URL 调用必须有白名单校验
- 禁止用户直接指定内网地址(127.0.0.1、10.x、172.16-31.x、192.168.x)
- HTTP 客户端必须设置超时(默认 3 秒)

## 日志脱敏规则

**绝对禁止出现在日志中**:
```
password, passwd, pwd
token, access_token, refresh_token, api_key, apikey
secret, private_key, credentials
credit_card, card_number, cvv, ssn
```

**脱敏函数**:
```typescript
function maskSensitive(value: string): string {
  if (value.length <= 4) return '****';
  return value.slice(0, 2) + '****' + value.slice(-2);
}

// 自动脱敏日志对象
function sanitizeLog(obj: Record<string, unknown>): Record<string, unknown> {
  const sensitiveKeys = ['password', 'passwd', 'pwd', 'token', 'access_token', 'refresh_token', 'secret', 'api_key', 'apikey', 'private_key', 'credit_card', 'card_number', 'cvv', 'ssn'];
  return Object.fromEntries(
    Object.entries(obj).map(([k, v]) => [
      k,
      sensitiveKeys.some(s => {
        const regex = new RegExp('(?<![a-z])' + s.replace(/_/g, '[_-]') + '(?![a-z])', 'i');
        return regex.test(k);
      }) ? '****' : v,
    ])
  );
}
```

## 依赖安全

- `npm audit` 必须零 critical/high 漏洞才可合并
- 禁止安装已知存在漏洞的包版本
- 新增依赖必须在 commit message 中说明
- 锁文件(package-lock.json)必须提交到版本控制

## 环境变量安全

- 所有密钥通过环境变量注入,禁止硬编码
- `.env` 文件必须加入 `.gitignore`
- 启动时校验必需的环境变量是否存在
- 提供 `.env.example` 模板(不含实际值)
