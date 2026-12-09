# 课时 01: B+Tree 与索引结构

## Hook: 一个慢查询的真相

你接到一个报警：`SELECT * FROM orders WHERE user_id = 1001 AND status = 'PAID'` 从原来的 2ms 变成了 800ms。

DBA 查看 `EXPLAIN` 发现 `type: ALL`（全表扫描），建议你加索引。你加了：

```sql
ALTER TABLE orders ADD INDEX idx_user_status (user_id, status);
```

但查询仍然慢。为什么？

**在继续前，写下你的分析**：
1. 还缺少什么条件？
2. 可能是索引设计问题还是其他原因？

---

## Learner Attempt: 索引查找过程

假设有一张用户表，主键是自增 `id`，数据如下：

| id | name | age |
|----|------|-----|
| 1  | Alice | 25 |
| 2  | Bob   | 30 |
| 3  | Carol | 28 |
| 4  | David | 22 |
| 5  | Eve   | 35 |

执行查询：`SELECT * FROM users WHERE id = 3`

**问题**：
1. InnoDB 如何利用主键索引找到这一行？请描述查找路径
2. 如果没有索引，MySQL 需要读取多少数据页？

---

## Principle: B+Tree 索引如何工作

### B+Tree 结构特征

**1. 多路平衡树**
- 所有数据存储在**叶子节点**
- 非叶子节点只存储**索引项**（键值 + 指针）
- 叶子节点之间有**双向指针**，支持顺序扫描

```
                    [10 | 20 | 30]
                   /    |    |    \
                 /      |    |      \
           [1..9] [10..19] [20..29] [30..∞]
```

**2. 聚簇索引（InnoDB 主键）**
- 叶子节点存储**完整行数据**
- 表数据按主键物理排序
- 每张表只能有一个聚簇索引

**3. 二级索引（非主键索引）**
- 叶子节点存储**索引值 + 主键值**
- 通过主键"回表"获取完整行数据
- 可以有多个二级索引

```
二级索引 idx_age (age):
[22] -> id=4
[25] -> id=1
[28] -> id=3
[30] -> id=2
[35] -> id=5

查询 age=28: 先查二级索引得 id=4 → 回主键索引查 id=4 → 得到完整行
```

### 为什么 B+Tree 比 B-Tree 更适合数据库？

| 特性 | B-Tree | B+Tree |
|------|--------|--------|
| 数据存储 | 各节点都存数据 | 只有叶子节点存数据 |
| 范围查询 | 需中序遍历 | 叶子节点链表直接遍历 |
| 磁盘预读 | 效率低 | 效率高（顺序访问） |

---

## Worked Example: 聚簇索引 vs 二级索引

### 场景：用户表查询

表结构：
```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(50),
  email VARCHAR(100),
  age INT,
  INDEX idx_email (email)
) ENGINE=InnoDB;
```

### 查询 1: `SELECT * FROM users WHERE id = 100`

**执行过程**：
1. 从根节点开始搜索主键索引（聚簇索引）
2. 递归查找 B+Tree，定位到叶子节点
3. 叶子节点直接返回完整行数据

**IO 次数**：通常 2-3 次（3 层 B+Tree，高度≈log₁₀₀(100万)≈3）

### 查询 2: `SELECT * FROM users WHERE email = 'alice@example.com'`

**执行过程**：
1. 从根节点搜索二级索引 `idx_email`
2. 定位到叶子节点，得到 `(email='alice@example.com', id=1)`
3. 用 id=1 再次搜索主键索引（回表）
4. 返回完整行数据

**IO 次数**：4-6 次（二级索引 2-3 次 + 主键索引 2-3 次）

### 关键区别

| 查询类型 | 扫描索引 | 回表 | IO 次数 |
|----------|----------|------|---------|
| 主键查询 | 聚簇索引 | 否 | 2-3 |
| 二级索引查询 | 二级索引 | 是 | 4-6 |
| 覆盖索引查询 | 二级索引 | 否 | 2-3 |

