# Module 4: 全局性能调优 - 课时 01

## Hook: 参数配置的艺术

你有一台服务器：
- CPU：32 核
- 内存：64G
- 磁盘：2T SSD

你应该如何配置 MySQL？

**在继续前，写下你的配置**：
1. `max_connections` 设多少？
2. `innodb_buffer_pool_size` 设多少？
3. `innodb_flush_log_at_trx_commit` 设多少？
4. 为什么这样配置？

---

## Learner Attempt: 系统参数

**问题**：
1. `max_connections` 过大会有什么问题？
2. `innodb_buffer_pool_size` 与性能的关系？
3. `innodb_flush_log_at_trx_commit` 三种取值的区别？
4. `sync_binlog` 的作用？

---

## Principle: 关键参数配置

### max_connections（最大连接数）

**默认值**：151

**配置考虑**：
```sql
-- 每个连接最少占用 256KB，最多 64MB
-- 3000 个连接：
--   最小内存：3000 * 256KB = 750MB
--   最大内存：3000 * 64MB = 192GB
```

**建议配置**：
```ini
max_connections = 3000
max_user_connections = 2980  # 留 20 个给 DBA
back_log = 300  # TCP listen 队列大小
```

**监控指标**：
```sql
-- 查看当前连接数
SHOW STATUS LIKE 'Threads_connected';

-- 查看最大连接数
SHOW STATUS LIKE 'Max_used_connections';

-- 如果 Max_used_connections / max_connections > 0.8，需要调大
```

### innodb_buffer_pool_size（缓冲池大小）

**作用**：缓存数据页和索引页

**建议配置**：
```ini
# 物理内存的 60% - 70%
innodb_buffer_pool_size = 40G

# 实例数（多实例部署）
innodb_buffer_pool_instances = 8
```

**监控指标**：
```sql
-- 查看缓冲池命中率
SHOW STATUS LIKE 'Innodb_buffer_pool_read%';

-- 命中率 = 1 - (Innodb_buffer_pool_reads / Innodb_buffer_pool_read_requests)
-- 应该 > 99%
```

### innodb_flush_log_at_trx_commit（redo log 写入策略）

| 值 | 含义 | 性能 | 安全性 | 适用场景 |
|----|------|------|--------|----------|
| 0 | 每秒写盘 | 最快 | 低 | 日志类应用 |
| 1 | 每次提交写盘 | 最慢 | 高 | 默认，金融类 |
| 2 | 每次写 OS cache | 中 | 中 | 可接受 OS 崩溃丢失 |

**建议配置**：
```ini
innodb_flush_log_at_trx_commit = 1  # 默认，数据安全
```

### sync_binlog（binlog 写入策略）

| 值 | 含义 | 性能 | 安全性 |
|----|------|------|--------|
| 0 | 系统自行决定 | 最快 | 低 |
| 1 | 每次提交写盘 | 最慢 | 高 |
| N | 每 N 次提交写盘 | 中 | 中 |

**建议配置**：
```ini
sync_binlog = 1  # 数据安全
```

### 其他关键参数

```ini
# 排序缓冲区（每个连接）
sort_buffer_size = 4M

# 连接缓冲区（每个连接）
join_buffer_size = 4M

# 事务锁等待超时
innodb_lock_wait_timeout = 10

# 并发线程数
innodb_thread_concurrency = 64
```

---

## Worked Example: 参数调优案例

### 场景：电商网站

服务器配置：
- CPU：32 核
- 内存：64G
- 磁盘：2T SSD

**目标**：支持 5000 QPS，数据安全

### 配置方案

```ini
[mysqld]
# 连接相关
max_connections = 3000
max_user_connections = 2980
back_log = 300

# 缓冲池
innodb_buffer_pool_size = 40G
innodb_buffer_pool_instances = 8

# 日志
innodb_flush_log_at_trx_commit = 1
sync_binlog = 1
innodb_log_file_size = 256M
innodb_log_files_in_group = 4

# 排序和连接
sort_buffer_size = 4M
join_buffer_size = 4M

# 锁和并发
innodb_lock_wait_timeout = 10
innodb_thread_concurrency = 0  # 0 表示不限制

# 其他
wait_timeout = 300
interactive_timeout = 300
```

### 性能预期

| 指标 | 预期值 |
|------|--------|
| QPS | 5000+ |
| 命中率 | > 99% |
| 延迟 | < 10ms |

---

## Contrast: 安全 vs 性能

### 场景 1：金融系统

**要求**：数据零丢失

**配置**：
```ini
innodb_flush_log_at_trx_commit = 1
sync_binlog = 1
```

**预期**：
- QPS：1000-2000
- 延迟：较高
- 数据安全性：最高

### 场景 2：日志系统

**要求**：高性能，可容忍少量丢失

**配置**：
```ini
innodb_flush_log_at_trx_commit = 2
sync_binlog = 100
```

**预期**：
- QPS：5000+
- 延迟：低
- 数据安全性：中等（最多丢失 100 个事务）

### 场景 3：临时数据

**要求**：极致性能

**配置**：
```ini
innodb_flush_log_at_trx_commit = 0
sync_binlog = 0
```

**预期**：
- QPS：10000+
- 延迟：最低
- 数据安全性：低（可能丢失 1 秒数据）

---

## Self-explanation Prompts

1. **为什么 max_connections 不宜过大？**
   - 每个连接占用内存
   - 线程切换开销大

2. **Buffer Pool 命中率低于 99% 说明什么？**
   - 缓冲池太小
   - 查询未命中缓存，频繁读盘

3. **为什么 redo log 设置为 0 有风险？**
   - 系统崩溃可能丢失 1 秒数据

4. **sort_buffer_size 是全局还是连接级？**
   - 连接级（每个连接独占）

---

## Completion Task

**填空**：

| 参数 | 类型 | 说明 |
|------|------|------|
| max_connections | ____ | 最大连接数 |
| innodb_buffer_pool_size | ____ | 缓冲池大小 |
| innodb_flush_log_at_trx_commit | ____ | redo 写入策略 |
| sync_binlog | ____ | binlog 写入策略 |

---

## Independent Task

**场景：报表系统**

**需求**： nightly 报表，大量聚合查询

**任务**：
1. 如何配置参数以优化报表性能？
2. 如何避免影响线上业务？

**不要查阅答案前，写下你的方案**：

---

## Feedback

见 `answers/41-tuning.md`

---

## Retry

**新场景：高并发写入**

**问题**：
1. 写入 QPS 达到 10000，性能瓶颈在哪里？
2. 如何优化？

---

## Exit Ticket

1. Buffer Pool 命中率应该达到多少？（答案：> 99%）

2. `innodb_flush_log_at_trx_commit = 1` 的含义？（答案：每次提交写盘）

3. sort_buffer_size 是什么级别？（答案：连接级）