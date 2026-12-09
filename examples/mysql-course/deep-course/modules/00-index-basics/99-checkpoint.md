# Module 0: 索引基础与执行计划 - 模块检查点

## 检查点内容

本模块覆盖了索引的基础知识和执行计划解读。通过本检查点，验证你是否掌握了以下核心能力。

---

## 1. 自由回忆

**不查看任何资料，写下以下内容**：

1. B+Tree 索引的结构特征（叶子节点存储什么？）
2. 聚簇索引和二级索引的区别
3. EXPLAIN 输出中以下列的含义：
   - type
   - key
   - rows
   - Extra
4. 覆盖索引的定义
5. 索引下推（ICP）的作用

---

## 2. 索引选择题

### 题目 1

表结构：
```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  age INT,
  INDEX idx_name_age (name, age)
);
```

查询：
```sql
SELECT name, age FROM users WHERE name = 'Zhang' AND age = 25;
```

**问题**：这个查询的 Extra 会显示什么？

A) Using where  
B) Using index  
C) Using index condition  
D) Using temporary

### 题目 2

查询：
```sql
SELECT * FROM users WHERE name LIKE '%Zhang%';
```

**问题**：这个查询会走索引吗？

A) 会，使用 idx_name_age  
B) 会，使用全索引扫描  
C) 不会，全表扫描  
D) 不确定，取决于数据分布

### 题目 3

表结构：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  status VARCHAR(20),
  created_at DATETIME,
  INDEX idx_user_status (user_id, status)
);
```

查询：
```sql
SELECT * FROM orders WHERE user_id = 100 AND status = 'PAID' ORDER BY created_at DESC;
```

**问题**：索引 idx_user_status 能优化 ORDER BY 吗？

A) 能，created_at 在索引中  
B) 不能，created_at 不在索引中  
C) 不能，created_at 在 WHERE 之后  
D) 不确定

---

## 3. 解释关系

**问题**：请解释以下概念的关系：

1. 覆盖索引 vs 索引下推（ICP）
2. 聚簇索引 vs 二级索引
3. range 扫描 vs ALL 扫描

---

## 4. 场景分析

### 场景 1：深分页

查询：
```sql
SELECT * FROM orders LIMIT 1000000, 10;
```

**问题**：
1. 这个查询为什么慢？
2. 提出至少两种优化方案

### 场景 2：慢查询

查询：
```sql
SELECT * FROM users WHERE name LIKE 'Zhang%' AND age = 25;
```

`EXPLAIN` 显示：
- type: range
- key: idx_name_age
- rows: 10000
- Extra: Using where

**问题**：
1. 为什么还需要优化？
2. 如何进一步优化？

---

## 5. 索引设计

**场景**：用户搜索功能

表结构：
```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  email VARCHAR(100),
  phone VARCHAR(20),
  city VARCHAR(50),
  status TINYINT,
  created_at DATETIME
);
```

常见查询：
```sql
-- 查询 1：按姓名搜索
SELECT id, name, email FROM users WHERE name LIKE 'Zhang%';

-- 查询 2：按城市搜索
SELECT id, name, email FROM users WHERE city = 'Beijing' AND status = 1;

-- 查询 3：综合搜索
SELECT id, name, email FROM users 
WHERE name LIKE 'Zhang%' AND city = 'Beijing' AND status = 1;
```

**任务**：设计最优索引，使得三个查询都走覆盖索引

---

## 6. 综合案例

**场景**：订单查询优化

表结构：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  status VARCHAR(20),
  amount DECIMAL(10,2),
  created_at DATETIME,
  INDEX idx_user_status (user_id, status)
);
```

查询：
```sql
SELECT * FROM orders 
WHERE user_id = 100 
  AND status = 'PAID' 
  AND created_at > '2024-01-01'
ORDER BY created_at DESC
LIMIT 10;
```

**任务**：
1. 分析当前索引是否最优
2. 提出优化方案
3. 解释为什么这样优化

---

## 检查点答案

见 `answers/00-checkpoint.md`

---

## 错题回顾

如果检查点有错题，请重点复习：
- B+Tree 结构
- EXPLAIN 解读
- 索引失效场景
- 覆盖索引设计