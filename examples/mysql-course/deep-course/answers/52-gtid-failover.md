# 答案文件: Module 5 课时 02 — GTID 故障切换

| 字段 | 值 |
|------|-----|
| module | M5 |
| lesson | L2 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 52-gtid-failover-answers.json |


---

## Learner Attempt 答案

1. **GTID 相比位点复制的优势**：
   - 自动定位：自动计算差集，无需手动指定 binlog 位点
   - 自动故障转移：支持自动切换
   - 避免重复执行：GTID 去重机制

2. **GTID 故障切换关键步骤**：
   - 确认从库数据状态（Seconds_Behind_Source、GTID 集合）
   - 提升从库为主库（STOP REPLICA、RESET REPLICA ALL、RESET MASTER）
   - 其他从库指向新主库（CHANGE MASTER TO MASTER_AUTO_POSITION=1）
   - 验证数据一致性（SHOW MASTER/REPLICA STATUS）

3. **验证数据一致性**：
   - 比较 GTID 集合
   - 检查复制状态（Seconds_Behind_Source）
   - 验证数据正确性（手动抽样查询）

---

## Completion Task 答案

GTID 故障切换步骤：
1. **STOP REPLICA IO_THREAD; SHOW REPLICA STATUS\G**（确认从库数据状态）
2. **STOP REPLICA; RESET REPLICA ALL; RESET MASTER**（提升从库为主库）
3. **CHANGE MASTER TO MASTER_AUTO_POSITION=1; START REPLICA**（其他从库指向新主库）
4. **SHOW MASTER/REPLICA STATUS**（验证数据一致性）

---

## Independent Task 答案

### 选择最新的从库

**分析**：
- 从库1：Executed_Gtid_Set = 1-100
- 从库2：Executed_Gtid_Set = 1-95
- 从库3：Executed_Gtid_Set = 1-100

**结论**：从库1 和 从库3 都是最新的（GTID 范围最大）

### 选择新的主库

**原则**：
1. 选择 GTID 范围最大的
2. 选择延迟最小的（Seconds_Behind_Source = 0）
3. 选择网络好的

**推荐**：从库1（假设网络更好）

### 切换步骤

**步骤 1：确认从库1状态**
```sql
STOP REPLICA IO_THREAD;
SHOW REPLICA STATUS\G
-- Seconds_Behind_Source: 0
-- Retrieved_Gtid_Set = Executed_Gtid_Set = 1-100
```

**步骤 2：提升从库1为主库**
```sql
STOP REPLICA;
RESET REPLICA ALL;
RESET MASTER;
```

**步骤 3：从库2 指向新主库**
```sql
STOP REPLICA;
CHANGE MASTER TO 
  MASTER_HOST='192.168.1.11',
  MASTER_AUTO_POSITION=1;
START REPLICA;
```

**步骤 4：从库3 指向新主库**
```sql
STOP REPLICA;
CHANGE MASTER TO 
  MASTER_HOST='192.168.1.11',
  MASTER_AUTO_POSITION=1;
START REPLICA;
```

---

## Retry 答案

### 级联复制切换

**从库2 和 从库3 的操作**：
```sql
-- 停止复制
STOP REPLICA;

-- 指向新主库（从库1）
CHANGE MASTER TO 
  MASTER_HOST='192.168.1.11',
  MASTER_AUTO_POSITION=1;

-- 重新启动
START REPLICA;
```

**级联复制切换难点**：

1. **级联依赖**：
   - 从库2 依赖从库1
   - 从库3 依赖从库1
   - 需要逐个切换

2. **数据一致性**：
   - 确保所有从库同步完成
   - 避免数据丢失

3. **应用配置**：
   - 更新应用连接字符串
   - 重新配置监控

### 优化方案

**方案 1：使用 Orchestrator**
- 自动检测主库故障
- 自动选择最新的从库
- 自动重新配置复制关系

**方案 2：半同步复制**
- 确保数据至少复制到一个从库
- 减少数据丢失风险

**方案 3：MHA（Master High Availability）**
- 自动故障转移
- 数据一致性保证
- 无缝切换

---

## Exit Ticket 答案

1. GTID 优势：自动定位，无需手动计算位点
2. 确定最新从库：比较 Executed_Gtid_Set，范围最大的
3. 切换步骤：确认状态 → 提升主库 → 指向新主库 → 验证一致性

---

## 自解释参考答案

1. **GTID 相比位点复制优势**：
   - 自动定位：自动计算差集
   - 自动故障转移：支持自动切换
   - 避免重复执行：GTID 去重机制

2. **确定最新从库**：
   - 比较 Executed_Gtid_Set
   - 比较 Retrieved_Gtid_Set 和 Executed_Gtid_Set
   - 查看 Seconds_Behind_Source

3. **GTID 切换关键步骤**：
   - 确认从库状态
   - 提升从库为主库
   - 其他从库指向新主库
   - 验证数据一致性

4. **保证数据零丢失**：
   - 使用半同步复制
   - 确保所有从库同步完成
   - 使用 MHA 或 Orchestrator