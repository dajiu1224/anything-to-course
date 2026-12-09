# Module 2: 事务与锁机制 - 课时 02

## Hook: MVCC 的魔法

你有一个订单表，执行以下操作：

| 时间 | Session 1 | Session 2 |
|------|-----------|-----------|
| t1 | `START TRANSACTION;` | |
| t2 | `SELECT * FROM orders WHERE id = 1;` | |
| | | `START TRANSACTION;` |
| t3 | | `UPDATE orders SET status = 'SHIPPED' WHERE id = 1;` |
| t4 | | `COMMIT;` |
| t5 | `SELECT * FROM orders WHERE id = 1;` | |
| t6 | `COMMIT;` | |

在 REPEATABLE READ 隔离级别下，t5 的查询结果是什么？

**在继续前，写下你的预测**：
1. t5 的结果是原值还是新值？
2. 为什么？
3. 如果是 READ COMMITTED 呢？

---

## Learner Attempt: MVCC 原理

**问题**：
1. MVCC 的全称是什么？
2. MVCC 通过什么实现版本链？
3. Read View 是什么？何时创建？
4. 快照读和当前读的区别？

---

## Principle: MVCC（多版本并发控制）

### 定义

**MVCC（Multi-Version Concurrency Control）**：多版本并发控制，允许多个事务同时读写同一数据，通过维护数据的多个版本来实现并发控制。

### 隐藏字段

InnoDB 为每行数据添加两个隐藏字段：

| 字段 | 长度 | 说明 |
|------|------|------|
| DB_TRX_ID | 6 字节 | 最近修改事务的事务 ID |
| DB_ROLL_PTR | 7 字节 | 回滚指针，指向 undo log |

### Undo Log 版本链

**更新操作流程**：
```
1. 读取当前行（加锁）
2. 将旧值写入 undo log
3. 更新当前行
4. 释放锁

undo log 链：
┌──────────────┐
│ Row (v3)     │ ← DB_TRX_ID = 103, DB_ROLL_PTR → NULL
└──────────────┘
       ↑
       │ DB_ROLL_PTR
       │
┌──────────────┐
│ Row (v2)     │ ← DB_TRX_ID = 102, DB_ROLL_PTR → v3
└──────────────┘
       ↑
       │ DB_ROLL_PTR
       │
┌──────────────┐
│ Row (v1)     │ ← DB_TRX_ID = 101, DB_ROLL_PTR → v2
└──────────────┘
```

### Read View（读视图）

**Read View 结构**：
```c
typedef struct read_view_struct {
    trx_id_t low_limit_id;    // 当前活跃事务中最小的 ID
    trx_id_t up_limit_id;     // 当前活跃事务中最大的 ID + 1
    trx_id_t creator_trx_id;  // 创建该 Read View 的事务 ID
    ulint n_ids;              // 活跃事务 ID 数量
    trx_id_t m_ids[n_ids];    // 活跃事务 ID 列表
} read_view_t;
```

**可见性判断规则**：
1. 如果 `trx_id < low_limit_id`：可见（事务已提交）
2. 如果 `trx_id >= up_limit_id`：不可见（事务未创建）
3. 如果 `trx_id ∈ m_ids`：不可见（事务未提交）
4. 如果 `trx_id ∉ m_ids` 且 `low_limit_id ≤ trx_id < up_limit_id`：可见（事务已提交）

### 快照读 vs 当前读

| 类型 | 说明 | 是否加锁 | 使用 Read View |
|------|------|----------|----------------|
| 快照读 | 普通 SELECT | 否 | 是 |
| 当前读 | SELECT FOR UPDATE, SELECT LOCK IN SHARE MODE | 是 | 否 |
| 当前读 | INSERT, UPDATE, DELETE | 是 | 否 |

---

## Worked Example: MVCC 可见性分析

### 场景：版本可见性

初始数据：
```
Row (id=1):
  DB_TRX_ID = 101
  DB_ROLL_PTR → NULL
  name = 'Alice'
```

**时间线**：

| 时间 | 操作 | 事务 ID |
|------|------|---------|
| t1 | INSERT | 101 |
| t2 | UPDATE name='Bob' | 102 |
| t3 | UPDATE name='Carol' | 103 |

**版本链**：
```
┌──────────────┐
│ Row: Carol   │ ← DB_TRX_ID = 103, DB_ROLL_PTR → NULL
└──────────────┘
       ↑
       │ DB_ROLL_PTR
       │
┌──────────────┐
│ Row: Bob     │ ← DB_TRX_ID = 102, DB_ROLL_PTR → Carol
└──────────────┘
       ↑
       │ DB_ROLL_PTR
       │
┌──────────────┐
│ Row: Alice   │ ← DB_TRX_ID = 101, DB_ROLL_PTR → Bob
└──────────────┘
```

### Read View 创建时机

**REPEATABLE READ**：
```sql
START TRANSACTION;  -- 创建 Read View
SELECT * FROM t WHERE id = 1;  -- 使用该 Read View
SELECT * FROM t WHERE id = 1;  -- 使用同一 Read View
COMMIT;
```

