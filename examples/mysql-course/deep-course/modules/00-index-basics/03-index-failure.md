# Module 0: 索引基础与执行计划 - 课时 03

## Hook: 索引失效的真相

你有一个用户搜索功能，查询很慢：

```sql
SELECT * FROM users 
WHERE name LIKE '%Zhang%' AND age > 25 AND city = 'Beijing';
```

`EXPLAIN` 显示 `type: ALL`（全表扫描）！

你尝试了各种索引：
- `INDEX idx_name (name)`
- `INDEX idx_age (age)`
- `INDEX idx_city (city)`
- `INDEX idx_name_age_city (name, age, city)`

但查询依然全表扫描。

**在继续前，写下你的分析**：
1. 为什么加了索引还是全表扫描？
2. 有哪些常见索引失效场景？

---

## Learner Attempt: 索引失效场景

**问题**：
1. 写出 5 种索引失效的场景
2. 每种场景为什么会导致索引失效？
3. 如何优化？

---

## Principle: 索引失效 8 大场景

### 场景 1: % 前缀模糊匹配

```sql
-- 失效
SELECT * FROM users WHERE name LIKE '%Zhang%';

-- 生效
SELECT * FROM users WHERE name LIKE 'Zhang%';
```

**原因**：B+Tree 有序，`%Zhang%` 无法确定起始点

**优化**：
- 使用 MySQL 8.0 的全文索引
- 使用 Elasticsearch

### 场景 2: OR 条件

```sql
-- 失效（两边都走索引）
SELECT * FROM users WHERE name = 'Zhang' OR age = 25;

-- 生效（两边都走索引，MySQL 5.6+）
SELECT * FROM users WHERE name = 'Zhang' OR name = 'Li';

-- 生效（强制使用索引合并）
SET optimizer_switch='index_merge=on';
```

**原因**：OR 条件可能无法有效利用索引

**优化**：改用 UNION
```sql
SELECT * FROM users WHERE name = 'Zhang'
UNION
SELECT * FROM users WHERE age = 25;
```

### 场景 3: 类型转换

```sql
-- 字段是 VARCHAR
-- 失效
SELECT * FROM users WHERE name = 123;

-- 生效
SELECT * FROM users WHERE name = '123';
```

**原因**：MySQL 需要隐式类型转换，无法使用索引

### 场景 4: 函数/表达式

```sql
-- 失效
SELECT * FROM users WHERE YEAR(created_at) = 2024;

-- 生效
SELECT * FROM users WHERE created_at BETWEEN '2024-01-01' AND '2024-12-31';

-- MySQL 8.0.13+：函数索引
CREATE INDEX idx_year ON users ((YEAR(created_at)));
```

**原因**：索引字段被函数包裹，无法直接使用

**优化**：
- 范围查询替代函数
- 使用函数索引（MySQL 8.0.13+）

### 场景 5: NOT/!=

```sql
-- 失效
SELECT * FROM users WHERE name != 'Zhang';

-- 生效（范围查询）
SELECT * FROM users WHERE name < 'Zhang' OR name > 'Zhang';
```

**原因**：NOT/!= 可能匹配大部分数据，优化器选择全表扫描

### 场景 6: LIMIT 太大

```sql
-- 可能失效
SELECT * FROM users WHERE name LIKE 'Zhang%' LIMIT 1000000, 10;
```

**原因**：优化器估算扫描 1000000 行代价高，可能选择全表扫描

**优化**：使用游标分页

### 场景 7: 索引选择性差

```sql
-- 性别字段只有 'M' 和 'F'
SELECT * FROM users WHERE sex = 'M';
```

**原因**：索引选择性差（只有 2 个值），优化器选择全表扫描

**优化**：不为小基数字段建索引

### 场景 8: 复合索引最左前缀

```sql
-- 索引: idx_name_age_city (name, age, city)

-- 生效
SELECT * FROM users WHERE name = 'Zhang';

-- 生效
SELECT * FROM users WHERE name = 'Zhang' AND age = 25;

-- 失效（跳过 name）
SELECT * FROM users WHERE age = 25 AND city = 'Beijing';

-- 生效（name 是范围，age 和 city 失效）
SELECT * FROM users WHERE name LIKE 'Zhang%';
```

**原因**：最左前缀原则，中间字段断裂

