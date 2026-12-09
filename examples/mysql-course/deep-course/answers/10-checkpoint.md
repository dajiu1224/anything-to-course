# 答案文件: Module 1 模块检查点

| 字段 | 值 |
|------|-----|
| module | M1 |
| lesson | L99 |
| type | checkpoint |
| 题量 | 15 |
| JSON对应文件 | 10-checkpoint-answers.json |


---

## 1. 自由回忆参考答案

1. **覆盖索引**：索引包含查询所需所有字段，无需回表。优势：减少 IO，性能高。

2. **索引下推（ICP）**：在索引层过滤条件，减少回表次数。只能用于二级索引。

3. **游标分页**：记住上一页最后记录的游标值，下一页从这个值之后开始。避免深分页。

4. **JOIN 算法**：
   - NLJ（Nested Loop Join）：嵌套循环，驱动表一行行扫描
   - BNL（Block Nested Loop）：块嵌套循环，驱动表加载到 join buffer

5. **IN vs EXISTS**：
   - IN：小表驱动大表，子查询先执行
   - EXISTS：主查询驱动，每次主查询一行，检查子查询是否存在

---

## 2. 覆盖索引设计参考答案

### 题目 1

1. **当前索引是覆盖索引吗**？**不是**
   - 索引 `idx_category_price (category, price)` 不包含 `name` 字段
   - 查询需要 `name`，必须回表

2. **覆盖索引设计**：
   ```sql
   INDEX idx_cover (category, price, name, id)
   ```

3. **为什么 name 影响覆盖索引**？
   - SELECT `name` 必须在索引中才能覆盖
   - 索引字段越多，索引越大，写入越慢

### 题目 2

1. **能设计覆盖索引吗**？**很难**
   - `COUNT(*)` 和 `SUM(amount)` 是聚合函数
   - 需要扫描所有符合条件的行
   - 无法通过索引直接得到聚合结果

2. **优化方案**：
   ```sql
   -- 方案 1：索引优化
   INDEX idx_status_created_user (status, created_at, user_id, amount)
   -- 索引包含所有 WHERE 和 GROUP BY 字段，以及 SUM 字段
   
   -- 方案 2：预聚合表
   CREATE TABLE daily_user_summary (
     user_id INT,
     day DATE,
     cnt INT,
     total DECIMAL(10,2),
     PRIMARY KEY (user_id, day)
   );
   
   -- 方案 3：限制查询范围
   SELECT ... LIMIT 1000;  -- 限制返回行数
   ```

---

## 3. 索引下推分析参考答案

### 分析

1. **ICP 能优化的字段**：`age`, `city`
   - 这两个字段在索引中
   - ICP 可以在索引层过滤

2. **为什么不能优化 LIKE '%Zhang%'**？
   - 后缀匹配无法确定起始点
   - 只能扫描所有 name 以 'Zhang' 开头的记录

3. **如果查询改为 `SELECT name, age, city`**？
   - 是覆盖索引！完全不回表
   - 性能最优

---

## 4. 分页优化参考答案

### 题目 1

1. **为什么慢**？
   - 需要扫描并跳过 500000 行
   - 无论返回多少行，都要扫描这么多数据

2. **优化方案**：
   ```sql
   -- 方案 1：游标分页
   SELECT * FROM orders WHERE id > 上一页最后的id LIMIT 10;
   
   -- 方案 2：子查询分页
   SELECT o.* FROM orders o
   INNER JOIN (
     SELECT id FROM orders LIMIT 500000, 10
   ) t ON o.id = t.id;
   ```

### 题目 2

1. **性能瓶颈**：
   - 需要扫描 50020 行
   - 需要 filesort（score DESC）
   - SELECT \* 需要回表

2. **优化方案**：
   ```sql
   -- 方案 1：索引优化
   INDEX idx_author_score_desc (author_id, score DESC, id DESC)
   -- 支持降序索引（MySQL 8.0+）
   
   -- 方案 2：游标分页
   SELECT * FROM articles 
   WHERE author_id = 100 
     AND (score, id) < (上一页最后的score, 上一页最后的id)
   ORDER BY score DESC, id DESC LIMIT 20;
   
   -- 方案 3：只查询需要的字段
   SELECT id, title, score FROM articles WHERE ...
   ```

---

## 5. JOIN 优化参考答案

### 分析

1. **驱动表**：users
   - users 表有 WHERE 条件 `u.name = 'Zhang'`
   - 过滤后行数少

2. **性能**：
   - users 表 100 行
   - 假设 name = 'Zhang' 的有 10 行
   - NLJ 执行 10 次索引查找
   - 性能很好

3. **优化**：
   - 如果 users 表很大，考虑在 name 上建索引
   - 确保 orders.user_id 有索引

---

## 6. IN vs EXISTS 参考答案

### 分析

1. **哪个更快**：EXISTS 通常更快
   - EXISTS：主查询驱动，每次检查一行
   - IN：需要先执行子查询，获取所有 user_id

2. **为什么**：
   - EXISTS 可以利用相关子查询的优化
   - IN 需要构建临时结果集

3. **如何验证**：
   ```sql
   EXPLAIN SELECT * FROM users WHERE id IN (SELECT user_id FROM orders WHERE amount > 100);
   EXPLAIN SELECT * FROM users WHERE EXISTS (SELECT 1 FROM orders WHERE user_id = users.id AND amount > 100);
   
   -- 对比执行时间
   -- 使用 SQL_NO_CACHE 避免缓存影响
   SELECT SQL_NO_CACHE * FROM users WHERE ...
   ```

---

## 自解释参考答案

1. **覆盖索引定义**：索引包含查询所需所有字段，无需回表

2. **ICP 工作原理**：在索引层过滤条件，减少回表次数

3. **游标分页核心思想**：记住上一页最后的游标值，下一页从这个值之后开始

4. **IN vs EXISTS**：
   - IN：小表驱动大表
   - EXISTS：主查询驱动