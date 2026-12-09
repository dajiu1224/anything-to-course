# Module 1: 索引优化实战 - 课时 04

## Hook: JOIN 优化的真相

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
  created_at DATETIME,
  INDEX idx_user (user_id)
);
```

查询：
```sql
SELECT u.*, o.*
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE u.status = 1;
```

`EXPLAIN` 显示：
- `type: ALL`（驱动表全表扫描）
- `rows: 100000`

优化器选择了 `users` 作为驱动表，全表扫描 10 万行。

**在继续前，写下你的分析**：
1. 这个选择合理吗？
2. 有没有更好的优化方案？

---

## Learner Attempt: JOIN 执行计划分析

**问题**：
1. 什么是 NLJ（Nested Loop Join）？
2. 什么是 BNL（Block Nested Loop）？
3. 什么情况下驱动表选择错误？
4. 如何通过索引优化 JOIN？

---

## Principle: JOIN 算法详解

### NLJ（Nested Loop Join）

**执行流程**：
```
1. 从驱动表读取一行
2. 通过被驱动表索引查找匹配行
3. 返回结果
4. 循环直到驱动表遍历完

伪代码：
for each row in driver_table:
    find rows in driven_table using index
    if match:
        return result
```

**特点**：
- 每次只读驱动表一行
- 通过被驱动表索引查找
- 适合驱动表小、被驱动表有索引的场景

### BNL（Block Nested Loop）

**执行流程**：
```
1. 扫描驱动表，将行加载到 join buffer
2. 扫描被驱动表，与 buffer 中的行匹配
3. 清空 buffer，重复直到驱动表遍历完

伪代码：
load driver_table rows into join_buffer
for each row in driven_table:
    for each row in join_buffer:
        if match:
            return result
```

**特点**：
- 批量处理驱动表数据
- 减少被驱动表扫描次数
- 适合驱动表中等大小、无索引的场景

### EXPLAIN 的 JOIN 类型

| type | 含义 | 性能 |
|------|------|------|
| system | 系统表，一行 | 最优 |
| const | 主键或唯一索引等值匹配 | 最优 |
| eq_ref | 多表 JOIN，前表每行对应后表唯一一行 | 优 |
| ref | 非唯一索引等值匹配 | 良 |
| range | 索引范围扫描 | 中 |
| index | 全索引扫描 | 一般 |
| ALL | 全表扫描 | 最差 |

**驱动表选择**：
- `type` 显示的是**被驱动表**的访问类型
- `rows` 显示的是**驱动表**的估算行数

---

## Worked Example: JOIN 优化实战

### 场景 1: 优秀索引设计

```sql
-- users 表小，status 有索引
-- orders 表大，user_id 有索引

EXPLAIN SELECT u.*, o.*
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE u.status = 1;
```

| id | table | type | possible_keys | key | rows | Extra |
|----|-------|------|---------------|-----|------|-------|
| 1  | u     | ref  | idx_status    | idx_status | 100 | Using where |
| 1  | o     | ref  | idx_user      | idx_user | 1 | Using index |

**解读**：
- 驱动表：`users`（100 行）
- 被驱动表：`orders`（通过索引查找，每行 1 次）
- 总 IO：100（驱动表）+ 100（被驱动表索引查找）≈ 200 次

### 场景 2: 缺少索引

```sql
-- orders 表 user_id 没有索引

EXPLAIN SELECT u.*, o.*
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE u.status = 1;
```

| id | table | type | possible_keys | key | rows | Extra |
|----|-------|------|---------------|-----|------|-------|
| 1  | u     | ref  | idx_status    | idx_status | 100 | Using where |
| 1  | o     | ALL  | NULL          | NULL | 100000 | Using join buffer (Block Nested Loop) |

**解读**：
- 驱动表：`users`（100 行）
- 被驱动表：`orders`（全表扫描 10 万行）
- BNL 算法：扫描被驱动表 100 次（每驱动表一行扫描一次）
- 总 IO：100（驱动表）+ 100 × 10 万（被驱动表）= 1000 万次

**优化方案**：
```sql
-- 添加索引
ALTER TABLE orders ADD INDEX idx_user (user_id);
```

### 场景 3: 驱动表选择错误

```sql
-- users 表 100 万行，orders 表 100 行
-- 错误：users 作为驱动表

EXPLAIN SELECT u.*, o.*
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE o.status = 'PAID';
```

**问题**：
- users 表 100 万行作为驱动表
- 每行都要查 orders 表
- 总 IO：100 万 × 1 = 100 万次

**优化方案**：
```sql
-- 方法 1：调整表顺序（MySQL 会自动优化）
SELECT u.*, o.*
FROM orders o
INNER JOIN users u ON u.id = o.user_id
WHERE o.status = 'PAID';

