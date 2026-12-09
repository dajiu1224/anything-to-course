# Module 1: 索引优化实战 - 课时 03

## Hook: 深分页的陷阱

你实现了一个商品列表页，支持分页：

```sql
-- 第 1 页
SELECT * FROM products ORDER BY id LIMIT 0, 20;

-- 第 100 页
SELECT * FROM products ORDER BY id LIMIT 2000, 20;

-- 第 10000 页（用户可能翻到）
SELECT * FROM products ORDER BY id LIMIT 200000, 20;
```

第 10000 页查询需要 8 秒！

**在继续前，写下你的分析**：
1. 为什么 LIMIT 200000, 20 这么慢？
2. 如何优化深分页查询？

---

## Learner Attempt: 分页查询优化

表结构：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id INT,
  status VARCHAR(20),
  amount DECIMAL(10,2),
  created_at DATETIME,
  INDEX idx_user_created (user_id, created_at)
);
```

查询：
```sql
-- 用户请求第 5000 页，每页 10 条
SELECT * FROM orders 
WHERE user_id = 100 
ORDER BY created_at DESC 
LIMIT 50000, 10;
```

**问题**：
1. 这个查询为什么慢？
2. 如何优化？

---

## Principle: 分页查询优化

### 问题分析

**MySQL 分页实现**：
```sql
SELECT * FROM table LIMIT offset, size;
```

MySQL 的实现方式：
1. 扫描满足条件的所有行
2. 对结果排序（如果需要）
3. 跳过 offset 行
4. 返回 size 行

**深分页的问题**：
- `LIMIT 50000, 10` 需要扫描并跳过前 50000 行
- 扫描的行数 = offset + size = 50010 行
- 无论返回多少行，都要扫描这么多数据

### 优化方案 1：基于主键的游标分页

**思路**：记住上一页最后一条记录的主键，下一页从这个主键之后开始。

```sql
-- 第一页
SELECT * FROM orders 
WHERE user_id = 100 
ORDER BY created_at DESC 
LIMIT 10;

-- 假设最后一条记录的 id = 1001
-- 第二页
SELECT * FROM orders 
WHERE user_id = 100 AND id < 1001
ORDER BY created_at DESC 
LIMIT 10;

-- 假设最后一条记录的 id = 990
-- 第三页
SELECT * FROM orders 
WHERE user_id = 100 AND id < 990
ORDER BY created_at DESC 
LIMIT 10;
```

**优化效果**：
- 每次查询只扫描 10 行
- 不需要跳过大量行
- 性能稳定，不受页码影响

### 优化方案 2：子查询分页

```sql
-- 传统分页（慢）
SELECT * FROM orders 
WHERE user_id = 100 
ORDER BY created_at DESC 
LIMIT 50000, 10;

-- 优化分页
SELECT o.* FROM orders o
INNER JOIN (
  SELECT id FROM orders 
  WHERE user_id = 100 
  ORDER BY created_at DESC 
  LIMIT 50000, 10
) t ON o.id = t.id;
```

**原理**：
- 子查询只扫描 id（覆盖索引）
- 主查询通过 id 回表
- 减少回表次数

### 优化方案 3：限制最大页码

```sql
-- 业务上限制最大 100 页
SELECT * FROM orders 
WHERE user_id = 100 
ORDER BY created_at DESC 
LIMIT 1000, 10;  -- 最多 100 页
```

---

## Worked Example: 游标分页实战

### 场景：订单列表

表结构：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id INT,
  status VARCHAR(20),
  amount DECIMAL(10,2),
  created_at DATETIME,
  INDEX idx_user_created (user_id, created_at)
);
```

查询：
```sql
-- 用户请求第 1000 页，每页 20 条
SELECT * FROM orders 
WHERE user_id = 100 
ORDER BY created_at DESC 
LIMIT 20000, 20;
```

### 传统分页执行计划

| type | key | rows | Extra |
|------|-----|------|-------|
| index | idx_user_created | 20020 | Using where; Using filesort |

- 扫描 20020 行索引
- 需要 filesort（created_at DESC）
- 然后跳过 20000 行

### 游标分页执行计划

```sql
-- 第一步：获取上一页最后一条记录的 created_at
SELECT created_at FROM orders 
WHERE user_id = 100 
ORDER BY created_at DESC 
LIMIT 20000, 1;
-- 假设返回 created_at = '2024-01-01 10:00:00'

-- 第二步：从这个时间点之后查询
SELECT * FROM orders 
WHERE user_id = 100 AND created_at < '2024-01-01 10:00:00'
ORDER BY created_at DESC 
LIMIT 20;
```

| type | key | rows | Extra |
|------|-----|------|-------|
| range | idx_user_created | 20 | Using index condition |

