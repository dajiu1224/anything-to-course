# 答案文件: Module 2 课时 01 — 事务隔离级别

| 字段 | 值 |
|------|-----|
| module | M2 |
| lesson | L1 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 21-transaction-isolation-answers.json |


---

## Learner Attempt 答案

1. **原子性（Atomicity）**：
   - 事务是一个原子操作单元，要么全部执行，要么全不执行
   - 通过 Undo Log 实现，事务失败时回滚到事务前状态

2. **隔离性（Isolation）**：
   - 事务处理过程中的中间状态对外部不可见
   - MySQL 通过事务隔离级别 + 锁机制 + MVCC 实现

3. **RR 隔离级别解决的问题**：
   - 脏读：通过 MVCC，只读取已提交数据
   - 不可重复读：通过 MVCC，事务内使用同一快照
   - 幻读：通过间隙锁（Next-key Lock）解决

4. **SERIALIZABLE 很少使用的原因**：
   - 性能极差，所有事务串行化执行
   - 查询也会加锁，阻塞严重

---

## Completion Task 答案
| 隔离级别 | 脏读 | 不可重复读 | 幻读 |
|----------|------|------------|------|
| READ UNCOMMITTED | **可能** | **可能** | **可能** |
| READ COMMITTED | **不可能** | **可能** | **可能** |
| REPEATABLE READ | **不可能** | **不可能** | **不可能**（InnoDB 间隙锁） |
| SERIALIZABLE | **不可能** | **不可能** | **不可能** |

---

## Independent Task 答案

### 方案 1：悲观锁
```sql
-- Session 1
START TRANSACTION;
SELECT stock FROM products WHERE id = 1 FOR UPDATE;

-- 检查库存
-- 如果 stock > 0
UPDATE products SET stock = stock - 1 WHERE id = 1;
COMMIT;

-- Session 2
START TRANSACTION;
SELECT stock FROM products WHERE id = 1 FOR UPDATE;
-- 阻塞等待 Session 1
```

**优点**：数据一致性好，不会超卖
**缺点**：并发度低，可能阻塞

### 方案 2：乐观锁
```sql
-- 添加版本号
ALTER TABLE products ADD COLUMN version INT DEFAULT 0;

-- 扣减
UPDATE products 
SET stock = stock - 1, version = version + 1 
WHERE id = 1 AND stock > 0 AND version = 0;

-- 检查影响行数
-- 影响行数 = 1 表示成功
-- 影响行数 = 0 表示失败（库存不足或并发冲突）
```

**优点**：并发度高，无阻塞
**缺点**：失败需要重试

### 方案比较
| 特性 | 悲观锁 | 乐观锁 |
|------|--------|--------|
| 并发度 | 低 | 高 |
| 实现复杂度 | 简单 | 需要重试逻辑 |
| 适用场景 | 写多读少 | 读多写少 |
| 死锁风险 | 有 | 低 |

---

## Retry 答案

1. **防止并发修改**：
   ```sql
   SELECT status FROM orders WHERE id = 100 FOR UPDATE;
   -- 检查当前状态
   UPDATE orders SET status = 'SHIPPED' WHERE id = 100;
   ```

2. **SELECT FOR UPDATE 注意事项**：
   - 必须在事务中
   - 会阻塞其他事务的 UPDATE/DELETE
   - 可能导致死锁

3. **避免死锁**：
   - 按固定顺序锁定资源
   - 减小事务范围
   - 设置锁超时

---

## Exit Ticket 答案

1. RR 解决不可重复读：MVCC（同一快照）
2. SERIALIZABLE 性能差
3. 防止超卖：悲观锁或乐观锁

---

## 自解释参考答案

1. **READ UNCOMMITTED 很少使用**：
   - 脏读导致数据不一致
   - 可能基于脏数据做业务决策

2. **REPEATABLE READ 解决不可重复读**：
   - MVCC：事务第一次查询创建 Read View
   - 后续查询使用同一快照，不受其他事务影响

3. **SERIALIZABLE 性能差**：
   - 所有事务串行化执行
   - 查询也会加锁，阻塞严重

4. **InnoDB 默认 REPEATABLE READ**：
   - 通过 MVCC + 间隙锁解决幻读
   - 平衡一致性与性能