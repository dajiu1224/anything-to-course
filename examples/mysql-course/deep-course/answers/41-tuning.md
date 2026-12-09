# 答案文件: Module 4 课时 01 — 性能调优参数

| 字段 | 值 |
|------|-----|
| module | M4 |
| lesson | L1 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 41-tuning-answers.json |


---

## Learner Attempt 答案

1. **max_connections 过大问题**：
   - 每个连接占用内存（256KB - 64MB）
   - 3000 个连接可能占用 750MB - 192GB
   - 线程切换开销大
   - 可能耗尽系统资源

2. **innodb_buffer_pool_size 关系**：
   - 缓存数据页和索引页
   - 命中率 > 99% 为佳
   - 一般配置为物理内存的 60-70%

3. **innodb_flush_log_at_trx_commit 区别**：
   - `0`：每秒写盘，性能好，可能丢失 1 秒数据
   - `1`：每次提交写盘，默认，最安全
   - `2`：每次写 OS cache，性能中，OS 崩溃可能丢失

4. **sync_binlog 作用**：
   - 控制 binlog 写入磁盘的频率
   - `0`：系统自行决定
   - `1`：每次提交写盘
   - `N`：每 N 次提交写盘

---

## Completion Task 答案
| 参数 | 类型 | 说明 |
|------|------|------|
| max_connections | **全局** | 最大连接数 |
| innodb_buffer_pool_size | **全局** | 缓冲池大小 |
| innodb_flush_log_at_trx_commit | **全局** | redo 写入策略 |
| sync_binlog | **全局** | binlog 写入策略 |

---

## Independent Task 答案

### 报表系统配置

**优化报表性能**：
```ini
# 增大排序缓冲区
sort_buffer_size = 16M

# 增大连接缓冲区
join_buffer_size = 16M

# 临时表大小
tmp_table_size = 2G
max_heap_table_size = 2G
```

**避免影响线上业务**：
```sql
-- 使用低优先级
SET SESSION sql_low_priority_updates = 1;

-- 或者在从库执行报表
-- 主库：线上业务
-- 从库：报表查询
```

**方案**：读写分离
- 主库处理写入和关键查询
- 从库处理报表等分析查询

---

## Retry 答案

### 高并发写入瓶颈

**可能瓶颈**：
1. **redo log 争用**：
   - 磁盘 IO 达到上限
   - 解决：SSD、增加 redo log 文件

2. **行锁争用**：
   - 多个事务竞争同一行
   - 解决：优化业务逻辑、分片

3. **Buffer Pool 争用**：
   - 脏页刷盘慢
   - 解决：增大 Buffer Pool、优化刷盘策略

4. **binlog 争用**：
   - sync_binlog=1 导致频繁 fsync
   - 解决：sync_binlog=100 或 0

### 优化方案

**方案 1：优化 redo log**
```ini
innodb_log_file_size = 512M
innodb_log_files_in_group = 8
```

**方案 2：异步提交**
```sql
-- 使用 GTID，支持异步提交
SET SESSION wsrep_sync_wait = 0;
```

**方案 3：分库分表**
- 将写入分散到多个库/表
- 避免热点

---

## Exit Ticket 答案

1. Buffer Pool 命中率：> 99%
2. innodb_flush_log_at_trx_commit = 1：每次提交写盘
3. sort_buffer_size：连接级

---

## 自解释参考答案

1. **max_connections 不宜过大**：
   - 每个连接占用内存
   - 线程切换开销大
   - 可能耗尽系统资源

2. **Buffer Pool 命中率 < 99%**：
   - 缓冲池太小
   - 查询未命中缓存
   - 需要增大 Buffer Pool

3. **innodb_flush_log_at_trx_commit = 0 风险**：
   - 系统崩溃可能丢失 1 秒数据
   - redo log 只在内存中

4. **sort_buffer_size 是连接级**：
   - 每个连接独占
   - 500 个连接 × 4MB = 2GB