# Module 4: 全局性能调优 - 模块检查点

## 检查点内容

本模块覆盖了系统参数配置和性能调优。通过本检查点，验证你是否掌握了以下核心能力。

---

## 1. 自由回忆

1. 6 个关键 MySQL 参数及其推荐配置
2. Buffer Pool 命中率的计算方法
3. 慢查询日志的配置和分析
4. Performance Schema 的作用
5. 读写分离的优缺点

---

## 2. 参数配置

### 场景

服务器配置：32核 CPU，128GB 内存，2TB NVMe SSD

**问题**：为高并发 OLTP 系统配置以下参数：

| 参数 | 推荐值 | 说明 |
|------|--------|------|
| max_connections | | |
| innodb_buffer_pool_size | | |
| innodb_log_file_size | | |
| innodb_flush_log_at_trx_commit | | |
| sync_binlog | | |
| sort_buffer_size | | |
| join_buffer_size | | |
| wait_timeout | | |

---

## 3. 命中率计算

### 场景

监控数据：
```sql
SHOW STATUS LIKE 'Innodb_buffer_pool%';

-- Innodb_buffer_pool_read_requests: 10000000
-- Innodb_buffer_pool_reads: 150000
-- Innodb_buffer_pool_write_requests: 500000
-- Innodb_buffer_pool_pages_dirty: 1000
-- Innodb_buffer_pool_pages_total: 65536
```

**问题**：
1. 计算 Buffer Pool 命中率
2. 命中率是否健康？
3. 如果命中率低，如何优化？

---

## 4. 慢查询分析

### 场景

慢查询日志：
```
# Time: 2024-01-01T12:00:00.000000Z
# User@Host: app[app] @ localhost []
# Query_time: 5.234567  Lock_time: 0.000123  Rows_sent: 10  Rows_examined: 1000000
SET timestamp=1704105600;
SELECT * FROM orders WHERE user_id = 100 AND status = 'PAID';
```

**问题**：
1. 分析这个慢查询的原因
2. 提出优化方案

---

## 5. 性能监控

### 场景

**问题**：
1. 除了慢查询日志，还有哪些性能监控手段？
2. 如何查看当前正在执行的查询？
3. 如何查看锁等待情况？

---

## 6. 优化方案

### 场景

**现象**：系统 QPS 达到 5000 时，响应时间明显增加

**监控数据**：
- CPU 使用率：80%
- 内存使用率：70%
- Buffer Pool 命中率：99.5%
- 行锁等待时间：50ms

**问题**：
1. 可能的瓶颈是什么？
2. 如何进一步优化？

---

## 检查点答案

见 `answers/40-checkpoint.md`

---

## 错题回顾

重点复习：
- 关键参数配置
- Buffer Pool 命中率
- 慢查询分析
- 性能监控手段