# 答案文件: Module 4 模块检查点

| 字段 | 值 |
|------|-----|
| module | M4 |
| lesson | L99 |
| type | checkpoint |
| 题量 | 15 |
| JSON对应文件 | 40-checkpoint-answers.json |


---

## 1. 自由回忆参考答案

1. **6 个关键参数**：
   - `max_connections`：最大连接数，3000
   - `innodb_buffer_pool_size`：缓冲池大小，物理内存的 60-70%
   - `innodb_log_file_size`：日志文件大小，256M-1G
   - `innodb_flush_log_at_trx_commit`：redo 写入策略，1（默认）
   - `sync_binlog`：binlog 写入策略，1（数据安全）
   - `sort_buffer_size`：排序缓冲区，每个连接 4M

2. **Buffer Pool 命中率**：
   ```
   命中率 = 1 - (Innodb_buffer_pool_reads / Innodb_buffer_pool_read_requests)
   ```

3. **慢查询日志**：
   - 开启：`slow_query_log=ON`, `long_query_time=1`
   - 分析：`mysqldumpslow` 或 `pt-query-digest`

4. **Performance Schema**：
   - 监控性能数据
   - 查看锁等待、SQL 执行统计

5. **读写分离优缺点**：
   - 优点：提升读性能，主库专注写
   - 缺点：主从延迟，数据不一致风险

---

## 2. 参数配置参考答案

### 推荐配置

```ini
# 连接相关
max_connections = 3000
max_user_connections = 2980
back_log = 300

# Buffer Pool：物理内存的 60-70%
innodb_buffer_pool_size = 80G
innodb_buffer_pool_instances = 8

# 日志
innodb_log_file_size = 1G
innodb_log_files_in_group = 4

# 刷盘策略
innodb_flush_log_at_trx_commit = 1
sync_binlog = 1

# 缓冲区（每个连接）
sort_buffer_size = 4M
join_buffer_size = 4M

# 超时
wait_timeout = 300
interactive_timeout = 300

# 并发
innodb_thread_concurrency = 0
innodb_read_io_threads = 8
innodb_write_io_threads = 8
```

---

## 3. 命中率计算参考答案

### 计算

```
命中率 = 1 - (Innodb_buffer_pool_reads / Innodb_buffer_pool_read_requests)
       = 1 - (150000 / 10000000)
       = 98.5%
```

### 评估

**98.5% 属于一般水平**：
- > 99%：优秀
- 98-99%：可接受
- < 98%：需要优化

### 优化方案

1. **增大 Buffer Pool**：
   ```
   innodb_buffer_pool_size = 90G  # 占用更多内存
   ```

2. **优化查询**：
   - 减少全表扫描
   - 使用覆盖索引

---

## 4. 慢查询分析参考答案

### 原因分析

1. **全表扫描**：`Rows_examined: 1000000`，`Rows_sent: 10`
2. **可能缺少索引**：`WHERE user_id = 100 AND status = 'PAID'`
3. **或者索引选择性差**

### 优化方案

```sql
-- 1. 添加索引
CREATE INDEX idx_user_status ON orders (user_id, status);

-- 2. 检查索引使用
EXPLAIN SELECT * FROM orders WHERE user_id = 100 AND status = 'PAID';

-- 3. 如果还是全表扫描，考虑：
--    - 统计信息过时：ANALYZE TABLE orders;
--    - 索引选择性差：添加更多字段到索引
```

---

## 5. 性能监控参考答案

### 监控手段

1. **慢查询日志**：记录执行时间长的查询
2. **Performance Schema**：实时监控
3. **Information Schema**：表结构和统计信息
4. **系统监控**：CPU、内存、IO、网络

### 查看执行中的查询

```sql
-- 查看当前连接和查询
SHOW PROCESSLIST;

-- 查看详细信息
SELECT * FROM information_schema.processlist WHERE info IS NOT NULL;

-- MySQL 8.0
SELECT * FROM performance_schema.threads WHERE TYPE = 'FOREGROUND';
```

### 查看锁等待

```sql
-- 查看事务和锁
SELECT * FROM information_schema.innodb_trx;
SELECT * FROM information_schema.innodb_locks;
SELECT * FROM information_schema.innodb_lock_waits;

-- MySQL 8.0
SELECT * FROM performance_schema.data_locks;
```

---

## 6. 优化方案参考答案

### 瓶颈分析

**CPU 80% + 行锁等待 50ms** → CPU 和锁争用

### 优化方案

1. **优化 SQL**：
   - 减少复杂查询
   - 添加索引

2. **分库分表**：
   - 减少单库压力
   - 水平拆分

3. **读写分离**：
   - 分流读请求
   - 减轻主库压力

4. **缓存**：
   - Redis 缓存热点数据
   - 减少数据库访问

---

## 自解释参考答案

1. **关键参数**：
   - max_connections：3000
   - innodb_buffer_pool_size：物理内存的 60-70%
   - innodb_log_file_size：256M-1G
   - innodb_flush_log_at_trx_commit：1
   - sync_binlog：1
   - sort_buffer_size：4M

2. **Buffer Pool 命中率**：
   - 1 - (reads / read_requests)
   - > 99% 为佳

3. **慢查询分析**：
   - Rows_examined vs Rows_sent
   - 添加索引

4. **性能监控**：
   - 慢查询日志
   - Performance Schema
   - 系统监控

5. **QPS 优化**：
   - 分库分表
   - 读写分离
   - 缓存