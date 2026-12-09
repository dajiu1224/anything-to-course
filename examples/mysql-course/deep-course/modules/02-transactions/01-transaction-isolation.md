# Module 2: 事务与锁机制 - 课时 01

## Hook: 事务隔离级别的代价

你正在开发一个电商系统，有两个场景：

**场景 1：抢购商品**
```sql
-- 多个用户同时购买最后一件商品
UPDATE products SET stock = stock - 1 WHERE id = 100;
```

**场景 2：报表统计**
```sql
-- 统计当天销售额
SELECT SUM(amount) FROM orders WHERE DATE(created_at) = CURDATE();
```

**问题**：
1. 抢购场景应该用什么隔离级别？为什么？
2. 报表场景应该用什么隔离级别？为什么？

---

## Learner Attempt: ACID 属性与隔离级别

**问题**：
1. 什么是原子性（Atomicity）？如何实现？
2. 什么是隔离性（Isolation）？MySQL 如何实现？
3. RR 隔离级别能解决哪些并发问题？
4. 串行化（SERIALIZABLE）为什么很少使用？

---

## Principle: 事务 ACID 属性

### Atomicity（原子性）

**定义**：事务是一个原子操作单元，要么全部执行，要么全不执行。

**实现**：
- Undo Log（回滚日志）
- 事务失败时，通过 undo log 回滚到事务前状态

**示例**：
```sql
-- 转账操作
START TRANSACTION;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;  -- 扣款
UPDATE accounts SET balance = balance + 100 WHERE id = 2;  -- 加款
COMMIT;

-- 如果第二条语句失败，第一条也会回滚
```

### Consistency（一致性）

**定义**：事务开始和完成时，数据都必须保持一致状态。

**实现**：
- 原子性 + 隔离性 + 持久性共同保证
- 数据库约束（唯一、外键、检查）在事务提交时验证

### Isolation（隔离性）

**定义**：事务处理过程中的中间状态对外部不可见。

**隔离级别**：

| 隔离级别 | 脏读 | 不可重复读 | 幻读 | 实现机制 |
|----------|------|------------|------|----------|
| READ UNCOMMITTED | 可能 | 可能 | 可能 | 无锁 |
| READ COMMITTED | 不可能 | 可能 | 可能 | 锁 + MVCC |
| REPEATABLE READ | 不可能 | 不可能 | 可能（InnoDB 通过间隙锁解决） | MVCC + 锁 |
| SERIALIZABLE | 不可能 | 不可能 | 不可能 | 串行化执行 |

### Durability（持久性）

**定义**：事务完成后，修改是永久的，即使系统故障也能恢复。

**实现**：
- Redo Log（重做日志）
- 事务提交时，redo log 写盘

---

## Worked Example: 隔离级别对比

### 场景：转账操作

表结构：
```sql
CREATE TABLE accounts (
  id INT PRIMARY KEY,
  name VARCHAR(50),
  balance INT
);

INSERT INTO accounts VALUES (1, 'Alice', 1000), (2, 'Bob', 1000);
```

### READ UNCOMMITTED（未提交读）

| Session 1 | Session 2 |
|-----------|-----------|
| START TRANSACTION; | |
| UPDATE accounts SET balance = 900 WHERE id = 1; | |
| | START TRANSACTION; |
| | SELECT balance FROM accounts WHERE id = 1; |
| | **结果：900（脏读）** |
| ROLLBACK; | |
| | SELECT balance FROM accounts WHERE id = 1; |
| | **结果：1000（回滚后）** |

**问题**：Session 2 读到了未提交的数据，Session 1 回滚后数据不一致

### READ COMMITTED（读已提交）

| Session 1 | Session 2 |
|-----------|-----------|
| START TRANSACTION; | |
| UPDATE accounts SET balance = 900 WHERE id = 1; | |
| | START TRANSACTION; |
| | SELECT balance FROM accounts WHERE id = 1; |
| | **结果：1000（未读到未提交数据）** |
| COMMIT; | |
| | SELECT balance FROM accounts WHERE id = 1; |
| | **结果：900（读到提交后的数据）** |
| | **不可重复读：两次查询结果不同** |

### REPEATABLE READ（可重复读，InnoDB 默认）

| Session 1 | Session 2 |
|-----------|-----------|
| START TRANSACTION; | |
| SELECT balance FROM accounts WHERE id = 1; | |
| **结果：1000** | |
| | UPDATE accounts SET balance = 900 WHERE id = 1; |
| | COMMIT; |
| SELECT balance FROM accounts WHERE id = 1; | |
| **结果：1000（仍是快照数据）** |
| COMMIT; | |