-- 方法 2：使用 STRAIGHT_JOIN 强制顺序
SELECT STRAIGHT_JOIN u.*, o.*
FROM orders o
INNER JOIN users u ON u.id = o.user_id
WHERE o.status = 'PAID';

-- 方法 3：添加索引
ALTER TABLE users ADD INDEX idx_id (id);
ALTER TABLE orders ADD INDEX idx_status (status);
```

---

## Contrast: NLJ vs BNL

### 场景：中等大小表 JOIN

**驱动表：1000 行**
**被驱动表：10000 行，有索引**

| 方案 | IO 次数 | 说明 |
|------|---------|------|
| NLJ | 1000 + 1000 = 2000 | 驱动表 1000 行，每行查索引 1 次 |
| BNL | 1000 + 10000 = 11000 | 驱动表 1000 行，被驱动表全表扫描 1 次 |

**结论**：NLJ 更优（被驱动表有索引）

### 场景：驱动表中等大小，被驱动表无索引

**驱动表：1000 行**
**被驱动表：10000 行，无索引**

| 方案 | IO 次数 | 说明 |
|------|---------|------|
| NLJ | 1000 × 10000 = 1000 万 | 驱动表 1000 行，每行全表扫描 10000 行 |
| BNL | 1000 + 10000 = 11000 | 驱动表加载到 buffer，被驱动表扫描 1 次 |

**结论**：BNL 更优（被驱动表无索引）

---

## Self-explanation Prompts

1. **为什么 NLJ 比 BNL 快？**
   - NLJ 利用索引，被驱动表查找是 O(log n)
   - BNL 需要全表扫描

2. **什么时候应该强制使用 STRAIGHT_JOIN？**
   - 优化器选择错误的驱动表
   - 你知道更优的 JOIN 顺序

3. **为什么被驱动表的索引很重要？**
   - 没有索引时，每次驱动表行都需要全表扫描
   - 有索引时，每次查找是 O(log n)

4. **join_buffer 的作用是什么？**
   - 缓存驱动表数据
   - 减少被驱动表扫描次数

---

## Completion Task

表结构：
```sql
CREATE TABLE customers (
  id INT PRIMARY KEY,
  name VARCHAR(50),
  city VARCHAR(50),
  INDEX idx_city (city)
);

CREATE TABLE orders (
  id INT PRIMARY KEY,
  customer_id INT,
  amount DECIMAL(10,2),
  INDEX idx_customer (customer_id)
);
```

查询：
```sql
SELECT c.*, o.*
FROM customers c
INNER JOIN orders o ON c.id = o.customer_id
WHERE c.city = 'Beijing';
```

**填空**：
1. 驱动表是：______
2. 被驱动表是：______
3. 驱动表的访问类型：______
4. 被驱动表的访问类型：______
5. 总 IO 估算：驱动表行数 + 驱动表行数 × 被驱动表索引查找代价 ≈ ______

---

## Independent Task

**场景：三表 JOIN**

表结构：
```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  status TINYINT,
  INDEX idx_status (status)
);

CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  product_id INT,
  amount DECIMAL(10,2),
  INDEX idx_user (user_id)
);

CREATE TABLE products (
  id BIGINT PRIMARY KEY,
  name VARCHAR(100),
  category VARCHAR(50),
  INDEX idx_category (category)
);
```

查询：
```sql
SELECT u.*, o.*, p.*
FROM users u
INNER JOIN orders o ON u.id = o.user_id
INNER JOIN products p ON o.product_id = p.id
WHERE u.status = 1 AND p.category = 'Electronics';
```

**任务**：
1. 分析优化器可能的 JOIN 顺序
2. 检查索引是否足够
3. 提出优化建议

**不要查阅答案前，写下你的分析**：

---

## Feedback

见 `answers/14-join-optimization.md`

---

## Retry

**新场景：大表 JOIN**

```sql
-- users 表 100 万行
-- orders 表 500 万行

SELECT u.*, o.*
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE u.status = 1;
```

**问题**：
1. 这个查询可能遇到什么性能问题？
2. 如何优化？

---

## Exit Ticket

1. NLJ 的全称是什么？（答案：Nested Loop Join）

2. BNL 的全称是什么？（答案：Block Nested Loop）

3. 驱动表的选择原则是什么？（答案：小表驱动大表）