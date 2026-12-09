# 答案文件: Module 1 课时 03 — 分页查询优化

| 字段 | 值 |
|------|-----|
| module | M1 |
| lesson | L3 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 13-pagination-optimization-answers.json |


---

## Learner Attempt 答案

### 传统分页慢的原因

1. 扫描 50010 行索引（user_id=100 且 created_at 符合条件的所有行）
2. 需要 filesort（created_at DESC）
3. 跳过前 50000 行
4. 只返回最后 10 行

### 优化方案

**游标分页**：
```sql
-- 假设上一页最后一条记录的 created_at = '2024-01-15 10:00:00'
SELECT * FROM orders 
WHERE user_id = 100 AND created_at < '2024-01-15 10:00:00'
ORDER BY created_at DESC 
LIMIT 10;
```

**子查询分页**：
```sql
SELECT o.* FROM orders o
INNER JOIN (
  SELECT id FROM orders 
  WHERE user_id = 100 
  ORDER BY created_at DESC 
  LIMIT 50000, 10
) t ON o.id = t.id;
```

---

## Completion Task 答案

1. 这个查询慢的原因是：**需要扫描并跳过 1500 行（offset=1500）**

2. 游标分页的 WHERE 条件：
   ```sql
   WHERE price BETWEEN 100 AND 500 
     AND (price, created_at) > (上一页最后的价格, 上一页最后的时间)
   ORDER BY price ASC, created_at DESC 
   LIMIT 15
   ```

3. 索引 `idx_price_created` 能用上吗？**是**（但 created_at DESC 需要调整顺序）

**注意**：索引顺序应该是 `(price, created_at DESC)` 才能完全利用有序性。

---

## Independent Task 答案

### 传统分页慢的原因

- 需要扫描 50020 行
- 需要 filesort（score DESC）
- 无法利用索引有序性（索引是 `(author_id, score)`，但 score 是降序）

### 游标分页方案

```sql
-- 假设上一页最后 score = 4.5, id = 1000
SELECT * FROM articles 
WHERE author_id = 100 
  AND (score, id) < (4.5, 1000)
ORDER BY score DESC, id DESC 
LIMIT 20;
```

**索引优化**：
```sql
-- 调整索引顺序，支持降序
INDEX idx_author_score_desc (author_id, score DESC, id DESC)
```

### 支持跳页的方案

**方案 1：限制最大页码**
```sql
SELECT * FROM articles 
WHERE author_id = 100 
ORDER BY score DESC 
LIMIT 1000, 20;  -- 最多 50 页
```

**方案 2：缓存游标**
- 第一次查询时，缓存每 10 页的游标值
- 用户跳页时，从最近的游标开始

**方案 3：使用游标 API**
```
GET /articles?author_id=100&cursor=4.5_1000&limit=20
```

---

## Retry 答案

1. **传统分页慢的原因**：
   - 需要扫描 200010 行
   - created_at ASC 与索引顺序一致，但 offset 太大

2. **游标分页实现（升序）**：
   ```sql
   -- 上一页最后 created_at = '2024-01-01 10:00:00', id = 1000
   SELECT * FROM comments 
   WHERE post_id = 100 
     AND (created_at, id) > ('2024-01-01 10:00:00', 1000)
   ORDER BY created_at ASC, id ASC 
   LIMIT 10;
   ```

3. **显示评论总数的优化**：
   ```sql
   -- 单独查询总数（小表很快）
   SELECT COUNT(*) FROM comments WHERE post_id = 100;
   ```

   或者使用近似值：
   ```sql
   -- 用 INFORMATION_SCHEMA 获取近似行数
   SELECT table_rows FROM INFORMATION_SCHEMA.TABLES 
   WHERE table_name = 'comments';
   ```

---

## Exit Ticket 答案

1. 传统分页慢的原因：需要扫描并跳过 offset 行
2. 游标分页核心：记住上一页最后记录的游标值
3. 游标分页限制：无法跳页，只能顺序翻页

---

## 自解释参考答案

1. **LIMIT offset, size 慢的原因**：
   - MySQL 实现：扫描 offset + size 行 → 排序 → 跳过 offset 行 → 返回 size 行
   - offset 越大，扫描越多

2. **游标分页为什么快**：
   - 通过游标定位，直接扫描目标行
   - 扫描行数 = 返回行数（忽略索引扫描）
   - 无 filesort

3. **游标分页限制**：
   - 无法跳页（只能顺序翻页）
   - 需要记住上一页的游标值
   - 游标值可能变化（数据更新）

4. **支持跳页的方案**：
   - 限制最大页码
   - 缓存游标（每 N 页存一个）
   - 使用 Elasticsearch 等搜索引擎