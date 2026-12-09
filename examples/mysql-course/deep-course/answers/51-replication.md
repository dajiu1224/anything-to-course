# 答案文件: Module 5 课时 01 — 主从复制

| 字段 | 值 |
|------|-----|
| module | M5 |
| lesson | L1 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 51-replication-answers.json |


---

## Learner Attempt 答案

1. **主从复制原理**：
   - 主库写 binlog
   - 从库 I/O 线程接收 binlog，写 relay log
   - 从库 SQL 线程读 relay log，重放事务

2. **GTID 优势**：
   - 自动定位（自动计算差集）
   - 自动故障转移
   - 避免重复执行

3. **半同步 vs 异步**：
   - 异步：主库不等待从库确认
   - 半同步：主库等待从库确认

4. **诊断延迟**：
   - Seconds_Behind_Source
   - 比较 GTID 集合
   - 查看 relay log 积压

---

## Completion Task 答案

主从复制三个关键线程：
1. 主库：**dump** 线程
2. 从库：**I/O** 线程（接收）
3. 从库：**SQL** 线程（重放）

GTID 格式：**source_id** : **transaction_id**

---

## Independent Task 答案

### 主从切换步骤

**步骤 1：确认从库数据完整**
```sql
-- 从库
STOP REPLICA IO_THREAD;
SHOW REPLICA STATUS\G
-- 确认 Seconds_Behind_Source = 0
```

**步骤 2：提升从库为主库**
```sql
-- 从库
STOP REPLICA;
RESET REPLICA ALL;
-- 从库现在成为主库
```

**步骤 3：其他从库指向新主库**
```sql
-- 其他从库
STOP REPLICA;
CHANGE MASTER TO MASTER_HOST='新主库IP';
START REPLICA;
```

### 保证数据不丢失

**方案 1：半同步复制**
- 至少一个从库有数据
- 主库宕机时，数据不丢失

**方案 2：MGR（Group Replication）**
- 多主模式
- Paxos 协议保证一致性

### 恢复原主库

**步骤 1：原主库作为从库**
```sql
-- 原主库
CHANGE MASTER TO MASTER_HOST='新主库IP';
START REPLICA;
```

**步骤 2：检查数据一致性**
```sql
-- 比较 GTID 集合
SHOW GLOBAL VARIABLES LIKE 'gtid_executed';
```

---

## Retry 答案

### 一主多从配置

```ini
# 主库
server-id = 1
log-bin = mysql-bin
gtid_mode = ON
enforce_gtid_consistency = ON

# 从库 1
server-id = 2
gtid_mode = ON
enforce_gtid_consistency = ON

# 从库 2
server-id = 3
gtid_mode = ON
enforce_gtid_consistency = ON
```

### 保证数据一致

**方案 1：半同步复制**
- 至少一个从库半同步
- 保证数据至少有两份

**方案 2：GTID 自动去重**
- 避免重复执行
- 保证数据一致性

### 处理从库延迟

**方案 1：监控告警**
```sql
-- 监控 Seconds_Behind_Source
SHOW REPLICA STATUS\G
```

**方案 2：优化从库**
- 增大 Buffer Pool
- 减少从库查询压力
- 开启并行复制

---

## Exit Ticket 答案

1. GTID 优势：自动定位、自动故障转移
2. 半同步 vs 异步：是否等待从库确认
3. 诊断延迟：SHOW REPLICA STATUS

---

## 自解释参考答案

1. **从库需要 relay log**：
   - 解耦 I/O 和 SQL 线程
   - 支持断点续传
   - 避免主库 dump 线程阻塞

2. **GTID 避免重复执行**：
   - 从库记录已执行的 GTID 集合
   - 主库推送差集
   - 已执行的 GTID 不会再次推送

3. **半同步性能影响**：
   - 增加网络 RTT
   - 主库需要等待确认

4. **诊断延迟**：
   - Seconds_Behind_Source
   - 比较 GTID 集合
   - 查看 relay log 积压