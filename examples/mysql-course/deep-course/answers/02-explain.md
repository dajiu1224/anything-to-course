# 答案文件: 课时 02 — EXPLAIN 执行计划解读

| 字段 | 值 |
|------|-----|
| module | M0 |
| lesson | L2 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 02-explain-answers.json |

> **规则**：先完成课时中的所有任务，再打开此文件。  
> 看答案前没有完成尝试 = 白学一遍。

---

---

## Learner Attempt 答案

1. **`access_type: ALL`** — 全表扫描（ALL = All Rows）

2. **差异说明**：
   - `rows_examined_per_scan: 99963` → 读取了近 10 万行
   - `rows_produced_per_join: 499` → 最终只返回 499 行
   - 过滤率 = 499/99963 ≈ 0.5%，说明优化器的过滤估算错误

3. **没走索引**：
   - `access_type: ALL` 明确表示全表扫描
   - `possible_keys` 显示有索引，但优化器决定不用
   - 可能原因：索引选择代价估算高于全表扫描

---

## Completion Task 答案

1. `type: ref` 表示 **非唯一索引等值匹配**
2. `key: idx_name_age_position` 表示 **使用了联合索引 `idx_name_age_position`**
3. `rows: 1` 表示 **优化器估算只需扫描 1 行**
4. `Extra: Using index` 表示 **覆盖索引扫描，无需回表**
5. 这个查询是 **快**（type=ref + using index = 最优组合）

---

## Independent Task 答案

### 为什么走全表扫描？

**原因**：
1. `status = 'PAID'` 的过滤性差（可能 80% 行是 PAID）
2. 单列索引 `idx_status` 的选择性不足
3. 优化器估算全表扫描代价更低

### `Using temporary` 和 `Using filesort` 说明

- `Using temporary` — GROUP BY 触发了临时表（内存或磁盘）
- `Using filesort` — ORDER BY 需要额外排序（不在索引有序性上）

### 优化方案

**方案 1：索引设计优化**
```sql
-- 覆盖索引：idx_status_user_created (status, user_id, created_at)
-- 用途：status 过滤 + user_id 分组 + created_at 排序
INDEX idx_status_user_created (status, user_id, created_at)
```

**方案 2：子查询优化**
```sql
-- 先过滤，再分组，最后排序
SELECT user_id, cnt FROM (
  SELECT user_id, COUNT(*) AS cnt 
  FROM orders 
  WHERE status = 'PAID' 
  GROUP BY user_id
) t 
ORDER BY cnt DESC 
LIMIT 10;
```

**方案 3：分页优化（避免大偏移）**
```sql
-- 如果需要多页，用游标分页
SELECT user_id, cnt FROM (
  SELECT user_id, COUNT(*) AS cnt 
  FROM orders 
  WHERE status = 'PAID' 
  GROUP BY user_id
) t 
ORDER BY cnt DESC 
LIMIT 0, 10;  -- 第一页
```

---

## Retry 答案

**可能原因**：

1. **索引未生效**：`created_at` 字段无值或所有值相同
2. **统计信息过时**：`ANALYZE TABLE orders` 可更新统计
3. **索引选择性差**：`created_at > '2024-01-01'` 匹配了大部分数据
4. **索引损坏**：`CHECK TABLE orders; REPAIR TABLE orders;`

**验证方法**：
```sql
-- 查看索引使用情况
SELECT * FROM INFORMATION_SCHEMA.STATISTICS 
WHERE TABLE_NAME = 'orders' AND INDEX_NAME = 'idx_created';

-- 强制走索引测试
SELECT * FROM orders FORCE INDEX (idx_created) 
WHERE created_at > '2024-01-01';
```

---

## Exit Ticket 答案

1. `Extra: Using index` — 覆盖索引，无需回表
2. `access_type` 最差 — `ALL`（全表扫描）
3. `rows` 是估算值，统计信息可能过时

---

## 自解释参考答案

1. **`access_type: ALL` 时 `key` 为 NULL**：
   - 全表扫描不需要索引
   - `key` 列显示的是"使用的索引"，ALL 表示没用索引

2. **`Using index condition` vs `Using index`**：
   - ICP：索引层过滤 → 回表
   - 覆盖索引：完全在索引层完成，不回表

3. **rows=1 但查询慢的可能原因**：
   - 大字段回表（如 TEXT/BLOB）
   - 索引选择错误
   - 系统负载高

4. **range 比 ALL 慢的场景**：
   - 范围太大（如 `id > 0`）
   - 回表代价极高（如 10 万次随机 IO）