**MVCC 机制**：事务第一次查询创建 Read View，后续查询使用相同视图

### SERIALIZABLE（串行化）

| Session 1 | Session 2 |
|-----------|-----------|
| START TRANSACTION; | |
| SELECT * FROM accounts WHERE id = 1 LOCK IN SHARE MODE; | |
| | START TRANSACTION; |
| | UPDATE accounts SET balance = 900 WHERE id = 1; |
| | **阻塞等待** |
| COMMIT; | |
| | **阻塞解除，更新成功** |

**特点**：所有查询都加锁，完全串行化

---

## Contrast: 隔离级别选择

### 场景 1：电商抢购

**需求**：防止超卖

**隔离级别**：REPEATABLE READ + 乐观锁/行锁

```sql
-- 方案 1：悲观锁
START TRANSACTION;
SELECT stock FROM products WHERE id = 100 FOR UPDATE;
-- 检查库存
UPDATE products SET stock = stock - 1 WHERE id = 100;
COMMIT;

-- 方案 2：乐观锁
UPDATE products SET stock = stock - 1 
WHERE id = 100 AND stock > 0;
-- 检查影响行数
```

**为什么不选 SERIALIZABLE**：性能太差，并发度低

### 场景 2：报表统计

**需求**：数据一致性，可容忍延迟

**隔离级别**：READ COMMITTED 或 REPEATABLE READ

```sql
-- READ COMMITTED：每次查询最新数据
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
SELECT SUM(amount) FROM orders WHERE DATE(created_at) = CURDATE();

-- REPEATABLE READ：事务内数据一致
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT SUM(amount) FROM orders WHERE DATE(created_at) = CURDATE();
-- 其他查询也使用同一快照
COMMIT;
```

**为什么不选 READ UNCOMMITTED**：可能读到未提交的脏数据

### 场景 3：高并发计数

**需求**：高性能，可容忍少量误差

**隔离级别**：READ COMMITTED

```sql
-- 使用乐观锁
UPDATE counters SET value = value + 1 WHERE name = 'page_views';
SELECT value FROM counters WHERE name = 'page_views';
```

---

## Self-explanation Prompts

1. **为什么 READ UNCOMMITTED 很少使用？**
   - 脏读问题严重，数据一致性无法保证

2. **REPEATABLE READ 如何解决不可重复读？**
   - MVCC：事务创建 Read View，后续查询使用同一快照

3. **为什么 SERIALIZABLE 很少使用？**
   - 性能极差，所有事务串行化执行

4. **InnoDB 默认 REPEATABLE READ 的理由？**
   - 平衡一致性与性能
   - 通过 MVCC + 间隙锁解决幻读

---

## Completion Task

**填空**：

| 隔离级别 | 脏读 | 不可重复读 | 幻读 |
|----------|------|------------|------|
| READ UNCOMMITTED | ____ | ____ | ____ |
| READ COMMITTED | ____ | ____ | ____ |
| REPEATABLE READ | ____ | ____ | ____ |
| SERIALIZABLE | ____ | ____ | ____ |

---

## Independent Task

**场景：库存扣减**

表结构：
```sql
CREATE TABLE products (
  id INT PRIMARY KEY,
  name VARCHAR(50),
  stock INT
);

INSERT INTO products VALUES (1, 'iPhone', 1);
```

**任务**：设计一个防止超卖的扣减方案

1. 使用悲观锁（SELECT FOR UPDATE）
2. 使用乐观锁（版本号）
3. 比较两种方案的优缺点

**不要查阅答案前，写下你的方案**：

---

## Feedback

见 `answers/21-transaction-isolation.md`

---

## Retry

**新场景：订单状态更新**

表结构：
```sql
CREATE TABLE orders (
  id INT PRIMARY KEY,
  status VARCHAR(20),
  amount DECIMAL(10,2)
);
```

**问题**：
1. 用户修改订单状态，如何防止并发修改？
2. 使用 SELECT FOR UPDATE 的注意事项？
3. 如何避免死锁？

---

## Exit Ticket

1. REPEATABLE READ 如何解决不可重复读？（答案：MVCC）

2. SERIALIZABLE 为什么很少使用？（答案：性能差，并发度低）

3. 如何防止超卖？（答案：悲观锁或乐观锁）