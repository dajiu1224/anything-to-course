# -*- coding: utf-8 -*-
"""
MySQL 深度课程 Markdown -> HTML 构建器（含交互习题）

用法：
    cd examples/mysql-course
    python build.py

输出 HTML 在 build/ 目录下（脚本目录相对路径）。
若想自定义输出目录，修改下方 OUTPUT_DIR。
"""
import re, os, html as H

_HERE = os.path.dirname(os.path.abspath(__file__))

MODULES_DIR = os.path.join(_HERE, "deep-course", "modules")
ANSWERS_DIR = os.path.join(_HERE, "deep-course", "answers")
OUTPUT_DIR  = os.path.join(_HERE, "build")
TPL = os.path.join(_HERE, "template.html")

MODULES = [
    ("00-index-basics",       "m0-index-basics.html",       "M0 索引基础与执行计划", "读懂 EXPLAIN，设计联合索引，解释 B+Tree 查找路径", 3),
    ("01-index-optimization", "m1-index-optimization.html", "M1 索引优化实战",       "覆盖索引、ICP、分页、JOIN、IN vs EXISTS、COUNT", 6),
    ("02-transactions",       "m2-transactions.html",       "M2 事务与锁机制",       "ACID、隔离级别、MVCC、行锁/间隙锁/死锁", 3),
    ("03-innodb",             "m3-innodb.html",             "M3 InnoDB 原理深入",    "Server 层、Buffer Pool、redo/undo/binlog、crash-safe", 2),
    ("04-global-optimization","m4-global-optimization.html","M4 全局性能调优",       "关键参数配置、慢查询分析、性能监控", 1),
    ("05-replication",        "m5-replication.html",        "M5 主从复制与高可用",   "GTID 复制、故障切换、半同步复制", 2),
]

SECTION_MAP = [
    (r"Hook|场景", "hook-card"),
    (r"预测|尝试", "try-card"),
    (r"设计动机", "design-card"),
    (r"完成任务|独立任务", "exercise"),
    (r"自我解释", "self-explain"),
    (r"出口检验", "exit-check"),
]

CODE_LINE_RULES = [
    (r"interrupt(After|Before)|InterruptConfig", "hl-pause"),
    (r"maxSteps|maxToolCallingRoundTrips|4 \* maxSteps", "hl-step"),
    (r"catch\s*\(|throw |rethrow", "hl-err"),
    (r"graphType", "hl-route"),
]

KEY_TERMS = [
    "interruptBefore", "interruptAfter", "maxSteps", "maxToolCallingRoundTrips",
    "AiServices", "StateGraph", "CompileConfig", "CompiledGraph", "GraphInput",
    "BaseCheckpointSaver", "MessageWindowChatMemory", "@Tool",
    "checkpointSaver", "yieldRun", "guarded",
]

ROW_WARN = re.compile(r"易错|禁止|不要|必须|⚠|注意|反例|错误")
CELL_WARN = re.compile(r"(易错|禁止|不要|必须|⚠|反例|错误|危险)")