---

## Contrast: 什么时候二级索引反而更慢？

### 情景 A: 小表查询

```sql
-- users 表只有 100 行
SELECT * FROM users WHERE email = 'x';
```

**优化器决策**：
- 二级索引需要：2 次 IO（索引） + 1 次 IO（回表） = 3 次
- 全表扫描：1 次 IO（数据页）

**结果**：优化器选择全表扫描，因为 1 < 3

### 情景 B: 大范围查询

```sql
SELECT * FROM users WHERE age > 20;  -- 假设 90% 行满足条件
```

**优化器决策**：
- 二级索引扫描：扫描大部分索引 + 大量回表
- 全表扫描：顺序读取数据页

**结果**：优化器选择全表扫描

### 情景 C: 回表代价高

```sql
SELECT * FROM users WHERE email LIKE 'a%';  -- 假设匹配 5000 行
```

**问题**：
- 二级索引找到 5000 个主键 id
- 回表 5000 次 → 大量随机 IO

**优化**：改用覆盖索引
```sql
SELECT email FROM users WHERE email LIKE 'a%';  -- 不需要回表
```

---

## Self-explanation Prompts

1. **为什么聚簇索引的叶子节点存储完整行，而二级索引只存主键？**
   - 提示：考虑索引维护代价和存储空间

2. **范围查询 `WHERE age BETWEEN 20 AND 30`，B+Tree 的叶子节点链表如何加速？**
   - 对比：如果数据无序存储，需要怎么做？

3. **二级索引的"回表"为什么是随机 IO？为什么比顺序 IO 慢？**
   - 提示：思考磁盘的物理结构（磁头移动）

4. **如果主键是 UUID，聚簇索引会有什么问题？**
   - 提示：考虑 B+Tree 插入时的页分裂

---

## Completion Task

完成以下索引查找过程描述：

```sql
-- 表结构
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  user_id INT,
  amount DECIMAL(10,2),
  created_at DATETIME,
  INDEX idx_user_created (user_id, created_at)
);
```

查询：`SELECT amount FROM orders WHERE user_id = 100 AND created_at > '2024-01-01'`

**索引查找过程**：
1. 从二级索引 `idx_user_created` 的根节点开始
2. 定位到 user_id=100 的起始位置
3. 沿着叶子节点链表向后扫描，筛选 created_at > '2024-01-01'
4. 叶子节点直接返回 **______**（填：amount 还是完整行？）
5. 是否需要回表？______（填：是/否）

---

## Independent Task

**场景**：订单表 `orders` 有 1000 万行，当前索引只有主键 `id`。

现有查询：
```sql
SELECT * FROM orders 
WHERE user_id = 1001 
  AND status = 'PAID' 
  AND created_at > '2024-01-01'
ORDER BY created_at DESC 
LIMIT 10;
```

**任务**：
1. 设计一个最优的联合索引
2. 解释为什么这个索引能避免回表
3. 解释为什么这个索引能优化 ORDER BY

**不要查阅答案前，写下你的设计**：

---

## Feedback

见 `answers/01-bptree.md`

---

## Retry

**新场景**：用户表 `users`，数据分布如下：

| user_id | 记录数 |
|---------|--------|
| 1       | 10000  |
| 2       | 8000   |
| ...     | ...    |
| 1000    | 5      |

现有索引：`INDEX idx_user (user_id)`

查询：`SELECT * FROM users WHERE user_id IN (1, 2, 3)`

**问题**：这个查询会走索引吗？为什么？如果数据量更大（100 万行），结果会变化吗？

---

## Exit Ticket

1. 二级索引的叶子节点存储什么？（答案：索引值 + 主键值）

2. 主键查询和二级索引查询的 IO 次数差异主要原因是什么？（答案：回表）

3. 覆盖索引的定义是什么？（答案：索引包含查询所需所有字段，无需回表）