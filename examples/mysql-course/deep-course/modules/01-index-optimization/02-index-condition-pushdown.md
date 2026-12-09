# Module 1: 索引优化实战 - 课时 02

## Hook: 索引下推的威力

你有一个用户搜索功能，查询很慢：

```sql
SELECT * FROM users 
WHERE name LIKE 'Zhang%' AND age = 25 AND city = 'Beijing';
```

`EXPLAIN` 显示：
- `type: range`
- `key: idx_name`
- `rows: 100000`
- `Extra: Using index condition`

加了联合索引 `idx_name_age_city (name, age, city)` 后，查询仍然慢。

**在继续前，写下你的分析**：
1. 为什么加了联合索引还是慢？
2. `Using index condition` 是好是坏？
3. 如何进一步优化？

---

## Learner Attempt: 索引下推效果

表结构：
```sql
CREATE TABLE employees (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  age INT,
  position VARCHAR(50),
  department VARCHAR(50),
  INDEX idx_name_age (name, age)
);
```

查询：
```sql
SELECT * FROM employees 
WHERE name LIKE 'Li%' AND age = 22;
```

**问题**：
1. 有联合索引 `(name, age)`，为什么还需要优化？
2. 如果没有索引下推，查询会怎么做？
3. 有索引下推后，查询会怎么做？

---

## Principle: 索引下推（Index Condition Pushdown, ICP）

### 定义

**索引下推（ICP）**：MySQL 5.6 引入的优化，允许在索引遍历过程中，对索引包含的字段先做条件过滤，过滤掉不满足条件的记录后再回表。

### 工作原理对比

**没有 ICP（MySQL 5.5 及之前）**：
```
1. 扫描索引 idx_name_age，找到 name LIKE 'Li%' 的所有索引项
2. 提取对应的主键 id 列表（假设 10 万个）
3. 逐个回表查询主键索引，获取完整行数据
4. 在 server 层过滤 age = 22
5. 返回结果

回表次数：10 万次
```

**有 ICP（MySQL 5.6+）**：
```
1. 扫描索引 idx_name_age，找到 name LIKE 'Li%' 的索引项
2. 在索引层过滤 age = 22（age 在索引中）
3. 只有满足 age = 22 的记录才回表
4. 返回结果

回表次数：假设 1000 次（age = 22 的比例小）
```

### ICP 触发条件

1. **索引包含过滤字段**：WHERE 中的字段必须在索引中
2. **非主键索引**：ICP 只能用于二级索引（聚簇索引叶子节点已是完整行）
3. **不能是覆盖索引**：如果是覆盖索引，已经不回表了

### ICP 优势

| 场景 | 无 ICP | 有 ICP |
|------|--------|--------|
| 索引扫描 | 10 万索引项 | 10 万索引项 |
| 回表次数 | 10 万次 | 1000 次 |
| 性能 | 基准 | 快 10x+ |

---

## Worked Example: ICP 实战分析

### 场景：文章搜索

表结构：
```sql
CREATE TABLE articles (
  id BIGINT PRIMARY KEY,
  title VARCHAR(200),
  content TEXT,
  author_id INT,
  created_at DATETIME,
  status TINYINT,
  INDEX idx_title_status (title, status)
);
```

查询：
```sql
SELECT * FROM articles 
WHERE title LIKE 'MySQL%' AND status = 1;
```

### 执行计划分析

**没有 ICP（模拟）**：
| type | key | rows | Extra |
|------|-----|------|-------|
| range | idx_title_status | 50000 | Using where |

- `Using where` — 在 server 层过滤 status
- 回表 5 万次

**有 ICP**：
| type | key | rows | Extra |
|------|-----|------|-------|
| range | idx_title_status | 5000 | Using index condition |

- `Using index condition` — ICP 生效
- 在索引层过滤 status
- 只回表 5000 次（假设 status=1 的比例是 10%）

### 性能对比

假设：
- 索引扫描：5 万次 IO
- 回表：每次 1 次 IO
- 无 ICP 总 IO：5 万（索引）+ 5 万（回表）= 10 万
- 有 ICP 总 IO：5 万（索引）+ 5000（回表）= 5.5 万

