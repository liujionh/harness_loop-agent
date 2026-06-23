# 编码铁律

> 以下约束是机械化强制执行的硬规则 —— 无法机械化强制的约束会导致 Agent 逐渐偏离。

## 类型约束
- 价格字段必须使用 `number` 类型,单位为分(整数),价格计算禁止使用浮点数。ORM 层可接受来自数据库的 numeric 值,但 Service 层必须确保转换为整数分
- 时间字段统一使用 ISO 8601 字符串格式(`YYYY-MM-DDTHH:mm:ss.sssZ`)
- ID 字段统一使用 `string` 类型。若 ORM/数据库生成数字 ID,Repository 层负责转换为 string
- 布尔字段在应用层使用 `boolean` 类型。ORM/数据库层可使用 0/1 映射,但 Repository 层必须转换为 boolean

## 接口约束
- 所有 API 响应使用统一封装格式:`{ success: boolean, data: T | null, error: string | null, meta?: { total, page, limit } }`
- 分页接口必须包含 `{ total, page, limit }` 元数据
- 外部服务调用必须设置超时(默认 3 秒)和兜底机制
- 错误响应必须包含机器可读的错误码和人类可读的错误消息

## 安全约束
- 禁止记录敏感字段(password、token、key、secret)的日志
- 禁止在源代码中硬编码密钥、密码或令牌
- 所有用户输入必须经过校验(使用 zod/joi 等校验库)
- SQL 查询必须参数化(禁止字符串拼接)

## 测试约束
- 每个 test_step 都必须有对应的测试用例
- 测试覆盖率 ≥ 80%
- 禁止空断言(`expect(true).toBe(true)` 等无意义断言)
- 测试必须验证具体行为,而非实现细节
- 遵循"变更驱动测试":测试被改动的接口

## 架构约束
- Controller 层只做参数校验并调用 Service,不包含业务逻辑
- Service 层处理业务逻辑,通过 Repository 访问数据
- 跨层调用必须通过接口,不得直接依赖实现类
- 禁止在层之间传递原始数据库对象(必须转换为 DTO)

## 代码风格约束
- 函数体不超过 50 行
- 文件不超过 800 行
- 嵌套不超过 4 层(使用提前 return 来降低)
- 禁止使用 console.log(改用结构化日志)
- 优先使用 const,禁止不必要的 let,禁止 var
