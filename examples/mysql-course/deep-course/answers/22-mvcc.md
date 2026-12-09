# 答案文件: Module 2 课时 02 — MVCC

| 字段 | 值 |
|------|-----|
| module | M2 |
| lesson | L2 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 22-mvcc-answers.json |


---

## Learner Attempt 答案

1. **MVCC 全称**：Multi-Version Concurrency Control（多版本并发控制）

2. **Undo Log 实现版本链**：
   - 每次更新操作，将旧值写入 undo log
   - 通过 DB_ROLL_PTR 指针串联多个版本

3. **Read View**：
   - 记录事务开始时所有活跃事务的 ID
   - 用于判断数据版本是否可见

4. **快照读 vs 当前读**：
   - 快照读：普通 SELECT，不加锁，使用 Read View
   - 当前读：SELECT FOR UPDATE、INSERT、UPDATE、DELETE，加锁，读取最新数据

---

## Completion Task 答案
| 读类型 | 是否加锁 | 使用 Read View |
|--------|----------|----------------|
| SELECT | **否** | **是** |
| SELECT FOR UPDATE | **是** | **否** |
| INSERT | **是** | **否** |
| UPDATE | **是** | **否** |

---

## Independent Task 答案

1. **SELECT 不加锁**：
   - MVCC 通过版本链实现读写不阻塞
   - 读取历史版本，不需要加锁

2. **SELECT FOR UPDATE 加锁**：
   - 用于悲观锁场景
   - 需要读取最新数据并加排他锁

3. **Undo Log 存储旧数据**：
   - 每次更新，旧值写入 undo log
   - 通过 DB_ROLL_PTR 串联版本链

---

## Retry 答案

1. **Session 1 的 UPDATE 能成功吗**？**能**
   - Session 2 提交后，Session 1 的 UPDATE 可以执行
   - 但会覆盖 Session 2 的更新

2. **最终 v 的值**：
   - 假设初始 v = 0
   - Session 2：v = 1
   - Session 1：v = 2
   - **最终 v = 2**（Session 1 覆盖了 Session 2）

3. **避免覆盖更新**：
   - 使用乐观锁：`WHERE v = ?`
   - 使用 `SELECT FOR UPDATE` 悲观锁
   - 使用 `SELECT FOR SHARE` 共享锁

---

## Exit Ticket 答案

1. MVCC 全称：Multi-Version Concurrency Control
2. 快照读：不加锁，使用 Read View；当前读：加锁，读取最新数据
3. RR 隔离级别：事务内多次 SELECT 结果一致

---

## 自解释参考答案

1. **MVCC 避免读写冲突**：
   - 读操作读取历史版本
   - 写操作创建新版本
   - 通过版本链实现并发控制

2. **RR 下 UPDATE 后能读到新数据**：
   - UPDATE 是当前读，会刷新版本号
   - 之后的 SELECT 如果也是当前读（如 FOR UPDATE），会读到最新数据

3. **Undo Log 作用**：
   - 回滚事务
   - 实现 MVCC 版本链
   - 支持事务一致性

4. **SELECT FOR UPDATE 是当前读**：
   - 需要加排他锁
   - 必须读取最新数据，确保锁的正确性

---

## 自解释答案：RR 隔离级别下事务内多次 SELECT 结果一致

在 RR 隔离级别下，事务第一次查询时创建 Read View，后续所有普通 SELECT 都使用同一个 Read View，因此看到的数据快照是相同的。这就是 "REPEATABLE READ"（可重复读）的含义。

如果需要读取最新数据，需要使用：
- `SELECT ... FOR UPDATE`（当前读）
- `SELECT ... LOCK IN SHARE MODE`（当前读）
- 或者提交当前事务后重新开始