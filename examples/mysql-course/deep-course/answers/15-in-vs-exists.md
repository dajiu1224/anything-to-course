# 答案文件: Module 1 课时 05 — IN vs EXISTS

| 字段 | 值 |
|------|-----|
| module | M1 |
| lesson | L5 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 15-in-vs-exists-answers.json |


---

## Learner Attempt 答案

1. **IN 和 EXISTS 执行流程区别**：
   - IN：子查询先执行，获取结果集，然后主查询使用 IN 条件
   - EXISTS：主查询先执行，对每一行检查子查询是否存在匹配

2. **IN 更快的场景**：
   - 子查询结果集很小（几十行）
   - 主查询很大，但 IN 列有索引

3. **EXISTS 更快的场景**：
   - 主查询结果集很小
   - 被驱动表有索引

4. **子查询性能差的原因**：
   - 子查询结果集很大
   - 每次主查询行都要执行子查询
   - 缺少索引

---

## Completion Task 答案
| 场景 | 推荐方案 | 原因 |
|------|----------|------|
| 子查询结果集小（< 100 行） | **IN** | 子查询结果集小，IN 实现高效 |
| 主查询结果集小（< 1000 行） | **EXISTS** | 主查询驱动，数据量可控 |
| 两表都很大（> 10 万行） | **EXISTS** | IN 可能因结果集过大导致内存问题 |
| 子查询可能返回 NULL | **EXISTS** | NULL 不会影响 EXISTS 的判断 |

---

## Independent Task 答案

### 查询分析

**查询 1（IN）**：
```sql
SELECT * FROM users 
WHERE status = 1 
  AND id IN (
    SELECT user_id FROM orders 
    WHERE created_at >= '2024-01-01'
  );
```

**执行流程**：
1. 执行子查询：`SELECT user_id FROM orders WHERE created_at >= '2024-01-01'`
2. 获取所有 2024 年有订单的 user_id（假设 50000 个）
3. 主查询：`SELECT * FROM users WHERE status = 1 AND id IN (50000 个 id)`

**问题**：
- 子查询返回 50000 行，结果集较大
- IN 的实现可能需要临时存储

**查询 2（EXISTS）**：
```sql
SELECT * FROM users 
WHERE status = 1 
  AND EXISTS (
    SELECT 1 FROM orders 
    WHERE user_id = users.id 
      AND created_at >= '2024-01-01'
  );
```

**执行流程**：
1. 主查询：`SELECT * FROM users WHERE status = 1`（假设 10000 行）
2. 对每行，执行：`SELECT 1 FROM orders WHERE user_id = ? AND created_at >= '2024-01-01'`
3. 使用 `idx_user` 索引查找

**结论**：**EXISTS 更优**，因为：
- 主查询只有 10000 行（status = 1 过滤）
- 每行通过索引查找 orders，效率高
- 子查询结果集不确定，EXISTS 更稳定

### 进一步优化

**方案 1：添加索引**
```sql
-- 优化 orders 查询
ALTER TABLE orders ADD INDEX idx_user_created (user_id, created_at);
```

**方案 2：改写为 JOIN**
```sql
SELECT DISTINCT u.* 
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE u.status = 1 AND o.created_at >= '2024-01-01';
```

**方案 3：使用 SEMI-JOIN Hint**
```sql
SELECT /*+ SEMIJOIN(u) */ * FROM users u
WHERE status = 1 
  AND id IN (
    SELECT user_id FROM orders 
    WHERE created_at >= '2024-01-01'
  );
```

---

## Retry 答案

### 查询问题

1. **IN 子查询返回 50000 行**，结果集较大
2. **可能内存不足**：临时存储 50000 个 id
3. **统计信息过时**：优化器可能选择错误的执行计划

### 优化方案

**方案 1：改用 EXISTS**
```sql
SELECT * FROM users 
WHERE EXISTS (
  SELECT 1 FROM orders 
  WHERE user_id = users.id 
    AND created_at >= '2024-01-01'
);
```

**方案 2：分批处理**
```sql
-- 按 user_id 范围分批
SELECT * FROM users 
WHERE id IN (
  SELECT user_id FROM orders 
  WHERE created_at >= '2024-01-01' 
    AND user_id BETWEEN 1 AND 100000
);
```

**方案 3：使用 JOIN**
```sql
SELECT DISTINCT u.* 
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE o.created_at >= '2024-01-01';
```

---

## Exit Ticket 答案

1. IN：子查询先执行；EXISTS：主查询先执行
2. NULL 不匹配，导致结果不完整
3. 相关子查询使用 `user_id = users.id` 的索引

---

## 自解释参考答案

1. **IN 和 EXISTS 执行顺序区别**：
   - IN：子查询先执行，获取结果集，然后主查询使用 IN 条件
   - EXISTS：主查询先执行，对每一行检查子查询是否存在匹配

2. **NULL 值对 IN 的影响**：
   - `id = NULL` 返回 UNKNOWN
   - IN 条件可能不匹配预期

3. **EXISTS 可以利用索引**：
   - EXISTS 的子查询是相关子查询
   - 可以使用 `user_id = users.id` 的索引

4. **什么时候 IN 更快**：
   - 子查询结果集很小（几十行）
   - 主查询很大，但 IN 列有索引