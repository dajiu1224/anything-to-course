# Module 1: 索引优化实战 - 课时 01

## Hook: 覆盖索引的威力

你有一个用户表，查询很慢：

```sql
SELECT name, age, email FROM users WHERE status = 'ACTIVE' AND age > 18;
```

`EXPLAIN` 显示：
- `type: range`
- `key: idx_age`
- `rows: 500000`
- `Extra: Using where`

你加了索引 `idx_status_age (status, age)`，但查询仍然慢。

**在继续前，写下你的分析**：
1. 为什么加了索引还是慢？
2. 如何让查询完全不回表？

---

## Learner Attempt: 覆盖索引设计

表结构：
```sql
CREATE TABLE products (
  id BIGINT PRIMARY KEY,
  name VARCHAR(100),
  category VARCHAR(50),
  price DECIMAL(10,2),
  stock INT,
  INDEX idx_category (category)
);
```

查询：
```sql
SELECT name, price FROM products WHERE category = 'Electronics';
```

**问题**：
1. 当前索引能加速这个查询吗？
2. 如果能，需要回表吗？
3. 如何设计索引让查询**完全不回表**？

---

## Principle: 覆盖索引

### 定义

**覆盖索引（Covering Index）**：索引包含了查询所需的**所有字段**，MySQL 可以直接从索引中返回数据，无需回表查询主键索引。

### 工作原理

```
普通二级索引查询流程：
1. 扫描二级索引 idx_category (category)
2. 找到 category='Electronics' 的所有主键 id
3. 逐个回表查询主键索引获取完整行
4. 返回 name, price

覆盖索引查询流程：
1. 扫描二级索引 idx_category_name_price (category, name, price)
2. 直接从索引叶子节点返回 name, price
3. 无需回表！
```

### 设计原则

1. **索引字段顺序**：等值条件字段在前，范围字段在后
2. **SELECT 字段包含**：索引必须包含查询中用到的所有字段（包括 WHERE、SELECT、ORDER BY、GROUP BY）
3. **避免 `SELECT *`**：覆盖索引要求具体字段，不能用 `SELECT *`

### 覆盖索引优势

| 场景 | 普通索引 | 覆盖索引 |
|------|----------|----------|
| IO 次数 | 索引 + 回表 | 仅索引 |
| 随机 IO | 多次回表 | 无 |
| 性能提升 | 基准 | 3-10x |

---

## Worked Example: 覆盖索引优化

### 场景：订单状态查询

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

查询 1（慢）：
```sql
SELECT * FROM orders WHERE user_id = 100 AND status = 'PAID';
```

**执行计划**：
| type | key | rows | Extra |
|------|-----|------|-------|
| ref | idx_user_status | 100 | Using where |

**问题**：
- `Using where` 表示需要回表（server 层过滤）
- SELECT \* 需要回表获取 amount、created_at 等字段

查询 2（快）：
```sql
SELECT id, user_id, status, amount FROM orders 
WHERE user_id = 100 AND status = 'PAID';
```

**执行计划**：
| type | key | rows | Extra |
|------|-----|------|-------|
| ref | idx_user_status | 100 | Using index |

**优化点**：
- `Extra: Using index` — 覆盖索引！
- 索引 `(user_id, status)` + SELECT 字段 `(id, user_id, status, amount)` — 注意 `amount` 不在索引中，为什么还能覆盖？
- **注意**：这个查询**不是**覆盖索引！`amount` 不在索引中，需要回表。

**正确的覆盖索引**：
```sql
ALTER TABLE orders ADD INDEX idx_cover (user_id, status, amount, created_at);

-- 或者
ALTER TABLE orders ADD INDEX idx_cover (user_id, status, amount);
```

### 关键理解

覆盖索引要求：**SELECT 的所有字段** + **WHERE 使用的字段** 都在索引中。

---

## Contrast: 覆盖索引 vs 非覆盖索引

### 场景：文章列表查询

表结构：
```sql
CREATE TABLE articles (
  id BIGINT PRIMARY KEY,
  title VARCHAR(200),
  content TEXT,
  author_id INT,
  created_at DATETIME,
  INDEX idx_author (author_id)
);
```

