# Module 1: 索引优化实战 - 模块检查点

## 检查点内容

本模块覆盖了索引优化的核心技术。通过本检查点，验证你是否掌握了以下核心能力。

---

## 1. 自由回忆

1. 覆盖索引的定义和优势
2. 索引下推（ICP）的工作原理
3. 游标分页的核心思想
4. JOIN 的两种算法（NLJ 和 BNL）
5. IN 和 EXISTS 的性能差异

---

## 2. 覆盖索引设计

### 题目 1

表结构：
```sql
CREATE TABLE products (
  id BIGINT PRIMARY KEY,
  name VARCHAR(100),
  price DECIMAL(10,2),
  stock INT,
  category VARCHAR(50),
  INDEX idx_category_price (category, price)
);
```

查询：
```sql
SELECT name, price FROM products 
WHERE category = 'Electronics' AND price BETWEEN 100 AND 500;
```

**问题**：
1. 当前索引是覆盖索引吗？为什么？
2. 设计一个覆盖索引
3. 为什么 name 字段会影响覆盖索引的设计？

### 题目 2

表结构：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  status VARCHAR(20),
  amount DECIMAL(10,2),
  created_at DATETIME
);
```

查询：
```sql
SELECT user_id, COUNT(*) AS cnt, SUM(amount) AS total
FROM orders
WHERE status = 'PAID' AND created_at BETWEEN '2024-01-01' AND '2024-01-31'
GROUP BY user_id
ORDER BY total DESC
LIMIT 10;
```

**问题**：
1. 能设计覆盖索引吗？为什么？
2. 如何优化这个查询？

---

## 3. 索引下推分析

### 题目

表结构：
```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  age INT,
  city VARCHAR(50),
  status TINYINT,
  INDEX idx_name_age_city (name, age, city)
);
```

查询：
```sql
SELECT * FROM users 
WHERE name LIKE 'Zhang%' AND age = 25 AND city = 'Beijing';
```

**问题**：
1. ICP 能优化哪些字段？
2. 为什么 ICP 不能优化 LIKE '%Zhang%'？
3. 如果查询改为 `SELECT name, age, city`，还有优化吗？

---

## 4. 分页优化

### 题目 1

查询：
```sql
SELECT * FROM orders ORDER BY id LIMIT 500000, 10;
```

**问题**：
1. 为什么这个查询慢？
2. 提出至少两种优化方案

### 题目 2

表结构：
```sql
CREATE TABLE articles (
  id BIGINT PRIMARY KEY,
  title VARCHAR(200),
  author_id INT,
  score DECIMAL(3,2),
  created_at DATETIME,
  INDEX idx_author_score (author_id, score)
);
```

查询：
```sql
SELECT * FROM articles 
WHERE author_id = 100 
ORDER BY score DESC 
LIMIT 50000, 20;
```

**问题**：
1. 分析这个查询的性能瓶颈
2. 提出优化方案（包括索引设计）

---

## 5. JOIN 优化

### 题目

表结构：
```sql
CREATE TABLE users (
  id INT PRIMARY KEY,
  name VARCHAR(50)
);

CREATE TABLE orders (
  id INT PRIMARY KEY,
  user_id INT,
  amount DECIMAL(10,2),
  INDEX idx_user_id (user_id)
);
```

查询：
```sql
SELECT u.*, o.* 
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE u.name = 'Zhang';
```

**问题**：
1. 哪个是驱动表？为什么？
2. 如果 users 表有 100 行，orders 表有 100 万行，性能如何？
3. 如何优化？

---

## 6. IN vs EXISTS

### 题目

表结构：
```sql
CREATE TABLE users (
  id INT PRIMARY KEY,
  name VARCHAR(50)
);

CREATE TABLE orders (
  id INT PRIMARY KEY,
  user_id INT,
  amount DECIMAL(10,2)
);
```

查询：
```sql
-- 方案 1
SELECT * FROM users WHERE id IN (SELECT user_id FROM orders WHERE amount > 100);

-- 方案 2
SELECT * FROM users WHERE EXISTS (SELECT 1 FROM orders WHERE user_id = users.id AND amount > 100);
```

**问题**：
1. 在 users 表 1 万行，orders 表 100 万行的情况下，哪个更快？
2. 为什么？
3. 如何验证？

---

## 检查点答案

见 `answers/10-checkpoint.md`

---

## 错题回顾

重点复习：
- 覆盖索引设计
- 索引下推条件
- 深分页优化
- JOIN 优化原则
- IN vs EXISTS 使用场景