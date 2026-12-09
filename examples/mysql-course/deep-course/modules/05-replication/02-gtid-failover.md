# Module 5: 主从复制与高可用 - 课时 02

## Hook: GTID 故障切换的挑战

你的主库突然宕机，需要将从库提升为主库。

**环境**：
- 主库：192.168.1.10（宕机）
- 从库1：192.168.1.11（最新）
- 从库2：192.168.1.12（延迟 10 秒）

**在继续前，写下你的分析**：
1. 如何确定哪个从库最新？
2. GTID 故障切换步骤是什么？
3. 如何保证数据零丢失？

---

## Learner Attempt: GTID 切换分析

**问题**：
1. GTID 复制相比传统位点复制的优势？
2. GTID 故障切换的关键步骤？
3. 如何验证切换后的数据一致性？

---

## Principle: GTID 故障切换

### GTID 基础

**GTID 格式**：
```
GTID = source_id:transaction_id
例如：3E11FA47-71CA-11E1-9E33-C80AA9429562:1-100
```

**关键概念**：
- **source_id**：服务器的 UUID
- **transaction_id**：事务序号
- **gtid_executed**：已执行的 GTID 集合
- **gtid_purged**：已清除的 GTID 集合

### GTID 故障切换步骤

**步骤 1：确认从库数据状态**
```sql
-- 在每个从库上执行
STOP REPLICA IO_THREAD;
SHOW REPLICA STATUS\G

-- 关键字段
-- Seconds_Behind_Source: 0（延迟）
-- Replica_IO_Running: Yes
-- Replica_SQL_Running: Yes
-- Retrieved_Gtid_Set: 已接收的 GTID
-- Executed_Gtid_Set: 已执行的 GTID
```

**步骤 2：确定最新的从库**
```sql
-- 比较 Executed_Gtid_Set
-- GTID 范围最大的是从库（如 1-100 vs 1-95）

-- 或者比较 Retrieved_Gtid_Set 和 Executed_Gtid_Set
-- 如果两者相等，说明没有延迟
```

**步骤 3：提升从库为主库**
```sql
-- 在最新的从库上执行
STOP REPLICA;
RESET REPLICA ALL;
RESET MASTER;

-- 清除复制配置，成为新的主库
```

**步骤 4：其他从库指向新主库**
```sql
-- 在其他从库上执行
STOP REPLICA;
CHANGE MASTER TO 
  MASTER_HOST='新主库IP',
  MASTER_AUTO_POSITION=1;
START REPLICA;
```

**步骤 5：应用配置变更**
```sql
-- 更新应用连接字符串
-- 重新配置 MHA 或 Orchestrator
```

---

## Worked Example: GTID 故障切换实战

### 场景：主库宕机切换

**环境**：
```
主库 (192.168.1.10):宕机
从库1 (192.168.1.11): Executed_Gtid_Set = 3E11FA47-71CA-11E1-9E33-C80AA9429562:1-100
从库2 (192.168.1.12): Executed_Gtid_Set = 3E11FA47-71CA-11E1-9E33-C80AA9429562:1-95
```

### 切换步骤

**步骤 1：确认从库状态**

```sql
-- 从库1
STOP REPLICA IO_THREAD;
SHOW REPLICA STATUS\G

-- 检查
-- Seconds_Behind_Source: 0
-- Replica_IO_Running: Yes
-- Replica_SQL_Running: Yes
-- Retrieved_Gtid_Set: 3E11FA47-71CA-11E1-9E33-C80AA9429562:1-100
-- Executed_Gtid_Set: 3E11FA47-71CA-11E1-9E33-C80AA9429562:1-100
```

**步骤 2：提升从库1为主库**

```sql
-- 从库1
STOP REPLICA;
RESET REPLICA ALL;
RESET MASTER;

-- 验证
SHOW MASTER STATUS;
-- 应该显示新的 server_uuid 和 binlog 信息
```

**步骤 3：其他从库指向新主库**

```sql
-- 从库2
STOP REPLICA;
CHANGE MASTER TO 
  MASTER_HOST='192.168.1.11',
  MASTER_USER='repl',
  MASTER_PASSWORD='password',
  MASTER_AUTO_POSITION=1;
START REPLICA;

-- 检查状态
SHOW REPLICA STATUS\G
-- 复制应该自动从 GTID 1-100 开始
```

**步骤 4：验证数据一致性**

```sql
-- 在新主库上
SHOW MASTER STATUS;

-- 在从库2上
SHOW REPLICA STATUS\G
-- Seconds_Behind_Source: 0
-- Executed_Gtid_Set 应该包含新主库的 GTID
```

---

## Contrast: GTID vs 位点切换

### 场景：主库宕机

**GTID 切换**：
```sql
-- 从库
STOP REPLICA;
CHANGE MASTER TO MASTER_AUTO_POSITION=1;
START REPLICA;

-- 优点：自动计算差集，无需手动计算位点
-- 缺点：需要 GTID 模式
```

**位点切换**：
```sql
-- 需要手动计算位点
STOP REPLICA;
CHANGE MASTER TO 
  MASTER_LOG_FILE='mysql-bin.000010',
  MASTER_LOG_POS=123456;
START REPLICA;

-- 优点：兼容旧版本
-- 缺点：需要手动计算位点，容易出错
```

### 场景：从库延迟

**GTID 切换**：
```sql
-- 自动从最新的 GTID 开始
-- 无需手动计算延迟
```

**位点切换**：
```sql
-- 需要确定最新的 binlog 位点
-- 可能遗漏未同步的事务
```

---

## Self-explanation Prompts

1. **GTID 相比位点复制的优势？**
   - 自动定位，无需手动计算位点
   - 自动故障转移
   - 避免重复执行

2. **如何确定最新的从库？**
   - 比较 Executed_Gtid_Set
   - 比较 Retrieved_Gtid_Set 和 Executed_Gtid_Set
   - 查看 Seconds_Behind_Source

3. **GTID 切换的关键步骤？**
   - 确认从库状态
   - 提升从库为主库
   - 其他从库指向新主库
   - 验证数据一致性

4. **如何保证数据零丢失？**
   - 使用半同步复制
   - 确保所有从库同步完成
   - 使用 MHA 或 Orchestrator

---

## Completion Task

**填空**：

GTID 故障切换步骤：
1. ______（确认从库数据状态）
2. ______（提升从库为主库）
3. ______（其他从库指向新主库）
4. ______（验证数据一致性）

---

## Independent Task

**场景：多从库故障切换**

**环境**：
```
主库: 192.168.1.10 (宕机)
从库1: 192.168.1.11 (Executed_Gtid_Set: 1-100)
从库2: 192.168.1.12 (Executed_Gtid_Set: 1-95)
从库3: 192.168.1.13 (Executed_Gtid_Set: 1-100)
```

**任务**：
1. 哪个从库是最新的？
2. 如何选择新的主库？
3. 切换步骤是什么？

**不要查阅答案前，写下你的分析**：

---

## Feedback

见 `answers/52-gtid-failover.md`

---

## Retry

**新场景：级联复制故障**

```
主库 → 从库1 → 从库2
            ↘ 从库3
```

主库宕机，从库1提升为主库。

**问题**：
1. 从库2 和 从库3 需要做什么？
2. 级联复制切换的难点？

---

## Exit Ticket

1. GTID 切换相比位点切换的优势？（答案：自动定位，无需手动计算位点）

2. 如何确定最新的从库？（答案：比较 Executed_Gtid_Set，范围最大的是最新的）

3. GTID 切换的关键步骤？（答案：确认状态 → 提升主库 → 指向新主库 → 验证一致性）