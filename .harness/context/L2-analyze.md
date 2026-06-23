# L2 需求分析阶段上下文

> Phase 1 专用:进入需求分析时加载本文件。

## 需求分解指南

### Feature 粒度标准

每个 feature 应满足:
- **可独立验证**:仅靠运行测试即可验证
- **2-5 个 test_steps**:过多 → 拆分,过少 → 合并
- **单一职责**:一个 feature 只做一件事
- **边界清晰**:与其他 feature 无模糊重叠

### 粒度参考示例

| 过粗(需拆分) | 合适 | 过细(需合并) |
|------------------------|-----------|----------------------|
| 用户管理功能 | 用户注册端点 | 创建 users 表 |
| CRUD 端点 | 获取单个用户端点 | 添加 email 字段 |
| 认证系统 | JWT token 生成 | 密码哈希函数 |

### test_steps 编写标准

每个 test_step 必须:
1. 描述具体输入和预期输出
2. 可机械化验证(有明确的预期结果)
3. 覆盖正常路径和至少一条异常路径

**好的 test_step**:
```
"POST /api/users valid data (name+email+password) returns 201 and user ID"
"POST /api/users missing email field returns 400 and error message"
```

**差的 test_step**:
```
"Registration function works normally" — 太模糊,无法机械化验证
"API returns correct" — "correct" 是什么意思?
```

### 依赖分析

- `depends_on` 只包含硬依赖(必须先完成)
- 软依赖(可选增强)不写入 depends_on
- 避免循环依赖
- 尽量保持依赖图线性(F001→F002→F003)

### 需求规格模板(spec.md)

```markdown
# 需求规格说明

## Feature 描述
用一段话描述需要实现的内容。

## 验收标准
- [ ] 标准 1
- [ ] 标准 2

## 影响范围
- 涉及模块:xxx
- 涉及文件:xxx

## 硬约束
- [引用 coding-invariants.md 中相关约束]

## 开放决策(允许 Agent 自由发挥)
- [列出可灵活处理的部分]
```

### 自检清单

需求分析完成后,初始化器自检:
1. 每个 feature 的 test_steps 是否真正可验证?
2. 依赖是否合理(无环、无遗漏)?
3. 是否有遗漏的边界情况?
4. spec.md 验收标准是否清晰无歧义?
5. 硬约束是否已明确列出?
