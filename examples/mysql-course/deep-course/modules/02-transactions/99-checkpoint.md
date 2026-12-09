# Module 2: 事务与锁机制 - 模块检查点

## 检查点内容

本模块覆盖了事务隔离级别、MVCC、锁机制等核心原理。通过本检查点，验证你是否掌握了以下核心能力。

---

## 1. 自由回忆

1. ACID 四个属性的含义及实现机制
2. 四种隔离级别的区别
3. MVCC 的实现原理（版本链、Read View）
4. 行锁、表锁、间隙锁、Next-key 锁的区别
5. 死锁的产生原因和解决方案

---

## 2. 隔离级别对比

### 表格填空

| 隔离级别 | 脏读 | 不可重复读 | 幻读 | 实现机制 |
|----------|------|------------|------|----------|
| READ UNCOMMITTED | | | | |
| READ COMMITTED | | | | |
| REPEATABLE READ | | | | |
| SERIALIZABLE | | | | |

### 场景题

**场景**：转账操作

```sql
-- Session 1
START TRANSACTION;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
-- 未提交

-- Session 2
START TRANSACTION;
SELECT balance FROM accounts WHERE id = 1;
```

**问题**：在不同隔离级别下，Session 2 的查询结果是什么？

---

## 3. MVCC 可见性分析

### 场景

初始数据：
```
Row (id=1): name='Alice', trx_id=101
```

操作序列：
```
T102: UPDATE name='Bob' (trx_id=102)
T103: UPDATE name='Carol' (trx_id=103)
```

Read View：
```
low_limit_id = 104
up_limit_id = 101
m_ids = []
```

**问题**：各个版本的可见性？

| 版本 | name | trx_id | 可见性 |
|------|------|--------|--------|
| v1 | Alice | 101 | |
| v2 | Bob | 102 | |
| v3 | Carol | 103 | |

---

## 4. 锁分析

### 场景 1：行锁

表结构：
```sql
CREATE TABLE accounts (
  id INT PRIMARY KEY,
  balance INT
);
```

| Session 1 | Session 2 |
|-----------|-----------|
| START TRANSACTION; | |
| SELECT * FROM accounts WHERE id = 1 FOR UPDATE; | |
| | START TRANSACTION; |
| | SELECT * FROM accounts WHERE id = 2 FOR UPDATE; |
| SELECT * FROM accounts WHERE id = 2 FOR UPDATE; | |
| | SELECT * FROM accounts WHERE id = 1 FOR UPDATE; |

**问题**：结果是什么？为什么？

### 场景 2：间隙锁

表数据：
```
id: 1, 5, 10, 20
```

```sql
SELECT * FROM t WHERE id BETWEEN 6 AND 15 FOR UPDATE;
```

**问题**：锁住了哪些间隙？能插入 id=8 吗？

---

## 5. 死锁诊断

### 场景

| Session 1 | Session 2 |
|-----------|-----------|
| UPDATE t SET a = 1 WHERE id = 1; | |
| | UPDATE t SET a = 2 WHERE id = 2; |
| UPDATE t SET a = 2 WHERE id = 2; | |
| | UPDATE t SET a = 1 WHERE id = 1; |

**问题**：
1. 为什么会产生死锁？
2. MySQL 如何检测死锁？
3. 如何避免这种死锁？

---

## 6. 事务优化

### 场景

业务代码：
```python
def process_order(order_id):
    # 步骤 1：查询订单
    order = db.query("SELECT * FROM orders WHERE id = ?", order_id)
    
    # 步骤 2：外部 API 调用（100ms）
    result = external_api.call(order)
    
    # 步骤 3：更新订单
    db.execute("UPDATE orders SET status = ? WHERE id = ?", result, order_id)
    
    # 步骤 4：记录日志
    db.execute("INSERT INTO logs (...) VALUES (...)")
```

**问题**：
1. 这个事务有什么问题？
2. 如何优化？

---

## 检查点答案

见 `answers/20-checkpoint.md`

---

## 错题回顾

重点复习：
- ACID 实现机制
- RR vs RC 差异
- MVCC Read View 判断
- 锁的类型和区别
- 死锁预防措施