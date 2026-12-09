# Module 3: InnoDB 原理深入 - 课时 02

## Hook: binlog 恢复的真相

你有一个生产数据库，某天早上发现数据被误删：

```sql
-- 某个开发误执行了
DELETE FROM orders WHERE created_at > '2020-01-01';
```

你发现时已经是下午，MySQL 从库有延迟，主库数据已丢失。

**在继续前，写下你的分析**：
1. 如何使用 binlog 恢复数据？
2. 恢复过程中需要注意什么？
3. 如何避免误操作？

---

## Learner Attempt: binlog 恢复流程

**问题**：
1. binlog 的格式有哪些？
2. 如何使用 mysqlbinlog 工具？
3. 如何从 binlog 中提取特定事务？
4. 恢复数据的步骤是什么？

---

## Principle: binlog 恢复实操

### binlog 格式

**STATEMENT 格式**：
```sql
-- 记录 SQL 语句
DELETE FROM orders WHERE created_at > '2020-01-01';
```
- 优点：日志小
- 缺点：某些函数无法正确恢复（UUID、NOW() 等）

**ROW 格式**：
```sql
-- 记录每一行的变化
DELETE FROM orders WHERE id = 1;
DELETE FROM orders WHERE id = 2;
-- ...
```
- 优点：精确恢复，支持所有语句
- 缺点：日志大

**MIXED 格式**：
- STATEMENT 和 ROW 的混合
- 根据语句自动选择格式

### mysqlbinlog 工具

**基本用法**：
```bash
# 查看 binlog 内容
mysqlbinlog /var/lib/mysql/binlog.000001

# 查看指定数据库的 binlog
mysqlbinlog --database=test /var/lib/mysql/binlog.000001

# 查看指定时间范围的 binlog
mysqlbinlog --start-datetime="2024-01-01 00:00:00" \
            --stop-datetime="2024-01-02 00:00:00" \
            /var/lib/mysql/binlog.000001

# 查看指定位置的 binlog
mysqlbinlog --start-position=1234 \
            --stop-position=5678 \
            /var/lib/mysql/binlog.000001
```

**解析 ROW 格式**：
```bash
# 使用 --verbose 解析 ROW 格式
mysqlbinlog --verbose --verbose /var/lib/mysql/binlog.000001

# 只显示指定表的变更
mysqlbinlog --verbose --verbose \
            --database=test --table=orders \
            /var/lib/mysql/binlog.000001
```

---

## Worked Example: binlog 恢复实战

### 场景 1: 误删数据恢复

**误操作**：
```sql
-- 10:00 执行了错误的 DELETE
DELETE FROM orders WHERE status = 'TEMP';
```

**恢复步骤**：

**步骤 1：查看当前 binlog 位置**
```sql
SHOW MASTER STATUS;
-- 输出：
-- File: mysql-bin.000010
-- Position: 123456
-- Binlog_Do_DB:
-- Binlog_Ignore_DB:
```

**步骤 2：查看 binlog 内容**
```bash
# 查看指定时间范围
mysqlbinlog --start-datetime="2024-01-01 09:55:00" \
            --stop-datetime="2024-01-01 10:05:00" \
            --database=shop \
            --verbose --verbose \
            /var/lib/mysql/mysql-bin.000010 > /tmp/recover.sql
```

**步骤 3：提取需要的 SQL**
```bash
# 查看恢复文件
less /tmp/recover.sql

# 找到 DELETE 语句的位置
# 假设 DELETE 语句的开始位置是 5000，结束位置是 6000
```

**步骤 4：反转 SQL（生成 INSERT）**
```bash
# 使用 mysqlbinlog 的 --flashback 选项（需要编译支持）
mysqlbinlog --flashback /var/lib/mysql/mysql-bin.000010

# 或者手动反转
# DELETE -> INSERT
# INSERT -> DELETE
# UPDATE -> 反转 SET 字段
```

**步骤 5：执行恢复**
```sql
-- 在测试库验证 SQL
mysql -u root -p test < /tmp/recover.sql

-- 验证数据正确后，在生产库执行
mysql -u root -p shop < /tmp/recover.sql
```

### 场景 2: 指定表恢复

