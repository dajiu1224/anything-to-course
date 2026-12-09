# Module 3: InnoDB 原理深入 - 课时 01

## Hook: redo log 的秘密

你执行一个简单的更新：

```sql
UPDATE users SET balance = balance + 100 WHERE id = 1;
```

这个操作涉及：
1. 读取数据页到 Buffer Pool
2. 更新 Buffer Pool 中的数据
3. 写 redo log
4. 写 binlog
5. 提交事务

**在继续前，写下你的分析**：
1. 为什么不能直接更新磁盘文件？
2. redo log 和 binlog 的区别是什么？
3. 为什么需要两份日志？

---

## Learner Attempt: InnoDB 架构

**问题**：
1. MySQL 的逻辑架构分为哪两层？
2. Server 层包含哪些组件？
3. 事务提交时，redo log 的写入策略有哪些？
4. Buffer Pool 的作用是什么？

---

## Principle: InnoDB 核心原理

### MySQL 逻辑架构

```
┌─────────────────────────────────────────────────────────┐
│                   Server Layer                          │
│  ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │ 连接器  │  │ 查询缓存  │  │ 分析器   │  │ 优化器  │ │
│  └─────────┘  └──────────┘  └──────────┘  └─────────┘ │
│                         │                               │
│                  ┌──────┴──────┐                        │
│                  │ 执行器      │                        │
│                  └──────┬──────┘                        │
└─────────────────────────────────────────────────────────┘
                    │
        ┌───────────▼─────────────┐
        │     Storage Engine      │
        │  ┌──────────────────┐   │
        │  │  InnoDB          │   │
        │  │  - Buffer Pool   │   │
        │  │  - Redo Log      │   │
        │  │  - Undo Log      │   │
        │  │  - Index         │   │
        │  └──────────────────┘   │
        └─────────────────────────┘
```

### Server 层组件

| 组件 | 作用 |
|------|------|
| 连接器 | 建立连接、认证、权限管理 |
| 查询缓存 | 缓存查询结果（MySQL 8.0 已移除） |
| 分析器 | 词法分析、语法分析 |
| 优化器 | 选择执行计划、索引 |
| 执行器 | 执行查询、调用存储引擎接口 |

### Redo Log（重做日志）

**作用**：实现事务的持久性（Durability）和 crash-safe

**写入策略**（`innodb_flush_log_at_trx_commit`）：

| 值 | 含义 | 性能 | 安全性 |
|----|------|------|--------|
| 0 | 每秒写盘 | 最快 | 低（可能丢失 1 秒数据） |
| 1 | 每次提交写盘 | 最慢 | 高（默认） |
| 2 | 每次写 OS cache | 中 | 中（OS 崩溃可能丢失） |

**循环写入**：
```
[redolog 0] ──→ [redolog 1] ──→ [redolog 0]
 ↑                                              ↓
 └──────────────────────────────────────────────┘
 write pos (当前位置)
 checkpoint (擦除位置)
```

### Undo Log（回滚日志）

**作用**：
1. 事务回滚
2. MVCC 版本链
3. 保证原子性

**版本链**：
```
Row (v3) ← DB_ROLL_PTR → Row (v2) ← DB_ROLL_PTR → Row (v1)
```

### Buffer Pool

**作用**：缓存数据页和索引页，减少磁盘 IO

**LRU 算法**：
- 新数据插入到 midpoint（靠近 tail）
- 热数据向上移动
- 冷数据被淘汰

**脏页刷盘**：
- 通过 checkpoint 机制
- 定期刷盘或 buffer pool 满时刷盘

---

## Worked Example: 事务提交流程

### 场景：更新账户余额

表结构：
```sql
CREATE TABLE accounts (
  id INT PRIMARY KEY,
  name VARCHAR(50),
  balance INT
);
```

执行：
```sql
UPDATE accounts SET balance = 2000 WHERE id = 1;
```

### 执行步骤

**步骤 1：连接器**
```
客户端 → TCP 握手 → 用户认证 → 权限检查 → 建立连接
```

**步骤 2：分析器**
```
词法分析：SELECT/UPDATE/SET/WHERE/id/=
语法分析：生成语法树
```

**步骤 3：优化器**
```
选择执行计划：
- 使用主键索引
- 精准匹配 id=1
```

**步骤 4：执行器 + InnoDB**
```
1. 检查权限
2. 打开表
3. 调用 InnoDB 接口

InnoDB 内部：
4. 从磁盘读取 id=1 的数据页到 Buffer Pool
5. 记录旧值到 undo log
6. 更新 Buffer Pool 中的数据
7. 写 redo log（在 redo log buffer 中）
8. 写 binlog
9. 更新 redo log commit 标记
10. 返回成功
```

### redo log 写入流程

```
事务提交：
1. redo log buffer → redo log file (OS cache)
2. 根据 innodb_flush_log_at_trx_commit 决定是否 fsync
3. 写 binlog
4. fsync binlog（根据 sync_binlog）
5. 返回事务成功
```

---

## Contrast: redo log vs binlog

| 特性 | redo log | binlog |
|------|----------|--------|
| 层级 | InnoDB 层 | Server 层 |
| 格式 | 物理日志（页级） | 逻辑日志（SQL 或行） |
| 内容 | 某页做了某修改 | 所有修改操作 |
| 循环写 | 是 | 否（追加写） |
| 用途 | crash-safe、数据恢复 | 主从复制、数据恢复 |
| 大小 | 固定大小 | 不限（可配置） |

### 为什么需要两份日志？

**历史原因**：
- 最初只有 MyISAM 引擎，只有 binlog
- MyISAM 没有 crash-safe 能力
- InnoDB 作为插件引入，需要自己的日志系统

**各司其职**：
- redo log：保证 InnoDB 的 crash-safe
- binlog：用于主从复制和归档恢复

---

## Self-explanation Prompts

1. **为什么不能直接更新磁盘文件？**
   - 磁盘随机 IO 性能差
   - 直接更新无法保证原子性

2. **redo log 为什么是物理日志？**
   - 记录的是"哪个页做了什么修改"
   - 不记录完整的 SQL

3. **为什么 redo log 可以循环写？**
   - 通过 checkpoint 机制
   - 已持久化的数据不需要保留

4. **Buffer Pool 如何减少 IO？**
   - 缓存数据页
   - 读操作先查缓存
   - 写操作先写缓存

---

## Completion Task

**填空**：

MySQL 逻辑架构分为 ______ 层和 ______ 层。

InnoDB 的核心组件：
- ______：缓存数据页
- ______：实现 crash-safe
- ______：实现回滚和 MVCC

---

## Independent Task

**场景：高并发更新**

表结构：
```sql
CREATE TABLE counters (
  id INT PRIMARY KEY,
  value INT
);
```

**任务**：
1. 解释为什么高并发更新 counters 表性能差
2. 提出优化方案（不改变表结构）

**不要查阅答案前，写下你的分析**：

---

## Feedback

见 `answers/31-innodb-core.md`

---

## Retry

**新场景：大事务**

执行：
```sql
UPDATE orders SET status = 'PROCESSED' WHERE created_at < '2024-01-01';
-- 影响 100 万行
```

**问题**：
1. 大事务有什么影响？
2. 如何优化？

---

## Exit Ticket

1. redo log 和 binlog 的主要区别？（答案：层级、格式、用途）

2. 为什么不能直接更新磁盘？（答案：随机 IO 性能差）

3. Buffer Pool 的作用？（答案：缓存数据页，减少磁盘 IO）