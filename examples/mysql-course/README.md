# MySQL 深度自学课程 · Build Example

This example shows how to use `anything-to-course` to generate a full MySQL self-study course and render it as an interactive HTML site.

## What's included

```
mysql-course/
├── build.py          # Markdown → HTML builder (runs with standard Python 3)
├── template.html     # HTML shell with dark/light theme, interactive quizzes
├── deep-course/      # Course source files (produced by the anything-to-course skill)
│   ├── 00-syllabus.md
│   ├── review-schedule.md
│   ├── modules/
│   │   ├── 00-index-basics/        # 3 lessons + checkpoint
│   │   ├── 01-index-optimization/  # 6 lessons + checkpoint
│   │   ├── 02-transactions/        # 3 lessons + checkpoint
│   │   ├── 03-innodb/              # 2 lessons + checkpoint
│   │   ├── 04-global-optimization/ # 1 lesson  + checkpoint
│   │   └── 05-replication/         # 2 lessons + checkpoint
│   └── answers/                    # Reference answers — hidden until after attempt
│       ├── 01-bptree.md
│       ├── 01-bptree-answers.json  # Structured answers (new skill format)
│       └── ...
└── build/            # Generated HTML (created by build.py, git-ignored)
```

## Course structure

| Module | Topics | Lessons |
|--------|--------|---------|
| M0 索引基础与执行计划 | B+Tree, EXPLAIN, index failure | 3 |
| M1 索引优化实战 | Covering index, ICP, pagination, JOIN, IN/EXISTS, COUNT | 6 |
| M2 事务与锁机制 | ACID, isolation levels, MVCC, locks, deadlock | 3 |
| M3 InnoDB 原理深入 | Architecture, Buffer Pool, redo/undo/binlog, recovery | 2 |
| M4 全局性能调优 | Key parameters, slow query analysis | 1 |
| M5 主从复制与高可用 | Replication, GTID, failover, semi-sync | 2 |

## Build HTML

Requires Python 3 (standard library only — no pip install needed):

```bash
cd examples/mysql-course
python build.py
```

This creates `build/` with:

```
build/
├── index.html                  # Course index (open this first)
├── m0-index-basics.html
├── m1-index-optimization.html
├── m2-transactions.html
├── m3-innodb.html
├── m4-global-optimization.html
└── m5-replication.html
```

Open `build/index.html` in any browser — no server needed.

## What the HTML gives you

- **Dark / light theme toggle** (preference saved in localStorage)
- **Interactive fill-in-the-blank** code snippets and table cells
  - ✔ Check answer · ↺ Reset · 🔑 Reveal
- **Self-explanation prompts** with expandable reference answers
- **Exit-ticket** answers hidden in a collapsible section
- **Full lesson answers** in a collapsed block after each lesson
- Answers are auto-saved to localStorage as you type (no server needed)
- **Export answers** to JSON for review

## How the course was generated

The `deep-course/` directory was produced by this skill with a prompt like:

```text
Use the anything-to-course skill.
Material: MySQL performance engineering (indexes, transactions, InnoDB, replication).
Audience: backend engineers comfortable with basic SQL, targeting senior-engineer interviews.
Capabilities: diagnose slow queries from EXPLAIN output; design covering indexes;
explain MVCC + locking; configure key InnoDB parameters; execute GTID failover.
Time budget: ~20 hours study + spaced reviews.
Format: markdown, self-study, attempt-before-explanation, answers separate.
Run fully autonomous.
```

The JSON answer files (`answers/*-answers.json`) follow the structured format added in the
MySQL-course extension of the skill (see `SKILL.md` § "Output Format for MySQL Courses").

## Adapting to your own course

1. Run the skill to generate your own `deep-course/` directory.
2. Copy `build.py` and `template.html` from this example.
3. Update the `MODULES` list in `build.py` to match your module directories and titles.
4. Update `find_lesson_answer_file()` if your answer file naming differs from MySQL convention.
5. Run `python build.py`.
