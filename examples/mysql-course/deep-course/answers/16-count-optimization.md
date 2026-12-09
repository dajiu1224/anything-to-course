# 答案文件: Module 1 课时 06 — COUNT 优化

| 字段 | 值 |
|------|-----|
| module | M1 |
| lesson | L6 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 16-count-optimization-answers.json |


---

## Learner Attempt 答案

1. **COUNT(*) vs COUNT(字段)**：
   - COUNT(*) 统计所有行数，InnoDB 优化使用最小索引扫描
   - COUNT(字段) 统计字段非 NULL 的行数，必须读取字段值

2. **COUNT(DISTINCT) 执行原理**：
   - 扫描索引
   - 对每个值进行去重
   - 统计去重后的数量
   - 需要临时表或内存去重

3. **GROUP BY COUNT 优化方法**：
   - 确保 GROUP BY 字段有索引
   - 使用子查询分页
   - 使用汇总表

---

## Completion Task 答案
| COUNT 类型 | 是否使用索引 | 是否需要临时表 |
|------------|--------------|----------------|
| COUNT(*) | **是** | **否** |
| COUNT(字段) | **可能** | **可能** |
| COUNT(DISTINCT 字段) | **是** | **是** |
| COUNT(*) GROUP BY 字段 | **是** | **是** |

---

## Independent Task 答案

### 查询分析

**查询**：
```sql
SELECT status, COUNT(*) AS cnt 
FROM orders 
GROUP BY status 
ORDER BY cnt DESC;
```

**执行计划**：
| type | key | rows | Extra |
|------|-----|------|-------|
| index | idx_user | 1000000 | Using index; Using temporary; Using filesort |

**性能瓶颈**：
1. **临时表**：需要临时表分组
2. **排序**：需要 filesort
3. **全索引扫描**：扫描所有索引项

### 优化方案

**方案 1：确保 status 有索引**
```sql
ALTER TABLE orders ADD INDEX idx_status (status);
```

**方案 2：使用汇总表**
```sql
-- 创建汇总表
CREATE TABLE order_status_summary (
  status VARCHAR(20) PRIMARY KEY,
  count INT
);

-- 定期更新
INSERT INTO order_status_summary (status, count)
SELECT status, COUNT(*) FROM orders GROUP BY status
ON DUPLICATE KEY UPDATE count = VALUES(count);

-- 查询
SELECT status, count FROM order_status_summary ORDER BY count DESC;
```

**方案 3：限制查询范围**
```sql
-- 只统计最近的数据
SELECT status, COUNT(*) AS cnt 
FROM orders 
WHERE created_at >= '2024-01-01'
GROUP BY status 
ORDER BY cnt DESC;
```

**方案 4：使用物化视图（MySQL 8.0+）**
```sql
-- 创建视图（需要应用层维护）
CREATE MATERIALIZED VIEW order_status_summary AS
SELECT status, COUNT(*) AS cnt 
FROM orders 
GROUP BY status;
```

---

## Retry 答案

### 查询分析

**问题**：
1. **临时表去重**：需要临时表存储 100 万个 user_id
2. **内存不足**：可能使用磁盘临时表
3. **IO 次数多**：全索引扫描 1000 万行

### 优化方案

**方案 1：汇总表**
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
SELECT COUNT(*) FROM user_order_summary;
```

**方案 2：近似计数**
```sql
-- 使用采样
SELECT COUNT(*) * 100 / COUNT(DISTINCT id) * COUNT(DISTINCT user_id) 
FROM orders TABLESAMPLE SYSTEM (1);

-- 或者使用 Redis 等外部存储
```

**方案 3：分批处理**
```sql
-- 按 user_id 范围分批
SELECT COUNT(DISTINCT user_id) FROM orders WHERE user_id BETWEEN 1 AND 100000;
SELECT COUNT(DISTINCT user_id) FROM orders WHERE user_id BETWEEN 100001 AND 200000;
-- ...
```

---

## Exit Ticket 答案

1. COUNT(*) vs COUNT(字段)：COUNT(*) 统计所有行，COUNT(字段) 统计非 NULL 行
2. COUNT(DISTINCT) 慢：需要临时表或内存去重
3. GROUP BY COUNT 优化：确保字段有索引，使用子查询分页，使用汇总表

---

## 自解释参考答案

1. **COUNT(*) 比 COUNT(字段) 快**：
   - COUNT(*) 可以使用索引优化
   - COUNT(字段) 需要读取字段值，判断是否为 NULL

2. **COUNT(DISTINCT) 慢**：
   - 需要临时表或内存去重
   - 数据量大时性能差

3. **GROUP BY COUNT 优化**：
   - 确保字段有索引
   - 使用子查询分页
   - 使用汇总表

4. **使用汇总表的时机**：
   - 查询频繁
   - 数据量大
   - 可以接受延迟