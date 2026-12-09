# 答案文件: Module 3 模块检查点

| 字段 | 值 |
|------|-----|
| module | M3 |
| lesson | L99 |
| type | checkpoint |
| 题量 | 15 |
| JSON对应文件 | 30-checkpoint-answers.json |


---

## 1. 自由回忆参考答案

1. **MySQL 逻辑架构**：
   - **Server 层**：连接器、查询缓存（8.0 已移除）、分析器、优化器、执行器
   - **存储引擎层**：InnoDB、MyISAM 等

2. **Server 层组件**：
   - 连接器：建立连接、认证、权限
   - 查询缓存：缓存查询结果（8.0 已移除）
   - 分析器：词法分析、语法分析
   - 优化器：选择执行计划、索引
   - 执行器：执行查询、调用存储引擎

3. **日志区别**：
   - **redo log**：InnoDB 层，物理日志，循环写，crash-safe
   - **undo log**：InnoDB 层，回滚日志，实现 MVCC
   - **binlog**：Server 层，逻辑日志，追加写，主从复制

4. **Buffer Pool**：
   - 缓存数据页和索引页
   - LRU 算法：midpoint 插入策略
   - 脏页通过 checkpoint 机制刷盘

5. **事务提交流程**：
   1. 连接器：认证
   2. 分析器：词法/语法分析
   3. 优化器：选择执行计划
   4. 执行器：调用 InnoDB
   5. InnoDB：读页到 Buffer Pool → 写 undo log → 更新数据 → 写 redo log → 写 binlog → 返回成功

---

## 2. 日志对比参考答案

### 表格填空
| 特性 | redo log | undo log | binlog |
|------|----------|----------|--------|
| 层级 | **InnoDB 层** | **InnoDB 层** | **Server 层** |
| 格式 | **物理日志** | **逻辑日志** | **逻辑日志** |
| 写入方式 | **循环写** | **追加写** | **追加写** |
| 主要用途 | **crash-safe** | **回滚 + MVCC** | **主从复制** |
| 是否循环写 | **是** | **否** | **否** |

### 场景题答案

**为什么需要两份日志**：
1. **历史原因**：最初只有 MyISAM，只有 binlog；InnoDB 作为插件引入，需要自己的日志
2. **各司其职**：redo log 保证 InnoDB crash-safe，binlog 用于主从复制

---

## 3. Buffer Pool 分析参考答案

### 分析

1. **新数据插入位置**：midpoint（靠近 tail）
   - 默认 midpoint = LRU 尾部的 5/8 处

2. **为什么使用 midpoint**：
   - 避免预读污染
   - 热数据保留在头部
   - 冷数据被淘汰

3. **预读**：
   - 当顺序读取超过阈值时，预读后续页
   - 预读失效：预读的页没有被访问，会被淘汰

---

## 4. 事务提交流程参考答案

### 流程

```
1. 连接器：认证用户
2. 分析器：词法/语法分析
3. 优化器：选择执行计划（使用主键索引）
4. 执行器：调用 InnoDB 接口
5. InnoDB 内部：
   a. 从磁盘读取 id=1 的数据页到 Buffer Pool
   b. 记录旧值到 undo log
   c. 更新 Buffer Pool 中的数据
   d. 写 redo log（在 redo log buffer 中）
   e. 写 binlog
   f. 更新 redo log commit 标记
6. 返回成功
```

### redo log 写入策略
| 值 | 含义 |
|----|------|
| 0 | 每秒写盘 |
| 1 | 每次提交写盘（默认） |
| 2 | 每次写 OS cache |

### binlog 写入策略
| 值 | 含义 |
|----|------|
| 0 | 系统自行决定 |
| 1 | 每次提交写盘 |
| N | 每 N 次提交写盘 |

---

## 5. 性能分析参考答案

### 分析

1. **Buffer Pool 命中率**：
   ```
   命中率 = 1 - (Innodb_buffer_pool_reads / Innodb_buffer_pool_read_requests)
          = 1 - (100000 / 10000000)
          = 99%
   ```
   **健康**：> 99% 为佳

2. **行锁等待情况**：
   - 总等待时间：50 秒
   - 等待次数：1000 次
   - 平均等待时间：50ms
   **一般**：需要关注

3. **可能原因和优化**：
   - **原因**：行锁争用、事务过大
   - **优化**：减小事务范围、优化 SQL、增加索引

---

## 6. 参数调优参考答案

### 推荐配置

```ini
# Buffer Pool：物理内存的 60-70%
innodb_buffer_pool_size = 40G

# Log File：建议 256MB - 1GB
innodb_log_file_size = 512M
innodb_log_files_in_group = 4

# Flush Log：默认，数据安全
innodb_flush_log_at_trx_commit = 1
sync_binlog = 1
```

---

## 自解释参考答案

1. **MySQL 逻辑架构**：
   - Server 层：通用功能
   - 存储引擎层：数据存储

2. **redo log vs binlog**：
   - redo log：物理日志，循环写，InnoDB 层
   - binlog：逻辑日志，追加写，Server 层

3. **Buffer Pool LRU**：
   - midpoint 插入策略
   - 避免预读污染

4. **事务提交流程**：
   - 认证 → 分析 → 优化 → 执行 → InnoDB 内部流程

5. **性能优化**：
   - 提高 Buffer Pool 命中率
   - 减小行锁争用