# ═══ 答案提取 ═══
def extract_fill_answers(ans_md):
    """从答案 md 提取填空题答案
    支持两种格式：
    1. 代码填空题：| 空 | 答案 |（A/B/C 等）
    2. 表格填空题：| ID | 答案 |（T{table_id}-R{row}C{col} 等）
    """
    answers = {}
    lines = ans_md.split("\n")
    i = 0
    
    # 提取代码填空题答案（| 空 | 答案 |）
    while i < len(lines):
        if re.match(r"\|\s*空\s*\|", lines[i]):
            i += 1
            # 跳过分隔线
            if i < len(lines) and re.match(r"\|[-:\s|]+\|", lines[i]):
                i += 1
            # 读取答案行
            while i < len(lines) and lines[i].strip().startswith("|"):
                m = re.match(r"\|\s*([A-Za-z])\s*\|(.+?)\|", lines[i])
                if m:
                    key = m.group(1).strip().upper()
                    val = m.group(2).strip()
                    # 去掉反引号和 HTML 标签
                    val = re.sub(r"`", "", val)
                    val = re.sub(r"<[^>]+>", "", val)
                    answers[key] = val
                elif not re.match(r"\|[-:\s|]+\|", lines[i]):
                    break
                i += 1
            break
        i += 1
    
    # 提取表格填空题答案（| ID | 答案 | 格式：T{table_id}-R{row}C{col}）
    i = 0
    while i < len(lines):
        if re.search(r"表格填空题答案", lines[i], re.IGNORECASE):
            i += 1
            # 跳过 ## 标题和分隔线
            while i < len(lines) and (lines[i].startswith("#") or re.match(r"\|[-:\s|]+\|", lines[i]) or not lines[i].strip().startswith("|")):
                i += 1
            # 读取答案行
            while i < len(lines) and lines[i].strip().startswith("|"):
                # 格式：| T1-R1C4 | 会话图 |，跳过分隔线
                if re.match(r"\|[-:\s|]+\|", lines[i]):
                    i += 1
                    continue
                # 匹配 T{n}-R{row}C{col}
                m = re.match(r"\|\s*(T\d+-R\d+C\d+)\s*\|(.+?)\|", lines[i])
                if m:
                    key = m.group(1).strip()
                    val = m.group(2).strip()
                    # 去掉反引号和 HTML 标签
                    val = re.sub(r"`", "", val)
                    val = re.sub(r"<[^>]+>", "", val)
                    answers[key] = val
                i += 1
            break
        i += 1
    
    return answers

def simplify_answer_md(ans_md):
    """精简答案 markdown 内容，只保留核心内容，去掉冗余标题和分隔符"""
    lines = ans_md.split("\n")
    out = []
    skip_until_content = True
    for ln in lines:
        # 跳过标题行（# 或 ## 开头）
        if re.match(r"^#{1,2}\s+", ln):
            if skip_until_content:
                continue
            else:
                # 第二个标题可能是新节，保留
                out.append(f"<h4>{re.sub(r'^#{1,2}\s+', '', ln)}</h4>")
                skip_until_content = False
                continue
        # 跳过分隔符行
        if re.match(r"^-{3,}\s*$", ln):
            continue
        out.append(ln)
    return "\n".join(out)

def extract_self_explain_answers(ans_md):
    """提取自我解释题参考答案（'## 自我解释参考'后的内容）"""
    m = re.search(r"##\s*(自我解释参考|自我解释答案|§9|9\.|自我解释)(.*?)(?=^##|\Z)", ans_md, re.DOTALL | re.MULTILINE)
    return m.group(2).strip() if m else ""

def extract_exit_answers(ans_md):
    """提取出口检验答案"""
    m = re.search(r"##\s*(出口检验答案|预热题答案|§12|12\.)(.*?)(?=^##|\Z)", ans_md, re.DOTALL | re.MULTILINE)
    return m.group(2).strip() if m else ""

# ═══ 渲染工具 ═══
def esc(s): return H.escape(s, quote=False)

def code_line_class(raw_ln):
    for pat, cls in CODE_LINE_RULES:
        if re.search(pat, raw_ln):
            return cls
    return ""

