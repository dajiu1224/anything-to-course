# 答案文件: Module 1 课时 04 — JOIN 优化

| 字段 | 值 |
|------|-----|
| module | M1 |
| lesson | L4 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 14-join-optimization-answers.json |


---

## Learner Attempt 答案

1. **NLJ（Nested Loop Join）**：
   - 嵌套循环连接
   - 从驱动表读取一行，通过被驱动表索引查找匹配行
   - 适合驱动表小、被驱动表有索引的场景

2. **BNL（Block Nested Loop）**：
   - 块嵌套循环连接
   - 将驱动表数据加载到 join buffer，扫描被驱动表匹配
   - 适合驱动表中等大小、被驱动表无索引的场景

3. **驱动表选择错误的场景**：
   - 大表作为驱动表
   - 驱动表过滤性差
   - 被驱动表有索引但未被利用

4. **JOIN 优化方法**：
   - 小表驱动大表
   - 确保被驱动表有索引
   - 添加合适索引
   - 使用 STRAIGHT_JOIN 强制顺序

---

## Completion Task 答案

1. 驱动表是：**customers**
2. 被驱动表是：**orders**
3. 驱动表的访问类型：**ref**（索引等值匹配）
4. 被驱动表的访问类型：**ref**（索引等值匹配）
5. 总 IO 估算：驱动表行数 + 驱动表行数 × 被驱动表索引查找代价 ≈ **100 + 100 × 1 = 101**（假设 city='Beijing' 有 100 个客户）

---

## Independent Task 答案

### JOIN 顺序分析

**优化器可能的顺序**：
1. 先过滤 users（status=1），再 JOIN orders
2. 先过滤 products（category='Electronics'），再 JOIN orders
3. 最终 JOIN users

**推荐顺序**：`users → orders → products`
- users 先过滤（status=1）
- orders 通过 user_id 索引 JOIN
- products 通过 product_id 索引 JOIN

### 索引检查
| 表 | 字段 | 索引 | 是否足够 |
|----|------|------|----------|
| users | status | idx_status | ✅ |
| orders | user_id | idx_user | ✅ |
| products | category | idx_category | ✅ |
| orders | product_id | 无 | ❌ |

**问题**：orders.product_id 没有索引，JOIN products 时需要全表扫描

### 优化建议

```sql
-- 添加 product_id 索引
ALTER TABLE orders ADD INDEX idx_product (product_id);

-- 或者调整查询顺序
SELECT u.*, o.*, p.*
FROM products p
INNER JOIN orders o ON o.product_id = p.id
INNER JOIN users u ON u.id = o.user_id
WHERE u.status = 1 AND p.category = 'Electronics';
```

---

## Retry 答案

### 性能问题

1. **全表扫描驱动表**：users 100 万行
2. **大量回表**：orders 500 万行，每行通过 user_id 索引查找
3. **IO 量巨大**：100 万次索引查找

### 优化方案

**方案 1：添加 status 索引**
```sql
ALTER TABLE users ADD INDEX idx_status (status);
```

**方案 2：分批处理**
```sql
-- 按 user_id 范围分批
SELECT u.*, o.*
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE u.status = 1 AND u.id BETWEEN 1 AND 10000;
```

**方案 3：聚合优化**
```sql
-- 如果只需要统计，不需要详细数据
SELECT u.id, COUNT(*) AS cnt, SUM(o.amount) AS total
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE u.status = 1
GROUP BY u.id;
```

---

## Exit Ticket 答案

1. NLJ：Nested Loop Join
2. BNL：Block Nested Loop
3. 小表驱动大表

---

## 自解释参考答案

1. **NLJ 比 BNL 快**：
   - NLJ 利用索引，O(log n)
   - BNL 全表扫描，O(n)

2. **STRAIGHT_JOIN 使用时机**：
   - 优化器选择错误的驱动表
   - 你知道更优的 JOIN 顺序

3. **被驱动表索引重要性**：
   - 没有索引时，每次驱动表行都需要全表扫描
   - 有索引时，每次查找是 O(log n)

4. **join_buffer 作用**：
   - 缓存驱动表数据
   - 减少被驱动表扫描次数