- 只扫描 20 行
- 使用 range 索引扫描
- 无 filesort（索引有序）

### 性能对比

| 指标 | 传统分页 | 游标分页 |
|------|----------|----------|
| 扫描行数 | 20020 | 20 |
| 排序 | 需要 filesort | 无需排序 |
| IO 次数 | 高 | 低 |
| 性能 | 8 秒 | < 10 毫秒 |

---

## Contrast: 游标分页 vs 传统分页

### 场景 1：有序主键（自增 ID）

**游标分页**：
```sql
-- 上一页最后 id = 1000
SELECT * FROM users WHERE id > 1000 ORDER BY id LIMIT 20;
```

**优点**：简单高效
**缺点**：无法跳页（只能下一页）

### 场景 2：无序主键（UUID）

**游标分页**：
```sql
-- 上一页最后 id = 'a1b2c3'
SELECT * FROM users WHERE id > 'a1b2c3' ORDER BY id LIMIT 20;
```

**注意**：UUID 是字符串比较，需要确保排序一致性
**解决方案**：使用 UUIDv7（有序 UUID）

### 场景 3：多字段排序

**游标分页**：
```sql
-- ORDER BY created_at DESC, id DESC
-- 上一页最后 created_at = '2024-01-01 10:00:00', id = 1000

SELECT * FROM orders 
WHERE (created_at, id) < ('2024-01-01 10:00:00', 1000)
  AND user_id = 100
ORDER BY created_at DESC, id DESC 
LIMIT 20;
```

**MySQL 8.0+ 支持行构造器比较**

### 传统分页无法解决的问题

```sql
-- 跳页：第 10000 页
SELECT * FROM orders 
WHERE user_id = 100 
ORDER BY created_at DESC 
LIMIT 200000, 20;
```

- 扫描 200020 行
- 对于大表，这可能需要扫描几百万行
- 无法优化

---

## Self-explanation Prompts

1. **为什么 LIMIT offset, size 在 offset 很大时慢？**
   - MySQL 需要扫描并跳过 offset 行

2. **游标分页为什么快？**
   - 通过主键/时间范围定位，直接扫描目标行

3. **游标分页的限制是什么？**
   - 无法跳页，只能顺序翻页
   - 需要记住上一页的游标值

4. **什么时候传统分页是可接受的？**
   - 数据量小（几千行）
   - 页码小（前 100 页）
   - 用户不会翻太深

---

## Completion Task

表结构：
```sql
CREATE TABLE products (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100),
  price DECIMAL(10,2),
  created_at DATETIME,
  INDEX idx_price_created (price, created_at)
);
```

查询：
```sql
-- 用户请求第 100 页，每页 15 条
SELECT * FROM products 
WHERE price BETWEEN 100 AND 500
ORDER BY price ASC, created_at DESC 
LIMIT 1500, 15;
```

**填空**：
1. 这个查询慢的原因是：______
2. 游标分页的 WHERE 条件应该是：______
3. 索引 `idx_price_created` 能用上吗？______（是/否）

---

## Independent Task

**场景：文章列表**

表结构：
```sql
CREATE TABLE articles (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  title VARCHAR(200),
  author_id INT,
  score DECIMAL(3,2),
  created_at DATETIME,
  INDEX idx_author_score (author_id, score)
);
```

查询：
```sql
-- 按评分排序，第 5000 页
SELECT * FROM articles 
WHERE author_id = 100 
ORDER BY score DESC 
LIMIT 50000, 20;
```

**任务**：
1. 分析传统分页为什么慢
2. 设计游标分页方案
3. 如果需要支持跳页，如何设计？

**不要查阅答案前，写下你的方案**：

---

## Feedback

见 `answers/13-pagination-optimization.md`

---

## Retry

**新场景：评论列表**

表结构：
```sql
CREATE TABLE comments (
  id BIGINT PRIMARY KEY,
  post_id INT,
  user_id INT,
  content TEXT,
  created_at DATETIME,
  INDEX idx_post_created (post_id, created_at)
);
```

查询：
```sql
-- 第 10000 页
SELECT * FROM comments 
WHERE post_id = 100 
ORDER BY created_at ASC 
LIMIT 200000, 10;
```

**问题**：
1. 传统分页慢的原因？
2. 游标分页如何实现？（升序排序）
3. 如果需要显示评论总数，如何优化？

---

## Exit Ticket

1. 传统分页 LIMIT offset, size 慢的原因？（答案：需要扫描并跳过 offset 行）

2. 游标分页的核心思想？（答案：记住上一页最后记录的游标值，下一页从这个值之后开始）

3. 游标分页的限制？（答案：无法跳页，只能顺序翻页）