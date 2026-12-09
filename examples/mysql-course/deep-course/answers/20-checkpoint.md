# 答案文件: Module 2 模块检查点

| 字段 | 值 |
|------|-----|
| module | M2 |
| lesson | L99 |
| type | checkpoint |
| 题量 | 15 |
| JSON对应文件 | 20-checkpoint-answers.json |


---

## 1. 自由回忆参考答案

1. **ACID 四个属性**：
   - **Atomicity（原子性）**：事务要么全部执行，要么全不执行。通过 Undo Log 实现。
   - **Consistency（一致性）**：事务开始和完成时数据保持一致状态。
   - **Isolation（隔离性）**：事务处理过程中的中间状态对外部不可见。通过隔离级别和锁实现。
   - **Durability（持久性）**：事务完成后修改是永久的。通过 Redo Log 实现。

2. **四种隔离级别**：
   - **READ UNCOMMITTED**：可能脏读、不可重复读、幻读
   - **READ COMMITTED**：解决脏读，可能不可重复读、幻读
   - **REPEATABLE READ**：解决脏读、不可重复读，InnoDB 通过间隙锁解决幻读
   - **SERIALIZABLE**：串行化执行，解决所有并发问题

3. **MVCC 实现原理**：
   - **版本链**：通过 Undo Log 串联数据版本，DB_ROLL_PTR 指向前一个版本
   - **Read View**：事务创建时记录活跃事务 ID 列表，用于判断版本可见性
   - **快照读 vs 当前读**：普通 SELECT 是快照读，FOR UPDATE 是当前读

4. **锁的区别**：
   - **行锁**：加在索引项上，并发度高，可能出现死锁
   - **表锁**：加在整张表上，并发度低，不会死锁
   - **间隙锁**：锁住索引记录之间的间隙，解决幻读
   - **Next-key 锁**：行锁 + 间隙锁的组合

5. **死锁**：
   - **产生原因**：循环等待资源（事务 A 锁住 A 等待 B，事务 B 锁住 B 等待 A）
   - **检测机制**：MySQL 通过 wait-for 图检测死锁
   - **解决方案**：按固定顺序锁定资源、减小事务范围、使用乐观锁

---

## 2. 隔离级别对比参考答案

### 表格填空
| 隔离级别 | 脏读 | 不可重复读 | 幻读 | 实现机制 |
|----------|------|------------|------|----------|
| READ UNCOMMITTED | **可能** | **可能** | **可能** | 无锁 |
| READ COMMITTED | **不可能** | **可能** | **可能** | MVCC + 锁 |
| REPEATABLE READ | **不可能** | **不可能** | **不可能** | MVCC + 间隙锁 |
| SERIALIZABLE | **不可能** | **不可能** | **不可能** | 串行化执行 |

### 场景题答案

- **READ UNCOMMITTED**：读到 900（脏读，读到未提交数据）
- **READ COMMITTED**：读到 1000（未提交数据不可见）
- **REPEATABLE READ**：读到 1000（事务内使用同一快照）
- **SERIALIZABLE**：阻塞等待（查询加锁）

---

## 3. MVCC 可见性分析参考答案
| 版本 | name | trx_id | 可见性 | 原因 |
|------|------|--------|--------|------|
| v1 | Alice | 101 | **可见** | `101 < up_limit_id` |
| v2 | Bob | 102 | **不可见** | `102 >= low_limit_id` |
| v3 | Carol | 103 | **不可见** | `103 >= low_limit_id` |

---

## 4. 锁分析参考答案

### 场景 1：行锁

**结果**：死锁！

**原因**：
1. Session 1 锁住 id=1，等待 id=2
2. Session 2 锁住 id=2，等待 id=1
3. 循环等待，MySQL 检测到死锁，回滚其中一个事务

### 场景 2：间隙锁

**锁住的间隙**：`(5, 10], (10, 20]`

**能插入 id=8 吗**？**不能**
- id=8 在 `(5, 10]` 间隙内
- 被间隙锁锁定

---

## 5. 死锁诊断参考答案

### 分析

1. **为什么死锁**：
   - Session 1 锁住 id=1，等待 id=2
   - Session 2 锁住 id=2，等待 id=1
   - 循环等待

2. **MySQL 检测死锁**：
   - 通过 wait-for 图
   - 检测到循环等待时，选择一个事务回滚

3. **如何避免**：
   - **按固定顺序锁定**：所有事务按 id 升序锁定
   - **减小事务范围**：快速提交
   - **使用乐观锁**：版本号机制

---

## 6. 事务优化参考答案

### 问题分析

1. **事务问题**：
   - 外部 API 调用在事务中（100ms）
   - 锁持有时间过长
   - 可能阻塞其他事务

2. **优化方案**：
   ```python
   def process_order(order_id):
       # 步骤 1：查询订单（不在事务中）
       order = db.query("SELECT * FROM orders WHERE id = ?", order_id)
       
       # 步骤 2：外部 API 调用（不在事务中）
       result = external_api.call(order)
       
       # 步骤 3：开启事务
       db.execute("START TRANSACTION")
       
       try:
           # 步骤 4：更新订单（在事务中）
           db.execute("UPDATE orders SET status = ? WHERE id = ?", result, order_id)
           
           # 步骤 5：记录日志（在事务中）
           db.execute("INSERT INTO logs (...) VALUES (...)")
           
           db.execute("COMMIT")
       except:
           db.execute("ROLLBACK")
           raise
   ```

---

## 自解释参考答案

1. **ACID 实现机制**：
   - Atomicity：Undo Log
   - Consistency：约束 + 原子性 + 隔离性 + 持久性
   - Isolation：隔离级别 + 锁 + MVCC
   - Durability：Redo Log

2. **RR vs RC 差异**：
   - RR：事务内使用同一快照
   - RC：每次查询创建新快照

3. **MVCC Read View 判断**：
   - `trx_id < low_limit_id`：可见
   - `trx_id >= up_limit_id`：不可见
   - `trx_id ∈ m_ids`：不可见

4. **锁类型区别**：
   - 行锁：加在索引项上
   - 表锁：加在整张表上
   - 间隙锁：锁住间隙，解决幻读
   - Next-key 锁：行锁 + 间隙锁

5. **死锁预防**：
   - 按固定顺序锁定
   - 减小事务范围
   - 使用乐观锁