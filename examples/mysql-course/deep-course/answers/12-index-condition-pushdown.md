# 答案文件: Module 1 课时 02 — 索引下推（ICP）

| 字段 | 值 |
|------|-----|
| module | M1 |
| lesson | L2 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 12-index-condition-pushdown-answers.json |


---

## Learner Attempt 答案

1. **为什么加了联合索引还是慢**？
   - 虽然有索引 `(name, age)`，但 `SELECT *` 需要回表
   - name LIKE 'Li%' 可能匹配大量记录（10 万行）
   - 10 万次回表代价很高

2. **没有 ICP 时**：
   - 扫描索引找到所有 name LIKE 'Li%' 的索引项
   - 提取 10 万个主键 id
   - 回表 10 万次获取完整行
   - 在 server 层过滤 age = 22

3. **有 ICP 时**：
   - 扫描索引时，age 在索引中
   - 在索引层过滤 age = 22
   - 只对满足条件的记录回表
   - 假设 age = 22 的比例是 10%，回表次数降为 1 万次

---

## Completion Task 答案

1. ICP 能用在哪个字段上？**status**
   - status 是等值条件，在索引第一位置
   - ICP 可以直接在索引层过滤

2. 不能用在哪个字段上？**created_at**
   - created_at 是范围条件 `> '2024-01-01'`
   - 在索引中 status 之后，范围查询后索引有序性被打断
   - ICP 无法在索引层过滤范围字段

3. `Extra` 会显示：**Using index condition**
   - 表示 ICP 生效
   - 但只优化了 status 字段

---

## Independent Task 答案

### 当前索引使用分析

索引：`idx_category_brand_price (category, brand, price)`
| 字段 | 条件 | 能否用索引 | ICP 能否优化 |
|------|------|------------|--------------|
| category | = '手机' | ✅ 等值匹配 | ✅ |
| brand | LIKE 'Xiaomi%' | ✅ 前缀匹配 | ✅ |
| price | BETWEEN 1000 AND 5000 | ✅ 范围匹配 | ✅ |
| stock | > 0 | ❌ 不在索引中 | ❌ |

### ICP 优化说明

- **status, brand, price** 都在索引中，可以用 ICP
- 在索引层过滤这三个条件，减少回表
- stock > 0 需要回表后在 server 层过滤

### 索引优化方案

**方案 1：添加 stock 到索引**
```sql
INDEX idx_optimized (category, brand, price, stock)
```
- 覆盖所有 WHERE 条件
- 但 SELECT * 仍需要回表

**方案 2：覆盖索引（如果查询字段固定）**
```sql
INDEX idx_cover (category, brand, price, stock, id, name, price)
-- 或者
INDEX idx_cover (category, brand, price, stock, id, name, brand, price, stock)
```

**方案 3：调整索引顺序**
```sql
INDEX idx_reordered (category, brand, stock, price)
-- 将等值条件放前，范围条件放后
```

---

## Retry 答案

1. **ICP 能用在哪个字段**？**user_id**
   - user_id 是等值条件，在索引最前
   - 可以在索引层过滤

2. **为什么 content 无法用 ICP**？
   - content 不在索引中
   - ICP 只能优化索引中包含的字段

3. **如果查询改为 `SELECT user_id, action`**？
   - 就是覆盖索引！
   - 完全不回表
   - 性能最优

---

## Exit Ticket 答案

1. ICP 全称：Index Condition Pushdown
2. `Using index condition`：索引下推优化
3. 聚簇索引叶子节点已是完整行，无需下推

---

## 自解释参考答案

1. **为什么 ICP 只能用于二级索引**：
   - 聚簇索引（主键索引）的叶子节点存储完整行数据
   - 二级索引的叶子节点存储索引字段 + 主键
   - ICP 的目的是在回表前过滤，聚簇索引已经是完整行，无需下推

2. **`Using index condition` vs `Using where`**：
   - `Using index condition`：在索引层过滤，减少回表
   - `Using where`：在 server 层过滤，需要先回表

3. **ICP 一定更快吗**：
   - 不一定，如果过滤后仍需大部分回表，收益小
   - 但如果过滤率高（如 10% 甚至更低），收益显著

4. **为什么后缀匹配无法用 ICP**：
   - B+Tree 索引是有序的
   - `LIKE '%abc'` 无法确定起始点
   - 只能全索引扫描，无法利用 ICP