def code_block_to_html(code, lang="", fill_answers=None, interactive=False):
    """渲染代码块。fill_answers 不为空时把 ___[A]___ 替换成 input。"""
    lines = code.split("\n")
    out = ['<div class="code-block">']
    for ln in lines:
        cls = "cl"
        stripped = ln.lstrip()
        if stripped.startswith("//") or stripped.startswith("# "):
            cls += " cmt"
        extra = code_line_class(ln)
        if extra:
            cls += " " + extra
        e = esc(ln)
        # 先做语法染色（字符串着色），再替换填空，避免染色破坏 HTML 属性值
        e = re.sub(r'(&quot;.*?&quot;)', r'<span class="str">\1</span>', e)
        # 填空替换
        if fill_answers is not None:
            def blank_repl(m2, fa=fill_answers):
                key = m2.group(1).upper()
                ans = fa.get(key, "")
                ans_q = H.escape(ans, quote=True)
                return (f'<span class="fill-blank">'
                        f'<input type="text" class="fill-input" data-key="{key}" data-answer="{ans_q}" '
                        f'placeholder="[{key}]" spellcheck="false">'
                        f'<span class="fill-fb"></span>'
                        f'</span>')
            e = re.sub(r'___\[([A-Za-z])\]___', blank_repl, e)
        m3 = re.match(r'^(.*?\S\s*)(//[^\n]*)$', e)
        if m3:
            out.append(f'<span class="{cls}">{m3.group(1)}<span class="cmt">{m3.group(2)}</span></span>')
        else:
            out.append(f'<span class="{cls}">{e}</span>')
    out.append("</div>")
    return "\n".join(out)

def mark_terms(html_str):
    parts = re.split(r"(<code>.*?</code>|<span class=\"cl[^\"]*\">.*?</span>)", html_str, flags=re.S)
    out = []
    for p in parts:
        if p.startswith("<code>") or p.startswith("<span class=\"cl"):
            out.append(p)
            continue
        for t in KEY_TERMS:
            p = re.sub(rf"(?<![\w<>/-@])({t})(?![\w>-])", r"<mark class='term'>\1</mark>", p)
        out.append(p)
    return "".join(out)

def highlight_row(cells_html, cells_text):
    if ROW_WARN.search("".join(cells_text)):
        return f'<tr class="hl-warn-row">{cells_html}</tr>'
    return f"<tr>{cells_html}</tr>"

def cell_emphasis(c):
    return CELL_WARN.sub(lambda m: f'<span class="hl-warn">{m.group(1)}</span>', c)

def table_to_html(rows, in_exercise=False, fill_answers=None):
    """渲染表格。in_exercise=True 时把 ? 替换成输入框。
    表格中的 ? 单元格自动分配 key：T{table_id}-R{row}-C{col}
    """
    if not hasattr(table_to_html, '_counter'):
        table_to_html._counter = 0
    table_to_html._counter += 1
    table_id = table_to_html._counter
    
    out = ['<table class="data-table">']
    out.append("<thead><tr>")
    for c in rows[0]:
        out.append(f"<th>{c}</th>")
    out.append("</tr></thead><tbody>")
    
    data_row = 0
    for r in rows[1:]:
        if all(re.match(r"^[\s:|-]*$", c) for c in r):
            continue
        data_row += 1
        plain = [re.sub(r"<[^>]+>", "", c) for c in r]
        cells_html_parts = []
        for col_idx, c in enumerate(r, 1):
            # 独立任务表格里的 ? → 输入框
            if in_exercise and re.match(r"^\s*[？?]\s*$", re.sub(r"<[^>]+>", "", c)):
                # 生成唯一 key
                key = f"T{table_id}-R{data_row}C{col_idx}"
                answer = ""
                if fill_answers and key in fill_answers:
                    answer = fill_answers[key]
                # HTML 实体转义答案
                answer_escaped = answer.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
                data_attr = f' data-answer="{answer_escaped}"' if answer else ""
                cells_html_parts.append(f'<td><input type="text" class="fill-cell"{data_attr} placeholder="在此填写" spellcheck="false"></td>')
            else:
                cells_html_parts.append(f"<td>{cell_emphasis(c)}</td>")
        out.append(highlight_row("".join(cells_html_parts), plain))
    out.append("</tbody></table>")
    if in_exercise:
        out.append('<div class="fill-actions"><button class="btn-check" onclick="checkBlanks(this)">✔ 核对答案</button><button class="btn-reset" onclick="resetBlanks(this)">↺ 重置</button><button class="btn-show-ans" onclick="showBlanks(this)">🔑 显示答案</button><span class="fill-score"></span></div>')
    return "\n".join(out)

