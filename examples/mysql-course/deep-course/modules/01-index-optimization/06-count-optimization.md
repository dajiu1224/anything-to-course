# Module 1: 索引优化实战 - 课时 06

## Hook: COUNT 的性能陷阱

你有一个订单表，需要统计各种数量：

```sql
-- 查询 1：总订单数
SELECT COUNT(*) FROM orders;

-- 查询 2：有金额的订单数
SELECT COUNT(amount) FROM orders;

-- 查询 3：不同用户数
SELECT COUNT(DISTINCT user_id) FROM orders;

-- 查询 4：按用户分组统计
SELECT user_id, COUNT(*) FROM orders GROUP BY user_id;
```

`EXPLAIN` 显示：
- 查询 1：`type: index`（全索引扫描）
- 查询 3：`Extra: Using temporary; Using filesort`
- 查询 4：`Extra: Using temporary; Using filesort`

**在继续前，写下你的分析**：
1. 为什么 `COUNT(*)` 比 `COUNT(amount)` 快？
2. `COUNT(DISTINCT)` 为什么慢？
3. 如何优化 COUNT 查询？

---

## Learner Attempt: COUNT 查询分析

**问题**：
1. `COUNT(*)`、`COUNT(1)`、`COUNT(字段)` 有什么区别？
2. `COUNT(DISTINCT)` 的执行原理？
3. GROUP BY COUNT 的优化方法？

---

## Principle: COUNT 查询优化

### COUNT(*) vs COUNT(字段)

**COUNT(*)**：
```sql
SELECT COUNT(*) FROM orders;
```
- 统计所有行数
- InnoDB 优化：使用最小索引扫描
- 通常使用 secondary index（最小的索引）

**COUNT(字段)**：
```sql
SELECT COUNT(amount) FROM orders;
```
- 统计字段非 NULL 的行数
- 必须读取字段值，判断是否为 NULL
- 无法使用索引优化

**COUNT(1)**：
```sql
SELECT COUNT(1) FROM orders;
```
- 与 COUNT(*) 性能相同
- MySQL 优化器会将 COUNT(1) 转换为 COUNT(*)

### COUNT(DISTINCT)

**执行原理**：
```sql
SELECT COUNT(DISTINCT user_id) FROM orders;
```

**执行流程**：
1. 扫描索引（user_id）
2. 对每个 user_id 进行去重
3. 统计去重后的数量

**特点**：
- 需要临时表或内存去重
- 数据量大时性能差

### GROUP BY COUNT

**执行原理**：
```sql
SELECT user_id, COUNT(*) FROM orders GROUP BY user_id;
```

**执行流程**：
1. 扫描索引（user_id）
2. 对 user_id 进行分组
3. 统计每组的行数

**特点**：
- 需要临时表或内存分组
- 排序操作可能触发 filesort

---

## Worked Example: COUNT 优化实战

### 场景 1: 全表 COUNT

**表结构**：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  amount DECIMAL(10,2),
  created_at DATETIME,
  INDEX idx_user (user_id),
  INDEX idx_created (created_at)
);
```

**查询**：
```sql
SELECT COUNT(*) FROM orders;
```

**执行计划**：
| type | key | rows | Extra |
|------|-----|------|-------|
| index | idx_user | 1000000 | NULL |

**解读**：
- 使用 secondary index（idx_user）
- 全索引扫描，但只读索引页
- 比全表扫描快（索引比数据小）

**优化**：
```sql
-- 方法 1：保持现状（已最优）
-- 方法 2：缓存计数（应用层）
-- 方法 3：使用汇总表
```

### 场景 2: DISTINCT COUNT

**查询**：
```sql
SELECT COUNT(DISTINCT user_id) FROM orders;
```

**执行计划**：
| type | key | rows | Extra |
|------|-----|------|-------|
| index | idx_user | 1000000 | Using index for group-by |

**解读**：
- 使用 idx_user 索引
- `Using index for group-by` 表示使用索引去重
- 仍然需要临时表存储去重结果

**优化方案 1：索引优化**
```sql
-- 确保有 user_id 的索引
ALTER TABLE orders ADD INDEX idx_user (user_id);

-- 或者使用联合索引
ALTER TABLE orders ADD INDEX idx_user_amount (user_id, amount);
```

**优化方案 2：近似计数**
```sql
-- 使用 COUNT(DISTINCT) 的近似值
-- 如果允许误差，可以采样
SELECT COUNT(*) * 100 / COUNT(DISTINCT id) * COUNT(DISTINCT user_id) 
FROM orders TABLESAMPLE SYSTEM (1);
```

**优化方案 3：预聚合表**
```sql
-- 创建汇总表
CREATE TABLE user_order_summary (
  user_id INT PRIMARY KEY,
  order_count INT
);