**性能提升**：约 45% 减少 IO，实际查询时间可能快 3-5 倍

---

## Contrast: ICP vs 覆盖索引

### 场景：用户搜索

表结构：
```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  name VARCHAR(50),
  email VARCHAR(100),
  age INT,
  city VARCHAR(50),
  INDEX idx_name_email (name, email)
);
```

查询：
```sql
SELECT name, email FROM users WHERE name LIKE 'Zhang%' AND email LIKE '%@gmail.com';
```

**方案 A：ICP 优化**
```sql
-- 使用 idx_name_email
-- ICP 可以过滤 name LIKE 'Zhang%'（前缀）
-- 但 email LIKE '%@gmail.com' 是后缀匹配，ICP 无法过滤
-- 还需要回表
```

**方案 B：覆盖索引优化**
```sql
-- 如果 SELECT 只需要 name, email，就是覆盖索引
-- 完全不回表
```

**结论**：覆盖索引 > ICP，因为完全不回表

### 场景：大字段无法覆盖

```sql
SELECT * FROM users WHERE name LIKE 'Zhang%' AND city = 'Beijing';
```

- city 在索引中，可用 ICP
- 但 `SELECT *` 包含所有字段，无法覆盖
- ICP 是最佳选择

### 场景：范围查询限制 ICP

```sql
SELECT * FROM users WHERE name > 'Zhang' AND age = 25;
```

- `name > 'Zhang'` 是范围查询
- age 在 name 之后，范围查询后索引无序，age 无法用索引过滤
- ICP 只能过滤 name，age 仍需回表后过滤

---

## Self-explanation Prompts

1. **为什么 ICP 只能用于二级索引？**
   - 提示：聚簇索引叶子节点已存完整行

2. **`Using index condition` 和 `Using where` 有什么区别？**
   - 前者在索引层过滤，后者在 server 层过滤

3. **ICP 一定比不使用 ICP 快吗？**
   - 不一定，如果过滤后仍需要大部分回表，收益不大

4. **为什么后缀匹配 LIKE '%abc' 无法用 ICP？**
   - 提示：索引是有序的，无法确定起始点

---

## Completion Task

表结构：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  status VARCHAR(20),
  amount DECIMAL(10,2),
  created_at DATETIME,
  INDEX idx_status_created (status, created_at)
);
```

查询：
```sql
SELECT * FROM orders 
WHERE status = 'PAID' AND created_at > '2024-01-01';
```

**填空**：
1. ICP 能用在哪个字段上？______
2. 不能用在哪个字段上？为什么？______
3. `Extra` 会显示：______

---

## Independent Task

**场景：商品筛选**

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
  INDEX idx_category_brand_price (category, brand, price)
);
```

查询：
```sql
SELECT * FROM products 
WHERE category = '手机' 
  AND brand LIKE 'Xiaomi%' 
  AND price BETWEEN 1000 AND 5000
  AND stock > 0;
```

**任务**：
1. 当前索引能用上哪些字段？
2. ICP 能优化哪些字段？
3. 哪些字段无法用 ICP？为什么？
4. 提出索引优化方案

**不要查阅答案前，写下你的分析**：

---

## Feedback

见 `answers/12-index-condition-pushdown.md`

---

## Retry

**新场景：日志查询**

表结构：
```sql
CREATE TABLE logs (
  id BIGINT PRIMARY KEY,
  user_id INT,
  action VARCHAR(50),
  created_at DATETIME,
  content TEXT,
  INDEX idx_user_action (user_id, action)
);
```

查询：
```sql
SELECT * FROM logs 
WHERE user_id = 100 AND action LIKE 'login%';
```

**问题**：
1. ICP 能用在哪个字段？
2. 为什么 content 字段无法用 ICP？
3. 如果查询改为 `SELECT user_id, action`，还有什么优化？

---

## Exit Ticket

1. ICP 的全称是什么？（答案：Index Condition Pushdown）

2. `Using index condition` 表示什么？（答案：索引下推优化）

3. ICP 只能用于二级索引，为什么？（答案：聚簇索引叶子节点已是完整行）