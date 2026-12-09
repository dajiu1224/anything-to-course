# 答案文件: Module 5 模块检查点

| 字段 | 值 |
|------|-----|
| module | M5 |
| lesson | L99 |
| type | checkpoint |
| 题量 | 15 |
| JSON对应文件 | 50-checkpoint-answers.json |


---

## 1. 自由回忆参考答案

1. **主从复制三个关键线程**：
   - 主库：**dump 线程** - 推送 binlog
   - 从库：**I/O 线程** - 接收 binlog，写 relay log
   - 从库：**SQL 线程** - 读 relay log，重放事务

2. **GTID 优势**：
   - 自动定位（自动计算差集）
   - 自动故障转移
   - 避免重复执行

3. **半同步 vs 异步**：
   - 异步：主库不等待从库确认
   - 半同步：主库等待从库确认

4. **主从延迟诊断**：
   - `Seconds_Behind_Source`
   - 比较 GTID 集合
   - 查看 relay log 积压

5. **主从切换步骤**：
   - 确认从库数据完整
   - 提升从库为主库
   - 其他从库指向新主库

---

## 2. 复制原理参考答案

主从复制流程：
1. 主库：事务提交时写入 **binlog**
2. 主库：**dump** 线程读取 binlog，推送给从库
3. 从库：**I/O** 线程接收 binlog，写入 relay log
4. 从库：**SQL** 线程读取 relay log，重放事务

---

## 3. GTID 配置参考答案

### 主库配置
```ini
[mysqld]
server-id = 1
log-bin = mysql-bin
gtid_mode = ON
enforce_gtid_consistency = ON
```

### 从库配置
```ini
[mysqld]
server-id = 2
log-bin = mysql-bin
gtid_mode = ON
enforce_gtid_consistency = ON
```

### 从库指向主库
```sql
CHANGE MASTER TO
  MASTER_HOST='192.168.1.100',
  MASTER_USER='repl',
  MASTER_PASSWORD='password',
  MASTER_AUTO_POSITION=1;

START REPLICA;
```

---

## 4. 主从延迟诊断参考答案

### 确认延迟
```sql
SHOW REPLICA STATUS\G
-- 查看 Seconds_Behind_Source
```

### 可能原因
1. **网络延迟**：主从网络慢
2. **从库性能**：从库配置低
3. **大事务**：主库有大事务
4. **SQL 线程瓶颈**：单线程回放

### 解决方案
1. **优化网络**：专线、就近部署
2. **增强从库**：更高配置
3. **分批处理**：拆分大事务
4. **并行复制**：`replica_parallel_workers`

---

## 5. 高可用方案参考答案

### 推荐方案：MGR（Group Replication）

**优点**：
- 多主模式，自动故障转移
- Paxos 协议保证一致性
- 数据零丢失

**缺点**：
- 性能开销大
- 对网络要求高
- 复杂度高

### 备选方案：半同步 + 主从切换

**优点**：
- 成熟稳定
- 配置简单
- 性能较好

**缺点**：
- 手动切换（可配合工具）
- 有少量数据丢失风险

---

## 6. 场景分析参考答案

### 主库宕机切换

**步骤 1：确认从库数据完整**
```sql
STOP REPLICA IO_THREAD;
SHOW REPLICA STATUS\G
-- 确认 Seconds_Behind_Source = 0
```

**步骤 2：提升从库为主库**
```sql
STOP REPLICA;
RESET REPLICA ALL;
```

**步骤 3：其他从库指向新主库**
```sql
STOP REPLICA;
CHANGE MASTER TO MASTER_HOST='新主库IP';
START REPLICA;
```

### 保证数据不丢失

- 使用**半同步复制**
- 至少一个从库有数据
- 或使用 MGR（多副本）

### 恢复原主库

```sql
-- 原主库作为从库
CHANGE MASTER TO MASTER_HOST='新主库IP';
START REPLICA;

-- 检查数据一致性
SHOW GLOBAL VARIABLES LIKE 'gtid_executed';
```

---

## 自解释参考答案

1. **主从复制流程**：
   - binlog → dump 线程 → I/O 线程 → relay log → SQL 线程

2. **GTID 优势**：
   - 自动定位
   - 自动故障转移
   - 避免重复执行

3. **主从延迟诊断**：
   - Seconds_Behind_Source
   - GTID 集合对比

4. **高可用方案**：
   - MGR：自动故障转移
   - 半同步：数据安全

5. **主从切换**：
   - 确认数据完整
   - 提升从库
   - 其他从库指向新主库