def inline(s):
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    return s

def render_choice_question(lines_buf):
    """把 A. xxx / B. xxx 选项行渲染成单选题"""
    opts = []
    for ln in lines_buf:
        m = re.match(r"^([A-D])\.\s+(.*)", ln.strip())
        if m:
            opts.append((m.group(1), inline(m.group(2))))
    if not opts:
        return "\n".join(f"<p>{inline(l)}</p>" for l in lines_buf)
    gid = "cq" + str(abs(hash(str(opts))))[:6]
    out = ['<div class="choice-group">']
    for k, text in opts:
        out.append(
            f'<label class="choice-opt" data-key="{k}">'
            f'<input type="radio" name="{gid}" value="{k}"> '
            f'<span class="choice-letter">{k}</span> {text}'
            f'</label>'
        )
    out.append(f'<button class="btn-check" onclick="checkChoice(this)">✔ 核对</button>')
    out.append('<div class="choice-fb"></div>')
    out.append('</div>')
    return "\n".join(out)

# ═══ 核心 Markdown 渲染 ═══
def md_to_html(md, fill_answers=None, in_exercise=False):
    # 每个exercise section内，表格从1开始计数
    if in_exercise:
        table_to_html._counter = 0
    
    lines = md.split("\n")
    out = []
    i = 0
    in_code = False
    code_buf = []
    code_lang = ""
    # 单选题检测状态
    choice_buf = []

    def flush_choice():
        if choice_buf:
            out.append(render_choice_question(choice_buf))
            choice_buf.clear()

    while i < len(lines):
        ln = lines[i]
        # code fence
        if ln.startswith("```"):
            flush_choice()
            if not in_code:
                in_code = True
                code_buf = []
                code_lang = ln[3:].strip()
            else:
                in_code = False
                raw = "\n".join(code_buf)
                # 在 exercise 区块内且有 ___[X]___ 时注入交互
                has_blanks = bool(re.search(r"___\[([A-Za-z])\]___", raw))
                fa = fill_answers if has_blanks else None
                html_code = code_block_to_html(raw, code_lang, fill_answers=fa)
                if has_blanks and fa:
                    n_blanks = len(re.findall(r"___\[([A-Za-z])\]___", raw))
                    html_code += f'\n<div class="fill-actions"><button class="btn-check" onclick="checkBlanks(this)">✔ 核对答案</button><button class="btn-reset" onclick="resetBlanks(this)">↺ 重置</button><span class="fill-score"></span></div>'
                out.append(html_code)
            i += 1
            continue
        if in_code:
            code_buf.append(ln)
            i += 1
            continue

        # 检测单选题选项行（A. xxx）
        is_choice_line = bool(re.match(r"^\s*[A-D]\.\s+", ln))
        if is_choice_line:
            choice_buf.append(ln)
            i += 1
            continue
        else:
            flush_choice()

        # heading
        m = re.match(r"^(#{1,4})\s+(.*)$", ln)
        if m:
            level = len(m.group(1))
            text = inline(m.group(2))
            cls = " class=\"sub-head\"" if level == 3 else ""
            out.append(f"<h{level}{cls}>{text}</h{level}>")
            i += 1
            continue
        # table
        if ln.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i+1]):
            rows = []
            rows.append([inline(c.strip()) for c in ln.strip().strip("|").split("|")])
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([inline(c.strip()) for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append(table_to_html(rows, in_exercise=in_exercise, fill_answers=fill_answers))
            continue
        # hr
        if re.match(r"^---+\s*$", ln):
            out.append("<hr>")
            i += 1
            continue
        # blockquote
        if ln.startswith("> "):
            buf2 = []
            while i < len(lines) and lines[i].startswith(">"):
                buf2.append(lines[i].lstrip("> "))
                i += 1
            out.append(f'<div class="note">{inline(" ".join(buf2))}</div>')
            continue
        # ul
        if re.match(r"^\s*[-*]\s+", ln):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[i]))
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
            continue
        # ol
        if re.match(r"^\s*\d+\.\s+", ln):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+\.\s+", "", lines[i]))
                i += 1
            # 自我解释题：每道题后附 textarea
            if in_exercise:
                li_parts = []
                for x in items:
                    li_parts.append(
                        f'<li class="sq-item">{inline(x)}'
                        f'<div class="sq-input-wrap">'
                        f'<textarea class="sq-input" placeholder="在这里写下你的理解（会被记录但不自动批改）…" rows="3"></textarea>'
                        f'<button class="btn-sq-ref" onclick="toggleSqRef(this)">📖 对照参考</button>'
                        f'<div class="sq-ref hidden"></div>'
                        f'</div>'
                        f'</li>'
                    )
                out.append("<ol class='sq-list'>" + "".join(li_parts) + "</ol>")
            else:
                out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>")
            continue
        # 空行
        if not ln.strip():
            out.append("")
            i += 1
            continue
        # 段落
        buf3 = [ln]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|```|\||>|\s*[-*]\s|\s*\d+\.\s|---)", lines[i]):
            buf3.append(lines[i])
            i += 1
        p = inline(" ".join(buf3))
        if re.match(r"<strong>(一句话|核心结论|关键区别|先记住|必须|重点)</strong>", p):
            out.append(f'<p class="key-point">{p}</p>')
        elif "术语定义" in p or "首次使用" in p:
            out.append(f'<p class="term-def">{p}</p>')
        else:
            out.append(f"<p>{p}</p>")
    flush_choice()
    return mark_terms("\n".join(out))

# ═══ 课节 HTML ═══
def lesson_html(md, lesson_num, lesson_title, lesson_id, fill_answers=None, self_explain_ans="", exit_ans="", ans_md_list=None):
    """ans_md_list: [(title, md_text), ...] ——该课的所有答案文件，紧随课后折叠展示"""
    # 重置表格计数器（每个lesson独立计数）
    table_to_html._counter = 0
    
    # 按 h2 分割
    # 先把文档处理成 h2 分段
    raw_parts = re.split(r"^## (.+)$", md, flags=re.MULTILINE)
    body_parts = []
    # raw_parts[0] 是 h1 + 前言
    preamble = md_to_html(raw_parts[0], fill_answers=fill_answers)
    body_parts.append(preamble)

    j = 1
    while j < len(raw_parts) - 1:
        sec_title_raw = raw_parts[j]
        sec_body_raw = raw_parts[j + 1]
        sec_title = inline(sec_title_raw.strip())
        # 确定包裹样式
        wrap_cls = None
        is_exercise = False
        is_self_explain = False
        is_exit = False
        for pat, cls in SECTION_MAP:
            if re.search(pat, sec_title_raw):
                wrap_cls = cls
                is_exercise = cls in ("exercise",)
                is_self_explain = cls == "self-explain"
                is_exit = cls == "exit-check"
                break

        sec_html = md_to_html(sec_body_raw, fill_answers=fill_answers, in_exercise=is_exercise or is_self_explain)

        # 自我解释：在内容末尾注入参考答案展开
        if is_self_explain and self_explain_ans:
            ans_html = md_to_html(self_explain_ans)
            # 把答案分段注入到每道 sq-item 的 sq-ref 里（尽量对齐）
            ans_paras = re.split(r"\n{2,}", self_explain_ans.strip())
            # 简单处理：把所有参考答案放在一个折叠块
            sec_html += (
                f'<div class="self-ref-pool" style="display:none">'
                + "\n".join(f'<div class="sq-ref-block">{md_to_html(p)}</div>' for p in ans_paras)
                + f'</div>'
            )

        # 出口检验：后面加答案折叠
        if is_exit and exit_ans:
            ans_html = md_to_html(exit_ans)
            sec_html += f'<details class="answer-wrap"><summary>📋 出口检验参考答案</summary><div class="answer-body">{ans_html}</div></details>'

        inner = f'<div class="{wrap_cls}">{sec_html}</div>' if wrap_cls else sec_html
        body_parts.append(
            f'<div class="sec-sub"><div class="step-label"><span class="n">§</span>{sec_title}</div>'
            f'{inner}</div>'
        )
        j += 2

    return (
        f'<section class="lesson-block" id="{lesson_id}">'
        f'<div class="sec-header"><span class="lesson-num">{lesson_num}</span>'
        f'<h2 class="lesson-title">{lesson_title}</h2></div>'
        + "".join(body_parts)
        + _render_ans_details(ans_md_list)
        + "</section>"
    )

def _render_ans_details(ans_md_list):
    """把答案列表渲染成紧跟课后的折叠块"""
    if not ans_md_list:
        return ""
    parts = []
    for title, amd in ans_md_list:
        # 提取标题里的 L1/L2 或 01/02 编号，简化显示
        simplified_title = _simplify_answer_title(title)
        h = md_to_html(amd)
        parts.append(
            f'<details class="answer-wrap">'
            f'<summary>🗝 {simplified_title}（做完再展开）</summary>'
            f'<div class="answer-body">{h}</div>'
            f'</details>'
        )
    return (
        f'<div class="lesson-answers">'
        f'<div class="lesson-answers-label">本课答案</div>'
        + "\n".join(parts)
        + '</div>'
    )

def _simplify_answer_title(title):
    """简化答案标题，去掉冗余路径和前缀"""
    # M数字-99 综合检验答案 → Checkpoint 答案
    if re.search(r'M\d+-99|综合检验', title, re.IGNORECASE):
        return "Checkpoint 答案"
    # 0数字-99 或 99-Checkpoint 格式 → Checkpoint 答案
    if re.search(r'0\d+-99|99[-_]|Checkpoint', title, re.IGNORECASE):
        return "Checkpoint 答案"
    # 优先匹配 L数字 格式（如 L1, L2, M5-L1）
    m = re.search(r'M?\d*[-_]?L(\d+)', title)
    if m:
        return f"L{m.group(1)} 答案"
    # 其他情况保留原样
    return title

def find_lesson_answer_file(ans_dir, mod_key, lesson_n):
    """按模块编号 + 课序号找答案文件（MySQL 课程格式）
    答案文件命名：{module_num}{lesson_num}-{slug}.md
    如 module 00 的 L1 → 01-bptree.md；module 01 的 L1 → 11-covering-index.md
    """
    mod_num = mod_key.split("-")[0]          # "00" / "01" / ...
    ans_prefix = f"{mod_num[1]}{lesson_n}" if mod_num != "00" else f"0{lesson_n}"
    # module 00 → 01,02,03；module 01 → 11..16；module 02 → 21..23 等
    
    for f in sorted(os.listdir(ans_dir)):
        if not f.endswith(".md"):
            continue
        # 精确匹配：文件名以 {mod}{lesson} 开头且后跟 -
        if f.startswith(ans_prefix + "-"):
            return os.path.join(ans_dir, f)
    return None

# ═══ 主构建 ═══
def main():
    tpl = open(TPL, encoding="utf-8").read()
    ans_dir = ANSWERS_DIR

    for mod_key, out_name, mod_title, mod_cap, lesson_count in MODULES:
        mod_dir = os.path.join(MODULES_DIR, mod_key)
        files = sorted(f for f in os.listdir(mod_dir) if f.endswith(".md"))
        # 只取 01-xx ~ 98-xx，排除 00-overview 和 99-checkpoint
        lessons = [f for f in files if re.match(r"^\d{2}-", f)
                   and not f.startswith("00-") and not f.startswith("99-")]
        checkpoint = [f for f in files if f.startswith("99-")]
        overview = [f for f in files if f.startswith("00-")]

        content = []
        if overview:
            ov = open(os.path.join(mod_dir, overview[0]), encoding="utf-8").read()
            content.append('<section class="section-block" id="overview">' + md_to_html(ov) + "</section>")

        nav_items = ['<a href="#overview" class="nav-item">概览</a>']

        for n, f in enumerate(lessons, 1):
            md = open(os.path.join(mod_dir, f), encoding="utf-8").read()
            m = re.match(r"#\s+(.*)", md)
            title = m.group(1).strip() if m else f
            lid = f"lesson-{n}"

            # 找答案文件，提取填空答案 + 自我解释 + 出口检验 + 完整答案文本
            ans_fp = find_lesson_answer_file(ans_dir, mod_key, n)
            fill_ans = {}
            self_ans = ""
            exit_ans = ""
            ans_md_list = []  # [(title, md)] 紧随课后展示
            if ans_fp:
                ans_md = open(ans_fp, encoding="utf-8").read()
                fill_ans = extract_fill_answers(ans_md)
                self_ans = extract_self_explain_answers(ans_md)
                exit_ans = extract_exit_answers(ans_md)
                am = re.match(r"#\s+(.*)", ans_md)
                atitle = am.group(1).strip() if am else os.path.basename(ans_fp)[:-3]
                ans_md_list = [(atitle, ans_md)]

            content.append(lesson_html(md, f"L{n}", inline(title), lid,
                                       fill_answers=fill_ans,
                                       self_explain_ans=self_ans,
                                       exit_ans=exit_ans,
                                       ans_md_list=ans_md_list))
            nav_items.append(f'<a href="#{lid}" class="nav-item">{title[:20]}</a>')

        if checkpoint:
            md = open(os.path.join(mod_dir, checkpoint[0]), encoding="utf-8").read()
            # checkpoint 答案文件（99-xxx-answers.md 或 03-checkpoint-answers.md）
            cp_ans_list = []
            mod_num = mod_key.split("-")[0]
            for fa in sorted(os.listdir(ans_dir)):
                if not fa.endswith(".md") or not fa.startswith(mod_num):
                    continue
                if re.search(r"99|checkpoint", fa, re.IGNORECASE):
                    amd = open(os.path.join(ans_dir, fa), encoding="utf-8").read()
                    am = re.match(r"#\s+(.*)", amd)
                    atitle = am.group(1).strip() if am else fa[:-3]
                    cp_ans_list.append((atitle, amd))
            cp_html = md_to_html(md) + _render_ans_details(cp_ans_list)
            content.append('<section class="lesson-block" id="checkpoint">' + cp_html + "</section>")
            nav_items.append('<a href="#checkpoint" class="nav-item">⚑ 综合检验</a>')

        # 兜底：不属于任何课的答案（如 checkpoint 外的多余文件）不再单独成区

        nav_html = "\n".join(nav_items)
        header = (f'<header class="header">'
                  f'<div style="display:flex;align-items:center;gap:12px">'
                  f'<a href="index.html" class="back-link">← 目录</a>'
                  f'<span class="chapter-tag">MySQL 深度课程</span>'
                  f'<h1>{mod_title}</h1></div>'
                  f'<button onclick="toggleTheme()">🌙 切换</button></header>')
        sidebar = f'<nav class="sidebar">\n{nav_html}\n</nav>'
        page = (tpl
                .replace("__TITLE__", f"{mod_title} · MySQL深度课程")
                .replace("__HEADER__", header)
                .replace("__SIDEBAR__", sidebar)
                .replace("__CONTENT__", "\n".join(content)))
        out = os.path.join(OUTPUT_DIR, out_name)
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(page)
        print(f"OK {out_name}: {len(lessons)} lessons, {len(page)//1024}KB")

if __name__ == "__main__":
    main()
