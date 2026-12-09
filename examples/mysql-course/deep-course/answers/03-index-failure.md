# 答案文件: Module 0 课时 03 — 索引失效场景

| 字段 | 值 |
|------|-----|
| module | M0 |
| lesson | L3 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 03-index-failure-answers.json |

---

## Learner Attempt 答案

### 5 种索引失效场景

1. **% 前缀模糊匹配**：LIKE '%abc'，无法确定起始点
2. **OR 条件**：多个 OR 条件可能无法有效利用索引
3. **类型转换**：隐式类型转换无法使用索引
4. **函数/表达式**：索引字段被函数包裹
5. **NOT/!=**：可能匹配大部分数据，优化器选择全表扫描

---

## Completion Task 答案

| 场景 | 是否失效 | 原因 |
|------|----------|------|
| LIKE '%abc' | **是** | 无法确定起始点，B+Tree 有序 |
| WHERE YEAR(date) = 2024 | **是** | 索引字段被函数包裹 |
| WHERE id = '123' (id 是 INT) | **是** | 隐式类型转换 |
| WHERE a = 1 AND c = 3 (索引 idx(a, b, c)) | **是** | 跳过 b 字段，最左前缀断裂 |

---

## Independent Task 答案

### 查询 1：`name LIKE '%Zhang%' AND status = 1`

**失效原因**：
- `name LIKE '%Zhang%'` 是 % 前缀模糊匹配，无法用索引
- `status` 无法利用索引

**优化方案**：
```sql
-- 方案 1：使用全文索引（MySQL 5.6+）
ALTER TABLE users ADD FULLTEXT idx_name (name);

-- 方案 2：改用 LIKE 'Zhang%'（如果业务允许）
SELECT * FROM users WHERE name LIKE 'Zhang%' AND status = 1;

-- 方案 3：使用 Elasticsearch
```

### 查询 2：`YEAR(created_at) = 2024 AND status = 1`

**失效原因**：
- `YEAR(created_at)` 是函数包裹，无法用索引

**优化方案**：
```sql
-- 方案 1：范围查询
SELECT * FROM users 
WHERE created_at BETWEEN '2024-01-01' AND '2024-12-31' 
  AND status = 1;

-- 方案 2：函数索引（MySQL 8.0.13+）
CREATE INDEX idx_year_status ON users ((YEAR(created_at)), status);
```

### 查询 3：`email = 'Zhang' OR phone = 'Zhang'`

**失效原因**：
- OR 条件可能无法有效利用索引

**优化方案**：
```sql
-- 方案 1：改用 UNION
SELECT * FROM users WHERE email = 'Zhang'
UNION
SELECT * FROM users WHERE phone = 'Zhang';

-- 方案 2：添加联合索引（如果 OR 条件固定）
-- 注意：联合索引对 OR 无效，必须用 UNION
```

---

## Retry 答案

### 索引失效原因

1. `name LIKE '%iPhone%'`：% 前缀模糊匹配
2. `price > 1000`：范围查询（可以在索引中）
3. `stock > 0`：范围查询（可以在索引中）

**但**：`LIKE '%iPhone%'` 导致整个查询无法用索引

### 优化方案

**方案 1：使用全文索引**
```sql
ALTER TABLE products ADD FULLTEXT idx_name (name);

SELECT * FROM products 
WHERE MATCH(name) AGAINST('+iPhone' IN BOOLEAN MODE)
  AND price > 1000 
  AND stock > 0;
```

**方案 2：如果前缀固定**
```sql
-- 如果搜索的是 'iPhone*' 而不是 '*iPhone*'
SELECT * FROM products 
WHERE name LIKE 'iPhone%' 
  AND price > 1000 
  AND stock > 0;
```

**方案 3：使用 Elasticsearch**
- 支持全文搜索
- 性能更好

---

## Exit Ticket 答案

1. % 前缀模糊匹配：无法确定起始点
2. 函数包裹索引字段：索引基于原始值
3. 最左前缀原则：必须从最左字段开始

---

## 自解释参考答案

1. **% 前缀模糊匹配失效**：
   - B+Tree 是有序结构
   - '%abc' 无法确定起始点
   - 只能全表扫描

2. **函数包裹索引字段失效**：
   - 索引是基于原始值的
   - 函数改变了值
   - 无法利用索引

3. **最左前缀原则**：
   - B+Tree 按最左字段排序
   - 断裂后无法继续利用索引
   - 必须从最左字段开始

4. **小基数字段不适合建索引**：
   - 选择性差（如性别只有 2 个值）
   - 优化器可能选择全表扫描