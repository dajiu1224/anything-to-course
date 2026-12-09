# Module 3: InnoDB 原理深入 - 模块检查点

## 检查点内容

本模块覆盖了 InnoDB 核心原理。通过本检查点，验证你是否掌握了以下核心能力。

---

## 1. 自由回忆

1. MySQL 逻辑架构的两层结构
2. Server 层和存储引擎层的组件
3. redo log、undo log、binlog 的作用和区别
4. Buffer Pool 的作用和 LRU 算法
5. 事务提交时的执行流程

---

## 2. 日志对比

### 表格填空

| 特性 | redo log | undo log | binlog |
|------|----------|----------|--------|
| 层级 | | | |
| 格式 | | | |
| 写入方式 | | | |
| 主要用途 | | | |
| 是否循环写 | | | |

### 场景题

**问题**：为什么 MySQL 需要两份日志（redo log 和 binlog）？

---

## 3. Buffer Pool 分析

### 场景

Buffer Pool 大小：64MB
Page 大小：16KB
总页数：4096 页

LRU 算法：midpoint 插入策略

**问题**：
1. 新数据插入到 LRU 的哪个位置？
2. 为什么使用 midpoint 插入策略？
3. 什么是预读？预读失效如何处理？

---

## 4. 事务提交流程

### 问题

执行 `UPDATE accounts SET balance = 2000 WHERE id = 1;`

**问题**：
1. 请描述完整的事务提交流程（从 SQL 到返回成功）
2. redo log 的写入策略有哪些？
3. binlog 的写入策略有哪些？

---

## 5. 性能分析

### 场景

**现象**：数据库性能下降，IO 使用率高

**监控数据**：
```sql
SHOW STATUS LIKE 'Innodb_buffer_pool%';
-- Innodb_buffer_pool_reads: 100000
-- Innodb_buffer_pool_read_requests: 10000000
-- Innodb_buffer_pool_writes: 500000

SHOW STATUS LIKE 'Innodb_row_lock%';
-- Innodb_row_lock_time: 50000
-- Innodb_row_lock_waits: 1000
```

**问题**：
1. Buffer Pool 命中率是多少？是否健康？
2. 行锁等待情况如何？
3. 可能的原因和优化方案？

---

## 6. 参数调优

### 场景

服务器配置：32核，64GB内存，SSD

**问题**：
1. 推荐的 `innodb_buffer_pool_size` 是多少？
2. 推荐的 `innodb_log_file_size` 是多少？
3. `innodb_flush_log_at_trx_commit` 应该设为多少？

---

## 检查点答案

见 `answers/30-checkpoint.md`

---

## 错题回顾

重点复习：
- MySQL 逻辑架构
- redo log vs binlog
- Buffer Pool 工作原理
- 事务提交流程
- 性能监控指标