-- 定期更新
INSERT INTO user_order_summary (user_id, order_count)
SELECT user_id, COUNT(*) FROM orders GROUP BY user_id
ON DUPLICATE KEY UPDATE order_count = VALUES(order_count);

-- 查询
SELECT SUM(order_count) FROM user_order_summary;
```

### 场景 3: GROUP BY COUNT

**查询**：
```sql
SELECT user_id, COUNT(*) AS cnt 
FROM orders 
GROUP BY user_id 
ORDER BY cnt DESC 
LIMIT 10;
```

**执行计划**：
| type | key | rows | Extra |
|------|-----|------|-------|
| index | idx_user | 1000000 | Using index; Using temporary; Using filesort |

**解读**：
- 使用 idx_user 索引
- `Using temporary`：需要临时表分组
- `Using filesort`：需要排序

**优化方案 1：索引优化**
```sql
-- 确保 user_id 有索引
ALTER TABLE orders ADD INDEX idx_user (user_id);
```

**优化方案 2：子查询分页**
```sql
-- 先分组，再排序
SELECT user_id, cnt FROM (
  SELECT user_id, COUNT(*) AS cnt 
  FROM orders 
  GROUP BY user_id
) t 
ORDER BY cnt DESC 
LIMIT 10;
```

**优化方案 3：限制数据范围**
```sql
-- 只统计最近的数据
SELECT user_id, COUNT(*) AS cnt 
FROM orders 
WHERE created_at >= '2024-01-01'
GROUP BY user_id 
ORDER BY cnt DESC 
LIMIT 10;
```

---

## Contrast: COUNT 优化方案对比

| 场景 | 方案 | 优点 | 缺点 |
|------|------|------|------|
| 全表 COUNT | 索引扫描 | 快，简单 | 实时性差 |
| 全表 COUNT | 缓存计数 | 极快 | 需要维护一致性 |
| 全表 COUNT | 汇总表 | 快，可维护 | 需要定期更新 |
| DISTINCT COUNT | 索引优化 | 快 | 仍有临时表开销 |
| DISTINCT COUNT | 近似计数 | 极快 | 有误差 |
| DISTINCT COUNT | 汇总表 | 快，可维护 | 需要定期更新 |
| GROUP BY COUNT | 索引优化 | 快 | 仍有临时表开销 |
| GROUP BY COUNT | 子查询分页 | 可分页 | 代码复杂 |
| GROUP BY COUNT | 汇总表 | 快，可维护 | 需要定期更新 |

---

## Self-explanation Prompts

1. **为什么 COUNT(*) 比 COUNT(字段) 快？**
   - COUNT(*) 可以使用索引优化
   - COUNT(字段) 需要读取字段值，判断是否为 NULL

2. **COUNT(DISTINCT) 为什么慢？**
   - 需要临时表或内存去重
   - 数据量大时性能差

3. **GROUP BY COUNT 的优化方法？**
   - 确保 GROUP BY 字段有索引
   - 使用子查询分页
   - 使用汇总表

4. **什么时候使用汇总表？**
   - 查询频繁
   - 数据量大
   - 可以接受延迟

---

## Completion Task

**填空**：

| COUNT 类型 | 是否使用索引 | 是否需要临时表 |
|------------|--------------|----------------|
| COUNT(*) | ____ | ____ |
| COUNT(字段) | ____ | ____ |
| COUNT(DISTINCT 字段) | ____ | ____ |
| COUNT(*) GROUP BY 字段 | ____ | ____ |

---

## Independent Task

**场景：电商统计**

表结构：
```sql
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  product_id INT,
  amount DECIMAL(10,2),
  status VARCHAR(20),
  created_at DATETIME,
  INDEX idx_user (user_id),
  INDEX idx_status (status),
  INDEX idx_created (created_at)
);
```

**任务**：查询每个状态的订单数

```sql
SELECT status, COUNT(*) AS cnt 
FROM orders 
GROUP BY status 
ORDER BY cnt DESC;
```

**问题**：
1. 这个查询的性能瓶颈是什么？
2. 如何优化？

**不要查阅答案前，写下你的分析**：

---

## Feedback

见 `answers/16-count-optimization.md`

---

## Retry

**新场景：大表 DISTINCT COUNT**

```sql
-- orders 表 1000 万行
-- user_id 有 100 万个不同值

SELECT COUNT(DISTINCT user_id) FROM orders;
```

**问题**：
1. 这个查询为什么慢？
2. 如何优化？

---

## Exit Ticket

1. `COUNT(*)` 和 `COUNT(字段)` 的区别？（答案：COUNT(*) 统计所有行，COUNT(字段) 统计非 NULL 行）

2. `COUNT(DISTINCT)` 为什么慢？（答案：需要临时表或内存去重）

3. GROUP BY COUNT 的优化方法？（答案：确保字段有索引，使用子查询分页，使用汇总表）