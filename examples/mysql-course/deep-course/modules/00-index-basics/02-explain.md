# 课时 02: EXPLAIN 执行计划解读

## Hook: 一个"看起来走了索引"的慢查询

执行 `EXPLAIN SELECT * FROM users WHERE email LIKE 'a%';` 显示：

| id | select_type | table | type | possible_keys | key  | rows | Extra |
|----|-------------|-------|------|---------------|------|------|-------|
| 1  | SIMPLE      | users | range | idx_email     | idx_email | 5000 | Using index condition |

看起来走了索引（`key: idx_email`），但实际执行却很慢。

**在继续前，写下你的判断**：
1. 为什么看起来走了索引却慢？
2. `Extra: Using index condition` 是好是坏？
3. 如何确认真实性能？

---

## Learner Attempt: 解读 EXPLAIN

执行 `EXPLAIN FORMAT=JSON SELECT * FROM employees WHERE name = 'LiLei';`

得到 JSON 片段：

```json
{
  "query_block": {
    "select_id": 1,
    "cost_info": {
      "query_cost": "6074.20"
    },
    "table": {
      "table_name": "employees",
      "access_type": "ALL",
      "possible_keys": ["idx_name_age_position"],
      "rows_examined_per_scan": 99963,
      "rows_produced_per_join": 499,
      "filtered": "0.50"
    }
  }
}
```

**问题**：
1. `access_type: ALL` 表示什么？
2. `rows_examined_per_scan: 99963` 与 `rows_produced_per_join: 499` 的差异说明什么？
3. 这个查询实际走了索引吗？为什么？

---

## Principle: EXPLAIN 关键列深度解读

### access_type（执行类型）

| 类型 | 含义 | 性能 | 是否走索引 |
|------|------|------|-----------|
| `system` | 系统表，一行数据 | 最优 | 是（主键） |
| `const` | 主键或唯一索引等值匹配 | 最优 | 是 |
| `eq_ref` | 多表 JOIN，前表每行对应后表唯一一行 | 优 | 是 |
| `ref` | 非唯一索引等值匹配 | 良 | 是 |
| `range` | 索引范围扫描（WHERE BETWEEN/IN/>/<） | 中 | 是 |
| `index` | 全索引扫描 | 一般 | 是 |
| `ALL` | 全表扫描 | 最差 | 否 |

**关键认知**：
- `access_type` 决定了扫描方式
- `key` 列可能显示索引名，但 `access_type: ALL` 表示没走索引！

### rows 列的真相

| 字段 | 含义 | 常见误解 |
|------|------|---------|
| `rows` | MySQL 估算需扫描的行数 | 这不是"返回行数" |
| `rows_examined_per_scan` | 每次扫描实际读取的行数 | 这个才是估算的"成本" |

**示例**：
```sql
SELECT * FROM orders WHERE user_id = 100;
```
- `rows: 50000` → 优化器估算有 5 万行 user_id=100
- 但实际返回可能是 0 行（user_id=100 不存在）

### Extra 列（最重要的信息）

| 值 | 含义 | 评价 |
|---|------|------|
| `Using index` | **覆盖索引**，无需回表 | 优秀 |
| `Using where` | 在 server 层过滤，需要回表 | 一般 |
| `Using index condition` | 索引下推（ICP），在索引层过滤 | 优于 `Using where` |
| `Using temporary` | 使用临时表（GROUP BY/ORDER BY） | 差 |
| `Using filesort` | 需要额外排序（不在索引有序性上） | 差 |
| `Using join buffer` | 使用 BNL 算法做 JOIN | 差（被驱动表无索引） |
| `Impossible WHERE` | WHERE 条件永远为假 | 好（零行返回） |

**重点**：`Using index` 和 `Using where` 差距巨大！

---

## Worked Example: 解读真实执行计划

### 查询 1: 快速查询

```sql
EXPLAIN SELECT * FROM employees WHERE id = 1001;
```

| id | select_type | table | type | key | rows | Extra |
|----|-------------|-------|------|-----|------|-------|
| 1  | SIMPLE      | employees | const | PRIMARY | 1 | - |

**解读**：
- `type: const` — 主键等值匹配，最优
- `rows: 1` — 估算扫描 1 行
- **结论**：极快，无需优化

### 查询 2: "看似走了索引"的慢查询

```sql
EXPLAIN SELECT * FROM employees WHERE name LIKE 'a%';
```

| id | select_type | table | type | key | rows | Extra |
|----|-------------|-------|------|-----|------|-------|
| 1  | SIMPLE      | employees | range | idx_name_age_position | 50000 | Using index condition |

**解读**：
- `type: range` — 走了索引（范围扫描）
- `rows: 50000` — 估算扫描 5 万行
- `Extra: Using index condition` — 索引下推优化

**为什么慢**：
- 5 万行需要回表（SELECT \*）
- 回表是随机 IO，5 万次随机 IO 很慢
- `Using index condition` 只表示在索引层做了过滤，**不是覆盖索引**