查询：
```sql
SELECT id, title FROM articles WHERE author_id = 100;
```

**方案 A：普通索引 idx_author**

| type | key | rows | Extra |
|------|-----|------|-------|
| ref | idx_author | 50 | Using where |

- 读取 50 个二级索引页
- 回表 50 次（每次读取主键索引页）
- 总 IO：约 50 + 50 = 100 次

**方案 B：覆盖索引 idx_id_title_author (author_id, id, title)**

| type | key | rows | Extra |
|------|-----|------|-------|
| ref | idx_id_title_author | 50 | Using index |

- 读取 50 个索引页（包含所有需要的字段）
- 无需回表
- 总 IO：约 50 次

**性能对比**：覆盖索引减少 50% IO，实际执行时间可能快 3-5 倍

### 反例：覆盖索引不适用

```sql
SELECT * FROM articles WHERE author_id = 100;  -- SELECT * 包含 TEXT 字段
```

- content 字段是 TEXT 类型，无法放入二级索引（太大）
- 无法使用覆盖索引，必须回表

---

## Self-explanation Prompts

1. **为什么覆盖索引能避免回表？**
   - 提示：思考二级索引叶子节点存储什么

2. **`SELECT *` 为什么不适合覆盖索引？**
   - 提示：考虑字段数量和类型限制

3. **覆盖索引的代价是什么？**
   - 提示：索引大小、维护成本

4. **为什么索引字段顺序很重要？**
   - 提示：最左前缀原则

---

## Completion Task

表结构：
```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  email VARCHAR(100),
  phone VARCHAR(20),
  status TINYINT,
  created_at DATETIME,
  INDEX idx_status (status)
);
```

查询：
```sql
SELECT id, name, email FROM users WHERE status = 1 AND email LIKE 'a%';
```

**填空**：
1. 当前索引 `idx_status` 是覆盖索引吗？______（是/否）
2. 理由：______
3. 设计一个覆盖索引：`INDEX idx_______ (______)`
4. 新索引中，email 字段能用 LIKE 'a%' 优化吗？______（是/否）

---

## Independent Task

**场景**：电商商品搜索

表结构：
```sql
CREATE TABLE products (
  id BIGINT PRIMARY KEY,
  name VARCHAR(200),
  category VARCHAR(50),
  brand VARCHAR(100),
  price DECIMAL(10,2),
  stock INT,
  score DECIMAL(3,2),
  created_at DATETIME,
  -- 已有索引
  INDEX idx_category (category),
  INDEX idx_brand (brand),
  INDEX idx_price (price)
);
```

常见查询：
```sql
-- 查询 1
SELECT id, name, price FROM products 
WHERE category = '手机' AND price BETWEEN 1000 AND 5000 
ORDER BY price ASC;

-- 查询 2
SELECT id, name, brand, score FROM products 
WHERE brand = 'Apple' AND score > 4.5 
ORDER BY score DESC;
```

**任务**：
1. 为查询 1 设计最优覆盖索引
2. 为查询 2 设计最优覆盖索引
3. 如果两个查询都很频繁，如何设计索引平衡？

**不要查阅答案前，写下你的设计**：

---

## Feedback

见 `answers/11-covering-index.md`

---

## Retry

**新场景**：用户活跃度查询

表结构：
```sql
CREATE TABLE user_logins (
  id BIGINT PRIMARY KEY,
  user_id INT,
  login_time DATETIME,
  ip VARCHAR(45),
  device VARCHAR(50),
  INDEX idx_user_time (user_id, login_time)
);
```

查询：
```sql
SELECT user_id, COUNT(*) AS cnt 
FROM user_logins 
WHERE login_time BETWEEN '2024-01-01' AND '2024-01-31'
GROUP BY user_id;
```

**问题**：
1. 当前索引能用上吗？
2. 能用覆盖索引优化吗？如果能，如何设计？
3. GROUP BY 能利用索引有序性吗？

---

## Exit Ticket

1. 覆盖索引的定义是什么？（答案：索引包含查询所有字段，无需回表）

2. `Extra: Using index` 表示什么？（答案：覆盖索引扫描）

3. `SELECT *` 能用覆盖索引吗？为什么？（答案：一般不能，字段太多）