**READ COMMITTED**：
```sql
START TRANSACTION;
SELECT * FROM t WHERE id = 1;  -- 创建 Read View 1
SELECT * FROM t WHERE id = 1;  -- 创建 Read View 2（新）
COMMIT;
```

### 可见性分析

假设 Read View：
- `low_limit_id = 104`（下一个事务 ID）
- `up_limit_id = 101`（最小活跃事务 ID）
- `m_ids = []`（无活跃事务）

| 版本 | trx_id | 可见性 | 原因 |
|------|--------|--------|------|
| Carol | 103 | ❌ 不可见 | `103 >= low_limit_id` |
| Bob | 102 | ❌ 不可见 | `102 >= low_limit_id` |
| Alice | 101 | ✅ 可见 | `101 < up_limit_id` |

---

## Contrast: RR vs RC

### 场景：不可重复读对比

**REPEATABLE READ**：

| Session 1 | Session 2 |
|-----------|-----------|
| `SET tx_isolation='REPEATABLE-READ';` | |
| `START TRANSACTION;` | |
| `SELECT name FROM users WHERE id = 1;` | |
| **结果：Alice** | |
| | `UPDATE users SET name = 'Bob' WHERE id = 1;` |
| | `COMMIT;` |
| `SELECT name FROM users WHERE id = 1;` | |
| **结果：Alice**（仍是快照） | |
| `UPDATE users SET name = 'Charlie' WHERE id = 1;` | |
| `SELECT name FROM users WHERE id = 1;` | |
| **结果：Charlie**（当前读，更新版本） | |
| `COMMIT;` | |

**READ COMMITTED**：

| Session 1 | Session 2 |
|-----------|-----------|
| `SET tx_isolation='READ-COMMITTED';` | |
| `START TRANSACTION;` | |
| `SELECT name FROM users WHERE id = 1;` | |
| **结果：Alice** | |
| | `UPDATE users SET name = 'Bob' WHERE id = 1;` |
| | `COMMIT;` |
| `SELECT name FROM users WHERE id = 1;` | |
| **结果：Bob**（新快照） | |
| `UPDATE users SET name = 'Charlie' WHERE id = 1;` | |
| `SELECT name FROM users WHERE id = 1;` | |
| **结果：Charlie**（新快照） | |
| `COMMIT;` | |

### 核心差异

| 特性 | RR | RC |
|------|----|----|
| Read View 创建时机 | 事务开始 | 每次查询 |
| 快照持续时间 | 整个事务 | 单次查询 |
| 不可重复读 | 不可能 | 可能 |
| 幻读 | 通过间隙锁解决 | 可能 |

---

## Self-explanation Prompts

1. **为什么 MVCC 能避免读写冲突？**
   - 读操作不需要加锁，通过版本链读取历史数据

2. **为什么 RR 隔离级别下 UPDATE 后能读到新数据？**
   - UPDATE 是当前读，会刷新版本号

3. **Undo Log 的作用是什么？**
   - 回滚事务
   - 实现 MVCC 版本链

4. **为什么 SELECT FOR UPDATE 是当前读？**
   - 需要加锁，必须读取最新数据

---

## Completion Task

**填空**：

| 读类型 | 是否加锁 | 使用 Read View |
|--------|----------|----------------|
| SELECT | ____ | ____ |
| SELECT FOR UPDATE | ____ | ____ |
| INSERT | ____ | ____ |
| UPDATE | ____ | ____ |

---

## Independent Task

**场景：库存查询**

表结构：
```sql
CREATE TABLE products (
  id INT PRIMARY KEY,
  name VARCHAR(50),
  stock INT,
  version INT
);
```

**任务**：
1. 解释为什么 `SELECT * FROM products WHERE id = 1` 不加锁
2. 解释为什么 `SELECT * FROM products WHERE id = 1 FOR UPDATE` 加锁
3. 描述版本链如何存储旧数据

**不要查阅答案前，写下你的分析**：

---

## Feedback

见 `answers/22-mvcc.md`

---

## Retry

**新场景：并发更新**

| 时间 | Session 1 | Session 2 |
|------|-----------|-----------|
| t1 | `START TRANSACTION;` | |
| t2 | `SELECT * FROM t WHERE id = 1;` | |
| | | `START TRANSACTION;` |
| t3 | | `UPDATE t SET v = v + 1 WHERE id = 1;` |
| t4 | | `COMMIT;` |
| t5 | `UPDATE t SET v = v + 1 WHERE id = 1;` | |
| t6 | `COMMIT;` | |

**问题**：
1. Session 1 的 UPDATE 能成功吗？
2. 最终 v 的值是多少？
3. 如何避免这种覆盖更新？

---

## Exit Ticket

1. MVCC 全称是什么？（答案：Multi-Version Concurrency Control）

2. 快照读和当前读的区别？（答案：是否加锁，是否使用 Read View）

3. RR 隔离级别下，事务内多次 SELECT 结果一致吗？（答案：一致）