**优化方案**：
```sql
-- 改用覆盖索引
SELECT name, age, position FROM employees WHERE name LIKE 'a%';
-- 或限制返回行数
SELECT * FROM employees WHERE name LIKE 'a%' LIMIT 100;
```

### 查询 3: 全表扫描

```sql
EXPLAIN SELECT * FROM employees WHERE name LIKE '%abc';
```

| id | select_type | table | type | key | rows | Extra |
|----|-------------|-------|------|-----|------|-------|
| 1  | SIMPLE      | employees | ALL | NULL | 100000 | Using where |

**解读**：
- `type: ALL` — 全表扫描
- `key: NULL` — 没有使用索引
- **结论**：需要优化（加前缀索引或改查询方式）

---

## Contrast: 同一个查询，不同索引设计

### 场景：订单表查询

表结构：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  status VARCHAR(20),
  created_at DATETIME,
  INDEX idx_user (user_id),
  INDEX idx_status (status),
  INDEX idx_user_status (user_id, status)
);
```

### 查询：`SELECT * FROM orders WHERE user_id = 100 AND status = 'PAID'`

**方案 A：使用 `idx_user`**

| type | key | rows | Extra |
|------|-----|------|-------|
| ref | idx_user | 10000 | Using where |

**解读**：走 user_id 索引，扫描 1 万行，再在 server 层过滤 status

**方案 B：使用 `idx_user_status`**

| type | key | rows | Extra |
|------|-----|------|-------|
| ref | idx_user_status | 100 | Using where |

**解读**：走联合索引，扫描 100 行，同时利用了 user_id 和 status 的过滤

**方案 C：索引未生效（统计信息错误）**

| type | key | rows | Extra |
|------|-----|------|-------|
| ALL | NULL | 100000 | Using where |

**解读**：优化器认为全表扫描更快（可能是统计信息过时）

**关键点**：
- `rows` 是估算值，不一定准确
- `EXPLAIN` 显示的是"计划"，不是"实际执行"
- 用 `EXPLAIN ANALYZE`（MySQL 8.0.18+）可以看实际执行统计

---

## Self-explanation Prompts

1. **为什么 `access_type: ALL` 时，`key` 列是 `NULL`？**
   - 没有索引被使用，因为全表扫描不需要索引

2. **`Using index condition` 和 `Using index` 有什么本质区别？**
   - 前者是索引下推（ICP），在索引层过滤后才回表
   - 后者是覆盖索引，完全不需要回表

3. **如果 `rows` 列显示 1，但查询很慢，可能是什么原因？**
   - 扫描 1 行但回表代价高（大字段、宽表）
   - 索引选择错误（实际走了错误的索引）
   - 系统负载高（IO/CPU 瓶颈）

4. **什么时候 `range` 扫描反而比 `ALL` 慢？**
   - 范围太大（如 `id > 0` 扫描全表）
   - 回表代价极高（大量随机 IO）

---

## Completion Task

解读以下 EXPLAIN 输出：

```sql
EXPLAIN SELECT name, age FROM employees WHERE name = 'LiLei' AND age = 22;
```

结果：
| id | select_type | table | type | key | rows | Extra |
|----|-------------|-------|------|-----|------|-------|
| 1  | SIMPLE      | employees | ref | idx_name_age_position | 1 | Using index |

**填空**：
1. `type: ref` 表示 ______  
2. `key: idx_name_age_position` 表示 ______  
3. `rows: 1` 表示 ______  
4. `Extra: Using index` 表示 ______  
5. 这个查询是快还是慢？______（填：快/慢）

---

## Independent Task

**场景**：订单表 `orders`，执行计划如下：

| id | select_type | table | type | key | rows | Extra |
|----|-------------|-------|------|-----|------|-------|
| 1  | SIMPLE      | orders | ALL | NULL | 1000000 | Using where; Using temporary; Using filesort |

查询语句：
```sql
SELECT user_id, COUNT(*) AS cnt 
FROM orders 
WHERE status = 'PAID' 
GROUP BY user_id 
ORDER BY cnt DESC 
LIMIT 10;
```

**任务**：
1. 为什么走全表扫描？
2. `Using temporary` 和 `Using filesort` 说明什么？
3. 提出至少两种优化方案（索引设计 + 查询改写）

**不要查阅答案前，写下你的分析**：

---

## Feedback

见 `answers/02-explain.md`

---

## Retry

**新场景**：订单表 `orders`，当前索引：`INDEX idx_created (created_at)`

执行 `EXPLAIN SELECT * FROM orders WHERE created_at > '2024-01-01'`：

| type | key | rows | Extra |
|------|-----|------|-------|
| ALL | NULL | 1000000 | Using where |

**问题**：明明有 `idx_created` 索引，为什么没走？请分析可能原因。

---

## Exit Ticket

1. `Extra: Using index` 表示什么？（答案：覆盖索引，无需回表）

2. `access_type` 中哪种类型性能最差？（答案：ALL）

3. 如果 `rows` 是 10000，但实际只返回 10 行，可能是什么原因？（答案：统计信息过时）