---

## Worked Example: 索引失效分析

### 场景：订单查询

表结构：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  status VARCHAR(20),
  amount DECIMAL(10,2),
  created_at DATETIME,
  INDEX idx_user_status (user_id, status),
  INDEX idx_created (created_at)
);
```

### 查询 1: 函数导致失效

```sql
-- 失效
SELECT * FROM orders WHERE YEAR(created_at) = 2024 AND MONTH(created_at) = 1;

-- 优化
SELECT * FROM orders 
WHERE created_at BETWEEN '2024-01-01' AND '2024-01-31 23:59:59';
```

### 查询 2: OR 条件

```sql
-- 失效
SELECT * FROM orders WHERE user_id = 100 OR user_id = 200;

-- 优化 1：IN
SELECT * FROM orders WHERE user_id IN (100, 200);

-- 优化 2：UNION
(SELECT * FROM orders WHERE user_id = 100)
UNION
(SELECT * FROM orders WHERE user_id = 200);
```

### 查询 3: 类型转换

```sql
-- user_id 是 INT

-- 失效（隐式转换）
SELECT * FROM orders WHERE user_id = '100';

-- 生效
SELECT * FROM orders WHERE user_id = 100;
```

---

## Contrast: 优化前 vs 优化后

### 场景：日期范围查询

**优化前**：
```sql
SELECT * FROM orders WHERE DATE(created_at) = '2024-01-01';
```

| type | key | rows | Extra |
|------|-----|------|-------|
| ALL | NULL | 100000 | Using where |

**优化后**：
```sql
SELECT * FROM orders 
WHERE created_at >= '2024-01-01' AND created_at < '2024-01-02';
```

| type | key | rows | Extra |
|------|-----|------|-------|
| range | idx_created | 5000 | Using index condition |

**性能对比**：
- 优化前：全表扫描 10 万行
- 优化后：范围扫描 5000 行
- 性能提升：约 20x

---

## Self-explanation Prompts

1. **为什么 % 前缀模糊匹配无法用索引？**
   - B+Tree 有序，无法确定起始点

2. **为什么函数包裹索引字段会失效？**
   - 索引是基于原始值的，函数改变了值

3. **最左前缀原则为什么重要？**
   - B+Tree 按最左字段排序，断裂后无法继续利用索引

4. **为什么小基数字段不适合建索引？**
   - 选择性差，优化器可能选择全表扫描

---

## Completion Task

**填空**：

| 场景 | 是否失效 | 原因 |
|------|----------|------|
| LIKE '%abc' | ____ | ____ |
| WHERE YEAR(date) = 2024 | ____ | ____ |
| WHERE id = '123' (id 是 INT) | ____ | ____ |
| WHERE a = 1 AND c = 3 (索引 idx(a, b, c)) | ____ | ____ |

---

## Independent Task

**场景：用户搜索**

表结构：
```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  email VARCHAR(100),
  phone VARCHAR(20),
  status TINYINT,
  created_at DATETIME
);
```

常见查询：
```sql
-- 查询 1
SELECT * FROM users WHERE name LIKE '%Zhang%' AND status = 1;

-- 查询 2
SELECT * FROM users WHERE YEAR(created_at) = 2024 AND status = 1;

-- 查询 3
SELECT * FROM users WHERE email = 'Zhang' OR phone = 'Zhang';
```

**任务**：
1. 分析每个查询的索引失效原因
2. 提出优化方案

**不要查阅答案前，写下你的分析**：

---

## Feedback

见 `answers/03-index-failure.md`

---

## Retry

**新场景：商品搜索**

表结构：
```sql
CREATE TABLE products (
  id BIGINT PRIMARY KEY,
  name VARCHAR(200),
  category VARCHAR(50),
  price DECIMAL(10,2),
  stock INT
);
```

查询：
```sql
SELECT * FROM products 
WHERE name LIKE '%iPhone%' 
  AND price > 1000 
  AND stock > 0;
```

**问题**：
1. 索引失效原因？
2. 优化方案？

---

## Exit Ticket

1. % 前缀模糊匹配为什么失效？（答案：无法确定起始点）

2. 函数包裹索引字段为什么失效？（答案：索引基于原始值）

3. 最左前缀原则是什么？（答案：复合索引必须从最左字段开始）