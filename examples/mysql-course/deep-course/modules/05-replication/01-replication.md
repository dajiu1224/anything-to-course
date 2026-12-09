# Module 5: 主从复制与高可用 - 课时 01

## Hook: 主从复制的延迟

你的系统架构：
```
应用 → 主库（写入）
         ↓
    从库（读取）
```

监控发现：主从延迟 5 秒！

**在继续前，写下你的分析**：
1. 主从延迟的原因可能是什么？
2. 如何诊断延迟原因？
3. 如何解决延迟问题？

---

## Learner Attempt: 主从复制原理

**问题**：
1. 主从复制的基本原理是什么？
2. GTID 相比传统位点复制有什么优势？
3. 半同步复制和异步复制的区别？
4. 主从延迟过大时如何诊断？

---

## Principle: 主从复制原理

### 基本架构

```
┌─────────────────┐
│   主库 (Source) │
│  ┌──────────┐   │
│  │ binlog   │   │
│  └─────┬────┘   │
│        ↓        │
│   dump 线程     │
└────────┼────────┘
         │ binlog events
         ↓
┌─────────────────┐
│   从库 (Replica)│
│  ┌──────────┐   │
│  │ I/O 线程 │ ← 接收 binlog，写入 relay log
│  └─────┬────┘   │
│        ↓        │
│  ┌──────────┐   │
│  │ SQL 线程 │ ← 读取 relay log，重放事件
│  └──────────┘   │
└─────────────────┘
```

### 复制流程

1. **主库**：每个事务提交时，写入 binlog
2. **主库**：dump 线程读取 binlog，推送给从库
3. **从库**：I/O 线程接收 binlog，写入 relay log
4. **从库**：SQL 线程读取 relay log，重放事务

### GTID（全局事务 ID）

**格式**：
```
GTID = source_id:transaction_id
例如：3E11FA47-71CA-11E1-9E33-C80AA9429562:23
```

**优势**：
| 特性 | 传统位点 | GTID |
|------|----------|------|
| 自动定位 | 手动指定 binlog 位点 | 自动计算差集 |
| 故障转移 | 手动计算位点 | 自动切换 |
| 重复执行 | 可能重复 | 自动去重 |

### 异步复制 vs 半同步复制

**异步复制（默认）**：
```
主库：写 binlog → 提交 → 返回成功
从库：异步接收 binlog
```
- 优点：性能高
- 缺点：主库宕机可能丢失数据

**半同步复制**：
```
主库：写 binlog → 等待从库确认 → 提交 → 返回成功
从库：写 relay log → 刷盘 → 返回确认
```
- 优点：数据安全性高
- 缺点：性能稍低（网络 RTT）

---

## Worked Example: GTID 复制配置

### 配置主库

```ini
[mysqld]
server-id = 1
log-bin = mysql-bin
gtid_mode = ON
enforce_gtid_consistency = ON
```

### 配置从库

```ini
[mysqld]
server-id = 2
log-bin = mysql-bin
gtid_mode = ON
enforce_gtid_consistency = ON
```

### 创建复制用户

```sql
-- 主库
CREATE USER 'repl'@'%' IDENTIFIED BY 'password';
GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';
```

### 配置从库指向主库

```sql
-- 从库
CHANGE MASTER TO
  MASTER_HOST='192.168.1.100',
  MASTER_USER='repl',
  MASTER_PASSWORD='password',
  MASTER_AUTO_POSITION=1;

START REPLICA;
```

### 查看复制状态

```sql
SHOW REPLICA STATUS\G

-- 关键字段
-- Replica_IO_Running: Yes
-- Replica_SQL_Running: Yes
-- Seconds_Behind_Source: 0
```

---

## Contrast: 异步 vs 半同步

### 场景：金融系统

**要求**：数据零丢失

**配置**：半同步复制
```ini
# 主库
rpl_semi_sync_source_enabled = 1
rpl_semi_sync_source_wait_for_replica_count = 1

# 从库
rpl_semi_sync_replica_enabled = 1
```

**效果**：
- 性能下降约 10-20%（网络 RTT）
- 数据安全性高（至少一个从库有数据）

### 场景：日志系统

**要求**：高性能，可容忍少量丢失

**配置**：异步复制
```ini
# 默认配置
# rpl_semi_sync_source_enabled = 0
```

**效果**：
- 性能高（无等待）
- 主库宕机可能丢失数据

---

## Self-explanation Prompts

1. **为什么从库需要 relay log？**
   - 解耦 I/O 和 SQL 线程
   - 支持断点续传
   - 避免主库 dump 线程阻塞

2. **GTID 如何避免重复执行？**
   - 从库记录已执行的 GTID 集合
   - 主库推送差集，已执行的 GTID 不会再次推送

3. **半同步复制的性能影响？**
   - 增加网络 RTT
   - 主库需要等待确认

4. **如何诊断主从延迟？**
   -Seconds_Behind_Source
   - 比较主从的 GTID 集合
   - 查看 relay log 积压

---

## Completion Task

**填空**：

主从复制三个关键线程：
1. 主库：______ 线程
2. 从库：______ 线程（接收）
3. 从库：______ 线程（重放）

GTID 格式：______ : ______

---

## Independent Task

**场景：主从切换**

主库宕机，需要将从库提升为主库。

**任务**：
1. 切换步骤是什么？
2. 如何保证数据不丢失？
3. 切换后如何恢复原主库？

**不要查阅答案前，写下你的方案**：

---

## Feedback

见 `answers/51-replication.md`

---

## Retry

**新场景：多从库**

**问题**：
1. 一主多从如何配置？
2. 如何保证所有从库数据一致？
3. 如何处理从库延迟？

---

## Exit Ticket

1. GTID 的优势？（答案：自动定位、自动故障转移）

2. 半同步复制和异步复制的区别？（答案：是否等待从库确认）

3. 诊断主从延迟的命令？（答案：SHOW REPLICA STATUS）