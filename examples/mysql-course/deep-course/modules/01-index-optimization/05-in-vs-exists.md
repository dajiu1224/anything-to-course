# Module 1: 索引优化实战 - 课时 05

## Hook: IN vs EXISTS 的陷阱

你有两个表：

```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  status TINYINT
);

CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  amount DECIMAL(10,2),
  INDEX idx_user (user_id)
);
```

查询需求：查找有订单的用户

**方案 1（IN）**：
```sql
SELECT * FROM users WHERE id IN (SELECT user_id FROM orders);
```

**方案 2（EXISTS）**：
```sql
SELECT * FROM users WHERE EXISTS (SELECT 1 FROM orders WHERE user_id = users.id);
```

**在继续前，写下你的分析**：
1. 哪个方案更快？
2. 为什么？
3. 有没有例外情况？

---

## Learner Attempt: IN vs EXISTS 性能对比

**问题**：
1. IN 和 EXISTS 的执行流程有什么区别？
2. 什么时候 IN 更快？
3. 什么时候 EXISTS 更快？
4. 为什么子查询可能性能差？

---

## Principle: IN vs EXISTS 深度对比

### IN 的执行流程

**子查询先执行**：
```sql
-- Step 1: 执行子查询，获取所有 user_id
SELECT user_id FROM orders;  -- 返回 [1, 2, 3, ..., 10000]

-- Step 2: 主查询使用 IN 条件
SELECT * FROM users WHERE id IN (1, 2, 3, ..., 10000);
```

**执行计划**：
```
id | select_type | table | type
1  | PRIMARY     | users | ALL
2  | SUBQUERY    | orders | index
```

**优化后（MySQL 8.0.22+）**：
- MySQL 会自动将 IN 转换为 SEMI-JOIN
- 性能接近 EXISTS

### EXISTS 的执行流程

**主查询驱动**：
```sql
-- 对 users 表的每一行，检查是否存在匹配的订单
SELECT * FROM users u
WHERE EXISTS (
  SELECT 1 FROM orders o WHERE o.user_id = u.id
);
```

**执行计划**：
```
id | select_type | table | type
1  | PRIMARY     | users | ALL
1  | SUBQUERY    | orders | ref (使用 idx_user)
```

### 执行流程对比

| 方面 | IN | EXISTS |
|------|----|--------|
| 执行顺序 | 子查询先执行 | 主查询先执行 |
| 驱动表 | 子查询表 | 主查询表 |
| 适用场景 | 子查询结果集小 | 主查询结果集小 |
| 索引利用 | 依赖优化器 | 明确利用索引 |

---

## Worked Example: IN vs EXISTS 性能对比

### 场景 1: 子查询结果集小

**数据量**：
- users: 10000 行
- orders: 50000 行（user_id 分布均匀）

```sql
-- 方案 1: IN
SELECT * FROM users WHERE id IN (SELECT user_id FROM orders WHERE amount > 1000);

-- 方案 2: EXISTS
SELECT * FROM users WHERE EXISTS (
  SELECT 1 FROM orders WHERE user_id = users.id AND amount > 1000
);
```

**分析**：
- 子查询返回约 1000 个 user_id（50000 × 20%）
- IN：子查询 1000 行 → 主查询使用 IN（或 SEMI-JOIN）
- EXISTS：主查询 10000 行 → 每行查 orders（使用索引）

**性能**：**IN 略快**，因为子查询结果集小，IN 的实现更高效

### 场景 2: 主查询结果集小

**数据量**：
- users: 100 行（status = 1）
- orders: 1000000 行

```sql
-- 方案 1: IN
SELECT * FROM users WHERE status = 1 AND id IN (SELECT user_id FROM orders);

-- 方案 2: EXISTS
SELECT * FROM users WHERE status = 1 AND EXISTS (
  SELECT 1 FROM orders WHERE user_id = users.id
);
```

**分析**：
- 主查询先过滤，只有 100 行
- IN：100 行 → 检查 IN（100 次索引查找）
- EXISTS：100 行 → 每行查 orders（100 次索引查找）

**性能**：**两者相当**

### 场景 3: 大表对大表

**数据量**：
- users: 100000 行
- orders: 1000000 行

