# 答案文件: Module 3 课时 01 — InnoDB 核心原理

| 字段 | 值 |
|------|-----|
| module | M3 |
| lesson | L1 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 31-innodb-core-answers.json |


---

## Learner Attempt 答案

1. **MySQL 逻辑架构**：
   - Server 层：连接器、查询缓存（8.0 已移除）、分析器、优化器、执行器
   - 存储引擎层：InnoDB、MyISAM 等

2. **Server 层组件**：
   - 连接器：建立连接、认证、权限
   - 查询缓存：缓存查询结果（8.0 已移除）
   - 分析器：词法分析、语法分析
   - 优化器：选择执行计划、索引
   - 执行器：执行查询、调用存储引擎

3. **redo log 写入策略**：
   - `innodb_flush_log_at_trx_commit = 0`：每秒写盘
   - `= 1`：每次提交写盘（默认）
   - `= 2`：每次写 OS cache

4. **Buffer Pool**：缓存数据页和索引页，减少磁盘 IO

---

## Completion Task 答案

MySQL 逻辑架构分为 **Server** 层和 **Storage Engine** 层。

InnoDB 的核心组件：
- **Buffer Pool**：缓存数据页
- **Redo Log**：实现 crash-safe
- **Undo Log**：实现回滚和 MVCC

---

## Independent Task 答案

### 高并发更新性能差的原因

1. **行锁争用**：
   - 所有事务竞争同一行的锁
   - 锁等待导致阻塞

2. **事务冲突**：
   - 乐观锁版本号冲突频繁
   - 需要重试

3. **redo log 争用**：
   - 大量事务同时写 redo log
   - IO 瓶颈

### 优化方案

**方案 1：分片计数器**
```sql
-- 将单个计数器拆成多个
CREATE TABLE counters (
  id INT,
  shard_id INT,
  value INT,
  PRIMARY KEY (id, shard_id)
);

-- 插入多行
INSERT INTO counters VALUES (1, 1, 0), (1, 2, 0), ..., (1, 100, 0);

-- 更新时随机选择 shard
UPDATE counters SET value = value + 1 WHERE id = 1 AND shard_id = FLOOR(RAND() * 100) + 1;

-- 查询时聚合
SELECT SUM(value) FROM counters WHERE id = 1;
```

**方案 2：应用层缓存**
```python
# 使用 Redis 缓存计数器
redis.incr('counter:1')

# 定时批量刷回数据库
```

**方案 3：异步更新**
```sql
-- 更新写入队列
INSERT INTO update_queue (id, delta) VALUES (1, 1);

-- 后台异步处理
UPDATE counters c
JOIN update_queue q ON c.id = q.id
SET c.value = c.value + q.delta;
```

---

## Retry 答案

### 大事务的影响

1. **redo log 占用**：
   - 大量 redo log 持续写入
   - 可能阻塞其他事务

2. **undo log 膨胀**：
   - MVCC 需要保留旧版本
   - undo log 持续增长

3. **锁持有时间长**：
   - 长时间持有行锁
   - 阻塞其他事务

4. **主从延迟**：
   - binlog 体积大
   - 从库回放慢

### 优化方案

**方案 1：分批处理**
```sql
-- 分批更新
UPDATE orders SET status = 'PROCESSED' 
WHERE created_at < '2024-01-01' 
  AND id BETWEEN 1 AND 10000;

UPDATE orders SET status = 'PROCESSED' 
WHERE created_at < '2024-01-01' 
  AND id BETWEEN 10001 AND 20000;
-- ...
```

**方案 2：降低隔离级别**
```sql
-- 使用 READ COMMITTED，减少锁竞争
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
```

**方案 3：业务拆分**
- 将大任务拆成小任务
- 异步执行

---

## Exit Ticket 答案

1. redo log vs binlog：
   - redo log：InnoDB 层，物理日志，循环写
   - binlog：Server 层，逻辑日志，追加写

2. 不能直接更新磁盘：随机 IO 性能差

3. Buffer Pool：缓存数据页，减少磁盘 IO

---

## 自解释参考答案

1. **不能直接更新磁盘**：
   - 磁盘随机 IO 性能差（毫秒级）
   - 直接更新无法保证原子性
   - 通过 Buffer Pool + redo log 实现高性能

2. **redo log 是物理日志**：
   - 记录"哪个页做了什么修改"
   - 不记录完整 SQL
   - 文件体积小，恢复快

3. **redo log 循环写**：
   - 通过 checkpoint 机制
   - 已持久化的数据不需要保留
   - 环形缓冲区

4. **Buffer Pool 减少 IO**：
   - 缓存数据页
   - 读操作先查缓存
   - 写操作先写缓存，异步刷盘