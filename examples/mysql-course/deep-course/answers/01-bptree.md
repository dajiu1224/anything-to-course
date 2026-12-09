# 答案文件: 课时 01 — B+Tree 与索引结构

| 字段 | 值 |
|------|-----|
| module | M0 |
| lesson | L1 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 01-bptree-answers.json |

> **规则**：先完成课时中的所有任务，再打开此文件。  
> 看答案前没有完成尝试 = 白学一遍。

---

## Hook 分析答案

**可能还缺什么？**

加了索引 `idx_user_status (user_id, status)` 后查询仍慢，常见原因：

1. **数据量问题**：即使走了索引，如果 user_id=1001 对应 50 万条记录，回表 50 万次仍然很慢
2. **统计信息过时**：优化器统计信息不准确，误判全表扫描更快
3. **索引没有覆盖 SELECT \***：SELECT \* 触发大量回表
4. **还没生效**：DDL 执行中，或从库延迟

**关键教训**：加索引后仍慢，第一步应看 `EXPLAIN` 确认 `type` 和 `rows`，不是盲目加索引。

---

## 诊断测试答案

1. **B** — 通过主键索引的 B+Tree 二分查找
2. **C** — name + 主键 id（二级索引叶子节点存索引字段值 + 主键，不存完整行）
3. **B** — 覆盖索引扫描，无需回表（`Using index` 是覆盖索引，不只是"用了索引"）
4. **B** — 前缀通配 `%abc` 无法确定查找起点，B+Tree 无从二分
5. **不能**：联合索引 `(a, b, c)` 中 b 是范围查询，c 在 b 的范围查询之后，无法使用索引过滤（但 b 本身可以用）

---

## Learner Attempt 答案

**查找路径（id=3）**：
1. 从 B+Tree 根节点开始
2. 比较键值，确定下探方向
3. 递归直至叶子节点
4. 叶子节点直接返回完整行（聚簇索引叶子节点存完整行）

**无索引时**：MySQL 需要全表扫描，读取所有数据页（即使只需要 1 行）

---

## Completion Task 答案

4. 叶子节点直接返回 **主键 id**（二级索引叶子存 `(user_id, created_at, id)`，不含 `amount`）
5. 是否需要回表？**是** — 需要用 id 回主键索引获取 `amount`

**重要推论**：如果把查询改为 `SELECT user_id, created_at FROM orders WHERE user_id = 100 AND created_at > '2024-01-01'`，就是覆盖索引，不需要回表。

---

## Independent Task 答案

### 推荐索引设计

```sql
INDEX idx_user_status_time (user_id, status, created_at)
```

**设计理由**：

1. `user_id` 在最前：等值过滤，大幅缩小扫描范围
2. `status` 在中间：等值过滤 `status='PAID'`，进一步缩小
3. `created_at` 在最后：范围过滤 + ORDER BY 利用有序性

**为什么不避免回表**：SELECT \* 包含所有字段，索引里没有 amount 等字段，必然回表。

**如果想完全避免回表**：
```sql
-- 改写查询
SELECT id, user_id, status, created_at, amount FROM orders ...
-- 并建索引
INDEX idx_cover (user_id, status, created_at, amount)
```

**为什么能优化 ORDER BY**：
- 索引 `(user_id, status, created_at)` 在 user_id=1001 AND status='PAID' 过滤后，剩余结果的 created_at 在索引中已是有序的
- 利用 `Backward index scan`（MySQL 8.0+）支持 `ORDER BY created_at DESC`，不需要额外排序（无 filesort）

### 常见错误

**错误方案**：`INDEX idx_created_user (created_at, user_id, status)`
- 范围字段 created_at 在最前，user_id 和 status 的等值条件无法充分缩小范围
- 违反"等值在前，范围在后"原则

---

## Retry 答案

**会走索引**：`IN (1, 2, 3)` 本质是多个等值查询，MySQL 会走索引

**但可能性能差**：
- user_id=1 对应 10000 行，user_id=2 对应 8000 行
- 总命中约 18000 行，每行需要回表
- 全表可能更快

**数据量 100 万行时**：
- 大概率走索引（命中率低时，索引 + 回表 < 全表扫描）
- 用 `EXPLAIN` 确认 `type` 是 `range` 还是 `ALL`

**核心原则**：优化器根据 cost（扫描行数 × IO 代价）决定是否走索引，不是"有索引就走"。

---

## 自解释参考答案

1. **聚簇索引存完整行的原因**：
   - 主键是每行数据的唯一标识，聚簇索引就是数据本身
   - 如果聚簇索引也只存主键，就需要另一个地方存数据，增加一次间接寻址
   - 代价：每张表只能有一个聚簇索引；数据物理顺序就是主键顺序

2. **B+Tree 叶子链表加速范围查询**：
   - 找到 age=20 的叶子节点后，沿链表向右扫描到 age=30 即可
   - 无序存储时，age=25 的行可能在磁盘任意位置，需要全表扫描

3. **回表为什么是随机 IO**：
   - 二级索引的 id 值是按索引字段排序的（如按 email 排序）
   - 对应主键的物理位置是随机分散的（如 id=5, id=100, id=23 顺序不一）
   - 随机 IO 比顺序 IO 慢 100~1000 倍（磁头寻道时间）

4. **UUID 主键的问题**：
   - UUID 是随机值，新插入的行在 B+Tree 中位置随机
   - 频繁触发**页分裂**（page split）：满页需要分成两页并移动数据
   - 页碎片化导致更多磁盘 IO
   - 推荐：使用自增 INT/BIGINT，或有序 UUID（如 UUIDv7）