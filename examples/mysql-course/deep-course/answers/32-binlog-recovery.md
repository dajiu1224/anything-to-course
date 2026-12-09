# 答案文件: Module 3 课时 02 — binlog 恢复

| 字段 | 值 |
|------|-----|
| module | M3 |
| lesson | L2 |
| type | lesson |
| 题量 | 17 |
| JSON对应文件 | 32-binlog-recovery-answers.json |


---

## Learner Attempt 答案

1. **binlog 格式**：
   - STATEMENT：记录 SQL 语句，日志小，但某些函数无法正确恢复
   - ROW：记录每一行的变化，精确恢复，日志大
   - MIXED：STATEMENT 和 ROW 的混合

2. **mysqlbinlog 工具**：
   - 查看 binlog：`mysqlbinlog /var/lib/mysql/binlog.000001`
   - 查看时间范围：`--start-datetime` 和 `--stop-datetime`
   - 查看位置：`--start-position` 和 `--stop-position`
   - 解析 ROW 格式：`--verbose --verbose`

3. **提取特定事务**：
   - 使用时间范围：`--start-datetime` / `--stop-datetime`
   - 使用位置：`--start-position` / `--stop-position`
   - 使用 GTID：`--include-gtids` / `--exclude-gtids`

4. **恢复数据步骤**：
   - 查看 binlog 位置
   - 提取 binlog 内容
   - 反转 SQL（DELETE -> INSERT）
   - 在测试库验证
   - 在生产库执行

---

## Completion Task 答案

binlog 恢复步骤：
1. **SHOW MASTER STATUS**（查看 binlog 位置）
2. **mysqlbinlog 提取**（提取 binlog 内容）
3. **反转 SQL**（反转 SQL 或提取需要的 SQL）
4. **测试库验证**（在测试库验证）
5. **生产库执行**（在生产库执行）

---

## Independent Task 答案

### DROP TABLE 恢复方案

**方案 1：从备份恢复 + binlog 增量**

**步骤 1：找到 DROP TABLE 前的备份**
- 找到最后一次全量备份
- 确认备份时间点

**步骤 2：恢复备份**
```bash
mysql -u root -p shop < /path/to/backup.sql
```

**步骤 3：提取 binlog 增量**
```bash
# 找到备份时的 binlog 位置
SHOW MASTER STATUS;  -- 在备份时执行

# 提取备份后的 binlog
mysqlbinlog --start-position=备份时的位置 \
            --stop-datetime="DROP TABLE 时间" \
            /var/lib/mysql/mysql-bin.* > /tmp/incremental.sql
```

**步骤 4：执行增量恢复**
```bash
mysql -u root -p shop < /tmp/incremental.sql
```

### 避免再次发生的方案

1. **权限控制**：
   - 开发账号只有 SELECT、INSERT、UPDATE、DELETE
   - 不授予 DROP、ALTER 权限

2. **操作审计**：
   - 开启 general log 或 audit log
   - 记录所有 DDL 操作

3. **操作流程**：
   - DDL 操作需要双人复核
   - 使用迁移工具（如 pt-online-schema-change）

4. **测试环境**：
   - 所有操作先在测试环境验证
   - 测试通过后再在生产环境执行

---

## Retry 答案

### 从库延迟恢复

**问题**：
1. 主库误删数据，从库延迟 1 小时
2. 从库可能还没有同步误删操作

**恢复方案**：

**方案 1：从延迟从库恢复**
```bash
# 1. 停止从库复制
STOP REPLICA;

# 2. 确认从库数据状态
SHOW REPLICA STATUS\G

# 3. 提取从库的 binlog（如果有）
mysqlbinlog /var/lib/mysql/mysql-bin.000001 > /tmp/replica_binlog.sql

# 4. 在从库上执行恢复
mysql -u root -p shop < /tmp/recover.sql
```

**方案 2：从其他从库恢复**
- 如果有其他从库没有延迟，从那里恢复数据
- 或者使用其他从库作为备份源

**方案 3：使用备份 + binlog**
- 从备份恢复到误删前的状态
- 使用 binlog 增量恢复到当前状态

### 避免延迟影响的方案

1. **监控延迟**：
   - 定期检查 `Seconds_Behind_Source`
   - 设置告警（延迟 > 30 秒）

2. **半同步复制**：
   - 配置半同步复制
   - 确保数据至少复制到一个从库

3. **级联复制**：
   - 主库 → 从库1 → 从库2
   - 减少主库压力

---

## Exit Ticket 答案

1. binlog 恢复前提：binlog 必须完整且可读
2. ROW 格式优势：精确恢复，支持所有语句
3. 恢复前备份：防止恢复失败导致数据完全丢失

---

## 自解释参考答案

1. **ROW 格式更精确**：
   - ROW 记录每一行的变化
   - 不依赖 SQL 语句的上下文
   - 支持所有语句（包括函数、存储过程）

2. **mysqlbinlog --verbose 作用**：
   - 解析 ROW 格式为可读的 SQL
   - 显示每行的变更详情
   - 便于理解和验证

3. **确保恢复正确性**：
   - 在测试库先验证
   - 检查恢复的 SQL 是否符合预期
   - 备份当前数据后再恢复

4. **恢复前备份当前数据**：
   - 防止恢复失败导致数据完全丢失
   - 可以回滚恢复操作
   - 提供额外的安全保障