```sql
-- 方案 1: IN
SELECT * FROM users WHERE id IN (SELECT user_id FROM orders);

-- 方案 2: EXISTS
SELECT * FROM users WHERE EXISTS (
  SELECT 1 FROM orders WHERE user_id = users.id
);
```

**分析**：
- IN：子查询 100 万行 → 主查询 10 万行
- EXISTS：主查询 10 万行 → 每行查 orders（10 万次索引查找）

**性能**：**EXISTS 更稳定**，IN 可能因结果集过大导致内存问题

---

## Contrast: NULL 值的影响

### 场景：子查询包含 NULL

```sql
-- 子查询返回 [1, 2, NULL, 3]
SELECT * FROM users WHERE id IN (1, 2, NULL, 3);
```

**问题**：`id IN (...)` 对 NULL 的处理
- `id = NULL` 的结果是 `UNKNOWN`（不是 TRUE/FALSE）
- 所以 `id IN (1, 2, NULL, 3)` 相当于 `id = 1 OR id = 2 OR id = NULL OR id = 3`
- 结果只返回 id = 1, 2, 3（NULL 不匹配）

**EXISTS 不受 NULL 影响**：
```sql
SELECT * FROM users WHERE EXISTS (
  SELECT 1 FROM orders WHERE user_id = users.id
);
-- NULL 不会影响 EXISTS 的判断
```

### 优化方案

```sql
-- IN 方案：排除 NULL
SELECT * FROM users WHERE id IN (
  SELECT user_id FROM orders WHERE user_id IS NOT NULL
);

-- 或者使用 EXISTS（更简洁）
SELECT * FROM users WHERE EXISTS (
  SELECT 1 FROM orders WHERE user_id = users.id
);
```

---

## Self-explanation Prompts

1. **为什么 EXISTS 通常比 IN 稳定？**
   - EXISTS 是主查询驱动，数据量可控
   - IN 的子查询结果集可能很大

2. **NULL 值对 IN 有什么影响？**
   - `id = NULL` 返回 UNKNOWN
   - IN 条件可能不匹配预期

3. **什么时候 IN 更快？**
   - 子查询结果集很小（几十行）
   - 主查询很大，但 IN 列有索引

4. **为什么 EXISTS 可以利用索引？**
   - EXISTS 的子查询是相关子查询
   - 可以使用 `user_id = users.id` 的索引

---

## Completion Task

**填空**：

| 场景 | 推荐方案 | 原因 |
|------|----------|------|
| 子查询结果集小（< 100 行） | ____ | ____ |
| 主查询结果集小（< 1000 行） | ____ | ____ |
| 两表都很大（> 10 万行） | ____ | ____ |
| 子查询可能返回 NULL | ____ | ____ |

---

## Independent Task

**场景：电商用户分析**

表结构：
```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  status TINYINT,
  created_at DATETIME,
  INDEX idx_status (status)
);

CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  product_id INT,
  amount DECIMAL(10,2),
  created_at DATETIME,
  INDEX idx_user (user_id)
);

CREATE TABLE products (
  id BIGINT PRIMARY KEY,
  name VARCHAR(100),
  category VARCHAR(50),
  INDEX idx_category (category)
);
```

**任务**：查询 2024 年有订单的活跃用户（status = 1）

**查询 1（IN）**：
```sql
SELECT * FROM users 
WHERE status = 1 
  AND id IN (
    SELECT user_id FROM orders 
    WHERE created_at >= '2024-01-01'
  );
```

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

**问题**：
1. 哪个查询更优？为什么？
2. 如何进一步优化？

**不要查阅答案前，写下你的分析**：

---

## Feedback

见 `answers/15-in-vs-exists.md`

---

## Retry

**新场景：大表子查询**

```sql
-- users: 100 万行
-- orders: 500 万行

SELECT * FROM users 
WHERE id IN (
  SELECT user_id FROM orders 
  WHERE created_at >= '2024-01-01'
);
```

**问题**：
1. 这个查询可能遇到什么问题？
2. 如何优化？

---

## Exit Ticket

1. IN 和 EXISTS 的执行顺序区别？（答案：IN 子查询先执行，EXISTS 主查询先执行）

2. NULL 值对 IN 的影响？（答案：NULL 不匹配，导致结果不完整）

3. 为什么 EXISTS 可以利用索引？（答案：相关子查询使用 `user_id = users.id`）