**误操作**：
```sql
-- 误更新了 users 表
UPDATE users SET status = 0;
```

**恢复步骤**：

```bash
# 只提取 users 表的变更
mysqlbinlog --start-datetime="2024-01-01 09:55:00" \
            --stop-datetime="2024-01-01 10:05:00" \
            --database=shop \
            --table=users \
            --verbose --verbose \
            /var/lib/mysql/mysql-bin.000010 > /tmp/users_recover.sql

# 或者使用 grep 过滤
mysqlbinlog --verbose --verbose /var/lib/mysql/mysql-bin.000010 | \
grep -A 20 "### UPDATE shop.users" > /tmp/users_recover.sql
```

### 场景 3: GTID 恢复

**使用 GTID**：
```bash
# 查看 GTID 信息
SHOW BINLOG EVENTS IN 'mysql-bin.000010';

# 使用 GTID 恢复
mysqlbinlog --include-gtids='3E11FA47-71CA-11E1-9E33-C80AA9429562:1-100' \
            /var/lib/mysql/mysql-bin.000010 > /tmp/gtid_recover.sql

# 排除某些 GTID
mysqlbinlog --exclude-gtids='3E11FA47-71CA-11E1-9E33-C80AA9429562:50' \
            /var/lib/mysql/mysql-bin.000010 > /tmp/gtid_recover.sql
```

---

## Contrast: 不同恢复方案对比

| 方案 | 优点 | 缺点 | 适用场景 |
|------|------|------|----------|
| binlog 恢复 | 精确恢复，支持时间点 | 需要 binlog 完整，操作复杂 | 误删/误更新 |
| 物理备份恢复 | 快速恢复，数据完整 | 只能恢复到备份时刻 | 灾难恢复 |
| 从库切换 | 快速恢复服务 | 可能有延迟，数据不完整 | 高可用切换 |
| 逻辑备份恢复 | 跨版本兼容 | 恢复慢，不支持时间点 | 迁移/备份 |

### 误操作类型与恢复方案

| 误操作 | 恢复方案 | 难度 |
|--------|----------|------|
| DELETE | binlog 反向生成 INSERT | 中 |
| UPDATE | binlog 反向生成 UPDATE | 中 |
| DROP TABLE | 从备份恢复 + binlog 增量 | 高 |
| DROP DATABASE | 从备份恢复 + binlog 增量 | 高 |
| TRUNCATE | 从备份恢复 + binlog 增量 | 高 |

---

## Self-explanation Prompts

1. **为什么 ROW 格式比 STATEMENT 格式更精确？**
   - ROW 记录每一行的变化
   - 不依赖 SQL 语句的上下文

2. **mysqlbinlog --verbose 的作用？**
   - 解析 ROW 格式为可读的 SQL
   - 显示每行的变更详情

3. **如何确保 binlog 恢复的正确性？**
   - 在测试库先验证
   - 检查恢复的 SQL 是否符合预期
   - 备份当前数据后再恢复

4. **为什么恢复前要备份当前数据？**
   - 防止恢复失败导致数据完全丢失
   - 可以回滚恢复操作

---

## Completion Task

**填空**：

binlog 恢复步骤：
1. ______（查看 binlog 位置）
2. ______（提取 binlog 内容）
3. ______（反转 SQL 或提取需要的 SQL）
4. ______（在测试库验证）
5. ______（在生产库执行）

---

## Independent Task

**场景：误删整张表**

```sql
-- 误操作
DROP TABLE orders;
```

**任务**：
1. 如何恢复？
2. 恢复步骤是什么？
3. 如何避免再次发生？

**不要查阅答案前，写下你的方案**：

---

## Feedback

见 `answers/32-binlog-recovery.md`

---

## Retry

**新场景：主从延迟恢复**

从库延迟 1 小时，主库误删数据。

**问题**：
1. 如何恢复从库？
2. 如何避免延迟带来的影响？

---

## Exit Ticket

1. binlog 恢复的前提条件？（答案：binlog 必须完整且可读）

2. ROW 格式的优势？（答案：精确恢复，支持所有语句）

3. 恢复前为什么要备份当前数据？（答案：防止恢复失败导致数据完全丢失）