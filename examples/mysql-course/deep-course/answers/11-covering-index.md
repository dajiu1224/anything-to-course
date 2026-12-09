# 答案文件: Module 1 课时 01 — 覆盖索引

| 字段 | 值 |
|------|-----|
| module | M1 |
| lesson | L1 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 11-covering-index-answers.json |


---

## Learner Attempt 答案

1. **当前索引能加速吗**？是的，`idx_category` 能过滤 category
2. **需要回表吗**？需要，SELECT `name, price` 不在索引中
3. **覆盖索引设计**：
   ```sql
   INDEX idx_category_name_price (category, name, price)
   ```
   或者如果 name 可能重复：
   ```sql
   INDEX idx_category_name_price_id (category, name, price, id)
   ```

---

## Completion Task 答案

1. 当前索引 `idx_status` 是覆盖索引吗？**否**
2. 理由：**SELECT 字段 `id, name, email` 不在索引中**
3. 覆盖索引：`INDEX idx_status_id_name_email (status, id, name, email)`
4. email 字段能用 LIKE 'a%' 吗？**是**（前缀匹配可用）

---

## Independent Task 答案

### 查询 1 索引
```sql
INDEX idx_cat_price_id_name (category, price, id, name)
```
- `category` 等值过滤
- `price` 范围过滤 + ORDER BY 利用有序性
- `id, name` 覆盖 SELECT 字段

### 查询 2 索引
```sql
INDEX idx_brand_score_id_name (brand, score, id, name)
```
- `brand` 等值过滤
- `score` 范围过滤 + ORDER BY DESC（MySQL 8.0 支持降序索引）
- `id, name` 覆盖 SELECT 字段

### 索引平衡建议

**方案 A：合并索引**（如果两个查询都很频繁）
```sql
-- 优先满足查询 1（更复杂）
INDEX idx_cat_brand_price_score_id_name (category, brand, price, score, id, name, brand)

-- 查询 2 需要调整
SELECT id, name, brand, score FROM products 
WHERE brand = 'Apple' AND score > 4.5 
ORDER BY score DESC
-- 可能用 idx_cat_brand_price_score_id_name 的前缀
```

**方案 B：两个索引**
```sql
INDEX idx_category_price (category, price, id, name)
INDEX idx_brand_score (brand, score, id, name)
```
- 更多磁盘空间
- 更慢的写入性能
- 但每个查询都能用最优索引

**建议**：如果查询 1 是主流量，用方案 A；如果两者相当，用方案 B。

---

## Retry 答案

1. **当前索引能用上吗**？是的
   - `idx_user_time (user_id, login_time)` 的两个字段都在 WHERE 中
   - 但 login_time 是范围查询，user_id 在它之前

2. **能用覆盖索引吗**？可以
   ```sql
   INDEX idx_user_time_count (user_id, login_time)
   ```
   - GROUP BY `user_id` 在索引中
   - COUNT(*) 可以用覆盖索引（InnoDB 优化）

3. **GROUP BY 能利用有序性吗**？是的
   - `user_id` 在索引最前，已排序
   - MySQL 可以顺序扫描完成分组，无需临时表

**注意**：如果查询改为 `SELECT user_id, COUNT(*) ... GROUP BY user_id ORDER BY COUNT(*) DESC`，则需要临时表排序。

---

## Exit Ticket 答案

1. 覆盖索引：索引包含查询所有字段，无需回表
2. `Extra: Using index`：覆盖索引扫描
3. `SELECT *` 一般不能用覆盖索引（字段太多）

---

## 自解释参考答案

1. **覆盖索引避免回表的原因**：
   - 二级索引叶子节点存储索引字段值 + 主键
   - 如果 SELECT 的所有字段都在索引中，直接从叶子节点返回
   - 无需通过主键再次查询

2. **`SELECT *` 不适合覆盖索引**：
   - 字段太多，索引会非常大
   - TEXT/BLOB 等大字段无法放入二级索引
   - 索引维护成本过高

3. **覆盖索引的代价**：
   - 占用更多磁盘空间
   - 写入时需要更新更多索引
   - 过多索引可能导致优化器选择困难

4. **索引字段顺序重要性**：
   - 遵循最左前缀原则
   - 等值条件字段在前，范围字段在后
   - ORDER BY 的字段顺序要与索引一致