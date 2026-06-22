# Security Hardening Rules

> Security is the bottom line. The following rules are mechanically enforced and cannot be bypassed.

## OWASP Top 10 Checklist

### A01:2021 — Broken Access Control
- All API endpoints must have authentication checks (except public endpoints, must be explicitly marked `@public`)
- Role permission verification must execute before business logic
- Resource access must verify ownership (cannot only verify login status)
- Passing sensitive parameters in URL is prohibited (use POST body or Header)

### A02:2021 — Cryptographic Failures
- Passwords must use bcrypt (cost factor ≥ 12) or Argon2 hashing
- Using MD5/SHA1/SHA256 for password hashing is prohibited
- Sensitive data transmission must use TLS
- JWT keys must be ≥ 256 bits randomly generated
- Storing sensitive information in JWT payload is prohibited

### A03:2021 — Injection
- SQL queries must be parameterized, string concatenation prohibited
- Use ORM (like Prisma/TypeORM) instead of raw SQL
- User input must be validated via Zod schema
- HTML output must be automatically escaped (disable `v-html`, `dangerouslySetInnerHTML`)

### A04:2021 — Insecure Design
- Each interface must define maximum request body size (default 1MB)
- File upload must whitelist extensions + magic number validation
- Payment amounts must be recalculated server-side (do not trust client values)
- Batch operations must have upper limit (default 100 items)

### A05:2021 — Security Misconfiguration
- Exposing stack information in error responses (production environment) is prohibited
- Enabling directory listings is prohibited
- HTTP response headers must include: X-Content-Type-Options, X-Frame-Options, Content-Security-Policy
- Using default keys/passwords is prohibited

### A06:2021 — Vulnerable and Outdated Components
- All dependencies must use latest stable version (or explicit version locking)
- `npm audit` must have zero critical/high vulnerabilities
- Regularly check `npm outdated`, upgrade outdated components promptly
- New dependencies must evaluate maintenance status (recent commit time, issue response rate, npm downloads)
- Using archived/no longer maintained packages is prohibited

### A07:2021 — Identification and Authentication Failures
- Login failure should not indicate "username does not exist" vs "password incorrect" (uniformly return "invalid credentials")
- Password reset token validity ≤ 15 minutes
- 5 consecutive login failures lock for 15 minutes
- Session timeout: active 30 minutes, idle 15 minutes

### A08:2021 — Software and Data Integrity Failures
- Must run `npm audit` before npm install
- Using `--ignore-scripts` is prohibited
- CI/CD pipeline must have integrity verification

### A09:2021 — Security Logging and Monitoring Failures
- Login success/failure must be logged
- Permission changes must be logged
- Sensitive data access must be logged
- Logs must not contain: passwords, tokens, keys, credit card numbers

### A10:2021 — Server-Side Request Forgery (SSRF)
- External URL calls must have whitelist validation
- Users directly specifying internal addresses (127.0.0.1, 10.x, 172.16-31.x, 192.168.x) is prohibited
- HTTP clients must set timeout (default 3 seconds)

## Log Sanitization Rules

**Absolutely Prohibited from Appearing in Logs**:
```
password, passwd, pwd
token, access_token, refresh_token, api_key, apikey
secret, private_key, credentials
credit_card, card_number, cvv, ssn
```

**Sanitization Function**:
```typescript
function maskSensitive(value: string): string {
  if (value.length <= 4) return '****';
  return value.slice(0, 2) + '****' + value.slice(-2);
}

// Automatically sanitize log objects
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

## Dependency Security

- `npm audit` must have zero critical/high vulnerabilities to merge
- Installing known vulnerable package versions is prohibited
- New dependencies must be explained in commit message
- Lock files (package-lock.json) must be committed to version control

## Environment Variable Security

- All keys injected via environment variables, hardcoding prohibited
- `.env` files must be in `.gitignore`
- Verify required environment variables exist at startup
- Provide `.env.example` template (without actual values)
