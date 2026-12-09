# Examples

## What's here

- **[`example-course/sql-for-analysts/`](example-course/sql-for-analysts/)** — a complete course produced by this skill, unedited. Input: a short topic brief ("teach SQL filtering and aggregation to analysts who know Excel but not SQL, ~4 hours total") plus a table schema. Every structural element the skill promises is in there — start with the [syllabus](example-course/sql-for-analysts/00-syllabus.md).
- **[`mysql-course/`](mysql-course/)** — a full MySQL performance engineering course (17 lessons across 6 modules) with an HTML builder. Run `python build.py` inside the folder to generate a browsable interactive site with fill-in-the-blank exercises, dark/light theme, and collapsible answer blocks. See [`mysql-course/README.md`](mysql-course/README.md) for details.
- **[`sample-lesson.md`](sample-lesson.md)** — a single standalone lesson excerpt from a different domain (product management), if you want the 2-minute version.

## What to look at in the SQL example course

| Claim in the README | Where to see it |
|---|---|
| Learner attempts before the explanation | any lesson, the "Before reading on" block |
| Answers physically separate from tasks | tasks point to [`answers/`](example-course/sql-for-analysts/answers/) — nothing to peek at mid-lesson |
| Feedback explains the *cause*, demands a retry | [`answers/module-1.md`](example-course/sql-for-analysts/answers/module-1.md) |
| Exit tickets reach back to earlier lessons | end of [lesson 2.1](example-course/sql-for-analysts/modules/02-aggregation/01-group-by-having.md) |
| Checkpoint tasks don't name the method | [module 2 checkpoint](example-course/sql-for-analysts/modules/02-aggregation/99-checkpoint.md), task 3 |
| Spaced review plan with retrieval tasks | [`review-schedule.md`](example-course/sql-for-analysts/review-schedule.md) |
| Confidence calibration | every independent task ("rate your confidence first") |

## What to look at in the MySQL course

| Feature | Where to see it |
|---|---|
| Interactive fill-in-the-blank | any lesson HTML after running `build.py` |
| JSON structured answers | `deep-course/answers/*-answers.json` |
| Markdown answers with metadata table | `deep-course/answers/*.md` (top of each file) |
| 11-step lesson flow | any `deep-course/modules/*/01-*.md` |
| Module checkpoints | `deep-course/modules/*/99-checkpoint.md` |

## Reproduce it

With the skill installed, this is the kind of prompt that produced the SQL example:

> Turn this into a course: audience — data analysts comfortable with Excel, zero SQL; goal — filter and aggregate production tables on their own; time budget — about 4 hours plus reviews; material — our `orders` table schema below. [schema]

For the MySQL course:

> Use the anything-to-course skill. Material: MySQL performance engineering (indexes, transactions, InnoDB, replication). Audience: backend engineers comfortable with basic SQL, targeting senior-engineer interviews. Time budget: ~20 hours. Run fully autonomous.
