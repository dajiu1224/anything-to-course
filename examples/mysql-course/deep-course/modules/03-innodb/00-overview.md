# Module 3: InnoDB 原理深入

## 学习成果

完成本模块后，你将能够：
- **解释 redo log、undo log、binlog 的作用与区别**
- **理解 Buffer Pool 的工作原理**，包括 LRU 算法与脏页刷盘
- **分析 MySQL 执行流程**：从连接器到存储引擎
- **诊断性能瓶颈**，区分是 CPU、IO 还是锁问题

## 实际价值

深入理解 InnoDB 原理，让你：
- 看懂慢查询的根本原因
- 合理配置 MySQL 参数
- 在架构设计阶段规避性能陷阱

## 先决条件

- 已掌握事务与锁机制（Module 2）
- 了解 MySQL 逻辑架构

## 诊断测试

1. `innodb_flush_log_at_trx_commit=2` 比 `=1` 快在哪里？风险是什么？
2. Buffer Pool 命中率低于 99% 说明什么？
3. 为什么 MySQL 有两份日志（redo 和 binlog）？

---

## 模块地图

| 序号 | 主题 | 核心能力 |
|------|------|----------|
| 01 | MySQL 逻辑架构 | 理解 Server 层与存储引擎层分工 |
| 02 | redo log 原理 | 顺序写日志实现 crash-safe |
| 03 | undo log 原理 | 回滚与 MVCC 的实现 |
| 04 | binlog 归档日志 | 主从复制与数据恢复 |
| 05 | Buffer Pool 机制 | 缓存管理与页刷盘 |
| 99 | 模块综合测试 | 原理理解与参数调优 |

---

## 如何学习

1. **画图理解**：redo log 写入流程、Buffer Pool LRU 链表
2. **参数调优实践**：根据硬件配置调整 buffer pool、log file 大小