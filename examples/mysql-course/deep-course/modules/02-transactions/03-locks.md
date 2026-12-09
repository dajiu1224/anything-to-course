# Module 2: 事务与锁机制 - 课时 03

## Hook: 死锁的真相

你有一个电商系统，两个并发事务：

| Session 1 | Session 2 |
|-----------|-----------|
| `UPDATE accounts SET balance = balance - 100 WHERE id = 1;` | |
| | `UPDATE accounts SET balance = balance - 100 WHERE id = 2;` |
| `UPDATE accounts SET balance = balance + 100 WHERE id = 2;` | |
| | `UPDATE accounts SET balance = balance + 100 WHERE id = 1;` |

**结果**：死锁！

**在继续前，写下你的分析**：
1. 为什么会产生死锁？
2. MySQL 如何检测死锁？
3. 如何避免这种死锁？

---

## Learner Attempt: 锁机制分析

**问题**：
1. 行锁是加在数据行上还是索引项上？
2. 间隙锁（Gap Lock）解决什么问题？
3. Next-key Lock 是什么？
4. 什么情况下行锁会升级为表锁？

---

## Principle: 锁机制详解

### 行锁 vs 表锁

**行锁（Row Lock）**：
- 加在索引项上，不是数据行上
- 粒度小，并发度高
- 可能出现死锁

**表锁（Table Lock）**：
- 加在整张表上
- 粒度大，并发度低
- 不会出现死锁

**关键**：InnoDB 的行锁是加在**索引项**上，不是数据行上！

### 锁的类型

| 锁类型 | 说明 | 是否阻塞读 | 是否阻塞写 |
|--------|------|------------|------------|
| S（共享锁） | `LOCK IN SHARE MODE` | 否 | 是 |
| X（排他锁） | `FOR UPDATE` | 是 | 是 |
| IS（意向共享锁） | 表级锁标识 | 否 | 否 |
| IX（意向排他锁） | 表级锁标识 | 否 | 否 |

### 间隙锁（Gap Lock）

**定义**：锁住索引记录之间的间隙。

**解决幻读**：
```sql
-- 表数据：id = 1, 5, 10, 20
-- 间隙：(-∞, 1), (1, 5), (5, 10), (10, 20), (20, +∞)

-- 执行
SELECT * FROM t WHERE id BETWEEN 6 AND 15 FOR UPDATE;

-- 加锁范围：(5, 10], (10, 20]
-- 阻止插入：id = 7, 8, 9, 11, 12, 13, 14
```

**注意**：间隙锁只在 RR 隔离级别下生效！

### Next-key Lock（临键锁）

**定义**：行锁 + 间隙锁的组合。

**示例**：
```
索引值：... 5, 10, 15, 20 ...
间隙： (-∞,5) (5,10) (10,15) (15,20) (20,+∞)

Next-key Lock (10, 15]：
- (10, 15) 是间隙锁
- 15 是行锁
```

### 行锁升级

**无索引行锁升级为表锁**：
```sql
-- 表无索引
CREATE TABLE t (id INT, name VARCHAR(50));

-- 执行
UPDATE t SET name = 'A' WHERE name = 'B';
```

**结果**：全表扫描，每行加行锁，等效于表锁！

**RR 隔离级别下**：更严重，会升级为表级阻塞。

---

## Worked Example: 锁分析

### 场景：账号转账

表结构：
```sql
CREATE TABLE accounts (
  id INT PRIMARY KEY,
  name VARCHAR(50),
  balance INT,
  INDEX idx_name (name)
);
```

### 死锁场景

| Session 1 | Session 2 |
|-----------|-----------|
| `START TRANSACTION;` | |
| `SELECT * FROM accounts WHERE id = 1 FOR UPDATE;` | |
| **加锁：id=1 的主键索引** | |
| | `START TRANSACTION;` |
| | `SELECT * FROM accounts WHERE id = 2 FOR UPDATE;` |
| | **加锁：id=2 的主键索引** |
| `SELECT * FROM accounts WHERE id = 2 FOR UPDATE;` | |
| **等待 Session 2 释放 id=2 的锁** | |
| | `SELECT * FROM accounts WHERE id = 1 FOR UPDATE;` |
| | **死锁！** |

