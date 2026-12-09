# 答案文件: Module 0 模块检查点

| 字段 | 值 |
|------|-----|
| module | M0 |
| lesson | L99 |
| type | checkpoint |
| 题量 | 15 |
| JSON对应文件 | 00-checkpoint-answers.json |

---

## 1. 自由回忆参考答案

1. **B+Tree 结构特征**：
   - 所有数据存储在叶子节点
   - 非叶子节点只存储索引项（键值 + 指针）
   - 叶子节点之间有双向指针，支持顺序扫描

2. **聚簇索引 vs 二级索引**：
   - 聚簇索引（主键）：叶子节点存储完整行数据
   - 二级索引：叶子节点存储索引值 + 主键值，需要回表

3. **EXPLAIN 关键列**：
   - `type`：执行类型（ALL, index, range, ref, eq_ref, const 等）
   - `key`：实际使用的索引
   - `rows`：估算扫描的行数
   - `Extra`：额外信息（Using index, Using where, Using filesort 等）

4. **覆盖索引**：索引包含查询所需所有字段，无需回表

5. **索引下推（ICP）**：在索引层过滤条件，减少回表次数

---

## 2. 索引选择题答案

### 题目 1：答案 B

**解析**：
- 查询字段 `name, age` 都在索引 `idx_name_age` 中
- 是覆盖索引，无需回表
- `Extra: Using index`

### 题目 2：答案 C

**解析**：
- `LIKE '%Zhang%'` 是 % 前缀模糊匹配
- 无法确定起始点，B+Tree 无法利用索引
- 优化器选择全表扫描

### 题目 3：答案 B

**解析**：
- 索引 `idx_user_status (user_id, status)` 不包含 `created_at`
- ORDER BY `created_at DESC` 无法利用索引有序性
- 需要 filesort

---

## 3. 解释关系参考答案

### 覆盖索引 vs 索引下推

| 特性 | 覆盖索引 | 索引下推（ICP） |
|------|----------|-----------------|
| 作用 | 完全不回表 | 在索引层过滤，减少回表 |
| 条件 | SELECT 字段都在索引中 | WHERE 条件字段在索引中 |
| 效果 | 最优 | 优于 Using where |

### 聚簇索引 vs 二级索引

| 特性 | 聚簇索引（主键） | 二级索引 |
|------|------------------|----------|
| 叶子节点 | 完整行数据 | 索引值 + 主键 |
| 回表 | 不需要 | 需要 |
| 数量 | 每张表 1 个 | 可以有多个 |

### range 扫描 vs ALL 扫描

| 特性 | range 扫描 | ALL 扫描 |
|------|------------|----------|
| 含义 | 索引范围扫描 | 全表扫描 |
| 性能 | 较快 | 最慢 |
| 是否用索引 | 是 | 否 |

---

## 4. 场景分析参考答案

### 场景 1：深分页

**为什么慢**：
- 需要扫描并跳过 1000000 行
- 无论返回多少行，都要扫描这么多数据

**优化方案**：
1. **游标分页**：
   ```sql
   -- 记住上一页最后的 id
   SELECT * FROM orders WHERE id > 1000000 LIMIT 10;
   ```

2. **子查询分页**：
   ```sql
   SELECT o.* FROM orders o
   INNER JOIN (
     SELECT id FROM orders LIMIT 1000000, 10
   ) t ON o.id = t.id;
   ```

3. **限制最大页码**：业务上限制分页深度

### 场景 2：慢查询

**为什么还需要优化**：
- `rows: 10000` 表示扫描 1 万行
- `Extra: Using where` 表示需要回表
- 1 万次回表可能很慢

**优化方案**：
1. **覆盖索引**：
   ```sql
   INDEX idx_name_age_cover (name, age, id)
   -- 或者
   SELECT name, age, id FROM users WHERE name LIKE 'Zhang%' AND age = 25;
   ```

2. **索引下推**：
   - 确保 MySQL 5.6+
   - ICP 会在索引层过滤 age = 25

---

## 5. 索引设计参考答案

**目标**：三个查询都走覆盖索引

**查询 1**：`SELECT id, name, email FROM users WHERE name LIKE 'Zhang%'`
- 索引：`INDEX idx_name_email (name, email, id)`

**查询 2**：`SELECT id, name, email FROM users WHERE city = 'Beijing' AND status = 1`
- 索引：`INDEX idx_city_status_email (city, status, email, id, name)`

**查询 3**：`SELECT id, name, email FROM users WHERE name LIKE 'Zhang%' AND city = 'Beijing' AND status = 1`
- 可以用 `idx_city_status_email`，但 `name LIKE 'Zhang%'` 无法用到这个索引

**折中方案**：
- 如果查询 3 是主流量，优先满足：
  ```sql
  INDEX idx_city_name_status (city, name, status, email, id, name)
  ```
- 查询 1 可能需要额外索引

---

## 6. 综合案例参考答案

### 当前索引分析

**索引**：`idx_user_status (user_id, status)`

**问题**：
- 不包含 `created_at`
- ORDER BY `created_at DESC` 无法利用索引

### 优化方案

**方案 1：添加 created_at 到索引**
```sql
INDEX idx_optimized (user_id, status, created_at, id)
-- 或者
INDEX idx_optimized (user_id, status, created_at DESC, id)
```

**方案 2：子查询分页**
```sql
SELECT o.* FROM orders o
INNER JOIN (
  SELECT id FROM orders 
  WHERE user_id = 100 AND status = 'PAID' AND created_at > '2024-01-01'
  ORDER BY created_at DESC
  LIMIT 10
) t ON o.id = t.id;
```

**方案 3：结合游标分页**
```sql
-- 第一页
SELECT * FROM orders 
WHERE user_id = 100 AND status = 'PAID' AND created_at > '2024-01-01'
ORDER BY created_at DESC LIMIT 10;

-- 记住最后一条的 created_at 和 id
-- 下一页
SELECT * FROM orders 
WHERE user_id = 100 AND status = 'PAID' 
  AND (created_at, id) < ('最后的created_at', 最后的id)
ORDER BY created_at DESC, id DESC LIMIT 10;
```

### 优化原因

1. **覆盖索引**：索引包含所有 WHERE 和 ORDER BY 字段
2. **避免回表**：SELECT \* 需要回表，可以只 SELECT 需要的字段
3. **游标分页**：避免深分页的性能问题

---

## 自解释参考答案

1. **B+Tree 结构**：
   - 叶子节点存储数据
   - 非叶子节点存储索引项
   - 叶子节点链表支持顺序扫描

2. **覆盖索引 vs ICP**：
   - 覆盖索引：完全不回表
   - ICP：在索引层过滤，减少回表

3. **深分页优化**：
   - 游标分页：记住上一页最后的游标值
   - 子查询分页：先查主键，再回表