# MySQL 深度自学课程 · 构建示例

本示例展示如何使用 `anything-to-course` 生成完整的 MySQL 自学课程，并渲染为可交互的 HTML 站点。

## 目录内容

```
mysql-course/
├── build.py          # Markdown → HTML 构建器（纯 Python 3 标准库，无需安装依赖）
├── template.html     # HTML 模板（明暗主题 + 交互习题）
├── deep-course/      # 课程源文件（由 anything-to-course skill 生成）
│   ├── 00-syllabus.md
│   ├── review-schedule.md
│   ├── modules/
│   │   ├── 00-index-basics/        # 3 课时 + 检查点
│   │   ├── 01-index-optimization/  # 6 课时 + 检查点
│   │   ├── 02-transactions/        # 3 课时 + 检查点
│   │   ├── 03-innodb/              # 2 课时 + 检查点
│   │   ├── 04-global-optimization/ # 1 课时 + 检查点
│   │   └── 05-replication/         # 2 课时 + 检查点
│   └── answers/                    # 参考答案 — 做完题才能看
│       ├── 01-bptree.md
│       ├── 01-bptree-answers.json  # 结构化答案（skill 新格式）
│       └── ...
└── build/            # 生成的 HTML（由 build.py 创建，已 git-ignore）
```

## 课程结构

| 模块 | 主题 | 课时数 |
|------|------|--------|
| M0 索引基础与执行计划 | B+Tree、EXPLAIN、索引失效 | 3 |
| M1 索引优化实战 | 覆盖索引、ICP、分页优化、JOIN、IN/EXISTS、COUNT | 6 |
| M2 事务与锁机制 | ACID、隔离级别、MVCC、锁、死锁 | 3 |
| M3 InnoDB 原理深入 | 架构、Buffer Pool、redo/undo/binlog、恢复 | 2 |
| M4 全局性能调优 | 关键参数、慢查询分析 | 1 |
| M5 主从复制与高可用 | 复制、GTID、故障切换、半同步 | 2 |

## 构建 HTML

只需要 Python 3（标准库即可，无需 pip 安装）：

```bash
cd examples/mysql-course
python build.py
```

会在 `build/` 目录生成：

```
build/
├── index.html                  # 课程入口（先打开这个）
├── m0-index-basics.html
├── m1-index-optimization.html
├── m2-transactions.html
├── m3-innodb.html
├── m4-global-optimization.html
└── m5-replication.html
```

用任意浏览器打开 `build/index.html` 即可，无需服务器。

## HTML 提供的功能

- **明暗主题切换**（偏好保存在 localStorage）
- **交互式填空题**：代码块和表格中的空格
  - ✔ 核对答案 · ↺ 重置 · 🔑 显示答案
- **自解释提示**：可展开的参考答案
- **出口检验**：答案折叠在隐藏区
- **课后完整答案**：每课结束后的折叠块
- 答题自动保存到 localStorage（无需服务器）
- **导出答案**为 JSON 便于复习

## 课程是如何生成的

`deep-course/` 目录由本 skill 以下列提示词生成：

```text
使用 anything-to-course skill。
素材：MySQL 性能工程（索引、事务、InnoDB、主从复制）。
受众：已掌握基础 SQL 的后端工程师，目标高级工程师面试。
能力：通过 EXPLAIN 诊断慢查询；设计覆盖索引；
解释 MVCC 与锁机制；配置 InnoDB 关键参数；执行 GTID 故障切换。
时间预算：约 20 小时学习 + 间隔复习。
格式：markdown、自学、先尝试后讲解、答案分离。
全自动运行。
```

JSON 答案文件（`answers/*-answers.json`）遵循 skill 的 MySQL 课程扩展中
新增的结构化格式（见 `SKILL.md` § "Output Format for MySQL Courses"）。

## 适配你自己的课程

1. 运行 skill 生成你自己的 `deep-course/` 目录
2. 从本示例复制 `build.py` 和 `template.html`
3. 修改 `build.py` 中的 `MODULES` 列表，匹配你的模块目录和标题
4. 如果答案文件命名与 MySQL 约定不同，修改 `find_lesson_answer_file()`
5. 运行 `python build.py`