**死锁检测**：
```
LATEST DETECTED DEADLOCK
------------------------
*** (1) TRANSACTION:
TRANSACTION 101, ACTIVE 0 sec fetching rows
mysql tables in use 1, locked 1
LOCK WAIT 2 lock struct(s), heap size 1136, 1 row lock(s)
LOCK MODE S
*** (1) WAITING FOR THIS LOCK TO BE GRANTED:
RECORD LOCKS space id 123 page no 4 n bits 72 index PRIMARY of table `test`.`accounts`
*** (2) TRANSACTION:
TRANSACTION 102, ACTIVE 0 sec fetching rows
mysql tables in use 1, locked 1
2 lock struct(s), heap size 1136, 1 row lock(s)
LOCK MODE S
*** (2) HOLDS THE LOCK:
RECORD LOCKS space id 123 page no 4 n bits 72 index PRIMARY of table `test`.`accounts`
*** (2) WAITING FOR THIS LOCK TO BE GRANTED:
RECORD LOCKS space id 123 page no 5 n bits 72 index PRIMARY of table `test`.`accounts`
*** WE ROLL BACK TRANSACTION (2)
```

### 无索引行锁升级

```sql
-- 表无索引
CREATE TABLE users (
  id INT,
  name VARCHAR(50)
);

-- 执行
UPDATE users SET name = 'A' WHERE name = 'B';
```

**执行计划**：
```
id | select_type | table | type | possible_keys | key | rows | Extra
1  | SIMPLE      | users | ALL  | NULL          | NULL| 1000 | Using where
```

**结果**：全表扫描，每行加行锁，性能极差！

---

## Contrast: 有索引 vs 无索引

### 场景：用户状态更新

**有索引**：
```sql
CREATE TABLE users (
  id INT PRIMARY KEY,
  status TINYINT,
  INDEX idx_status (status)
);

UPDATE users SET status = 1 WHERE status = 0;
```

| type | key | rows | Extra |
|------|-----|------|-------|
| range | idx_status | 1000 | Using where |

- 扫描 1000 行索引
- 加 1000 行锁
- 性能可接受

**无索引**：
```sql
CREATE TABLE users (
  id INT PRIMARY KEY,
  status TINYINT
  -- 无索引
);

UPDATE users SET status = 1 WHERE status = 0;
```

| type | key | rows | Extra |
|------|-----|------|-------|
| ALL | NULL | 100000 | Using where |

- 全表扫描 10 万行
- 加 10 万行锁
- 性能极差，可能阻塞全表

### 场景：范围查询

**有索引**：
```sql
UPDATE orders SET status = 'PAID' WHERE user_id = 100;
```
- 使用 `idx_user_id`
- 扫描 user_id=100 的索引项
- 加对应行锁

**无索引**：
```sql
UPDATE orders SET status = 'PAID' WHERE amount > 100;
```
- 全表扫描
- 加所有行锁
- 等效于表锁

---

## Self-explanation Prompts

1. **为什么行锁加在索引项上，而不是数据行上？**
   - 索引是数据的组织方式
   - 通过索引定位数据行

2. **为什么 RR 隔离级别下间隙锁能解决幻读？**
   - 阻止在间隙中插入新记录
   - 保证范围查询结果一致

3. **无索引更新为什么性能差？**
   - 全表扫描
   - 大量行锁争用

4. **如何避免死锁？**
   - 按固定顺序锁定资源
   - 减小事务范围
   - 使用乐观锁

---

## Completion Task

**填空**：

| 锁类型 | 阻塞读 | 阻塞写 |
|--------|--------|--------|
| S（共享锁） | ____ | ____ |
| X（排他锁） | ____ | ____ |

**Next-key Lock = ____ + ____**

---

## Independent Task

**场景：库存扣减**

表结构：
```sql
CREATE TABLE products (
  id INT PRIMARY KEY,
  stock INT,
  INDEX idx_stock (stock)
);
```

**任务**：
1. 设计一个避免死锁的扣减方案
2. 解释为什么这样设计可以避免死锁

**不要查阅答案前，写下你的方案**：

---

## Feedback

见 `answers/23-locks.md`

---

## Retry

**新场景：订单状态更新**

表结构：
```sql
CREATE TABLE orders (
  id INT PRIMARY KEY,
  status VARCHAR(20),
  user_id INT,
  INDEX idx_user_status (user_id, status)
);
```

**问题**：
1. `UPDATE orders SET status = 'SHIPPED' WHERE user_id = 100 AND status = 'PAID'` 加什么锁？
2. 如果 user_id=100 有 1000 条记录，会加多少把锁？
3. 如何优化以减少锁冲突？

---

## Exit Ticket

1. 行锁加在什么上？（答案：索引项上）

2. 间隙锁解决什么问题？（答案：幻读）

3. 无索引更新为什么性能差？（答案：全表扫描，大量行锁）