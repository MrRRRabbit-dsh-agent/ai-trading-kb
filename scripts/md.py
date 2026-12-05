"""极简 Markdown → HTML 渲染器，只覆盖知识库笔记实际用到的语法。

支持：h1-h4 / 表格（含对齐）/ 围栏代码块 / 引用块 / 无序与有序列表 /
水平线 / 行内代码 / 加粗 / 链接，以及 `:::kind` 指令块（见 VISUAL_SPEC.md）。
不追求通用：宁可少支持，也不要错误渲染表格和公式。
"""
from __future__ import annotations

import html as _html
import re

import svg as _svg

_CODE_ONLY = ("`",)

# 指令块：kind → (css 类, 中文标签)。图元类由 svg.py 负责。
PROSE_KINDS = {
    "lead": ("lead", "结论"),          # BLUF / Minto 金字塔：先说结论
    "check": ("chk", "检查单"),        # do-confirm 检查单
    "decision": ("dt", "决策表"),      # DMN 决策表
    "params": ("pt", "参数表"),        # datasheet 式参数卡
    "trap": ("trap", "误读"),          # 以为 → 实际 → 代价
    "evidence": ("ev", "断言与证据"),  # Toulmin：claim / data / warrant
    "note": ("note", ""),              # 限定条件、边界声明
}
FIG_KINDS = set(_svg.KINDS)


def _esc(s: str) -> str:
    return _html.escape(s, quote=False)


def inline(s: str) -> str:
    s = _esc(s)
    # 行内代码先抽出来，避免内部内容被后续规则改写
    slots: list[str] = []

    def keep(m: re.Match) -> str:
        slots.append(m.group(1))
        return f"\x00{len(slots) - 1}\x00"

    s = re.sub(r"`([^`]+)`", keep, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?![*\w])", r"<em>\1</em>", s)

    def back(m: re.Match) -> str:
        return f"<code>{slots[int(m.group(1))]}</code>"

    return re.sub(r"\x00(\d+)\x00", back, s)


def _table(lines: list[str]) -> str:
    def cells(row: str) -> list[str]:
        row = row.strip()
        if row.startswith("|"):
            row = row[1:]
        if row.endswith("|"):
            row = row[:-1]
        return [c.strip() for c in row.split("|")]

    head = cells(lines[0])
    aligns: list[str] = []
    for c in cells(lines[1]):
        if c.startswith(":") and c.endswith(":"):
            aligns.append("center")
        elif c.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    out = ['<div class="tw"><table><thead><tr>']
    for i, c in enumerate(head):
        a = aligns[i] if i < len(aligns) else "left"
        out.append(f'<th style="text-align:{a}">{inline(c)}</th>')
    out.append("</tr></thead><tbody>")
    for row in lines[2:]:
        out.append("<tr>")
        for i, c in enumerate(cells(row)):
            a = aligns[i] if i < len(aligns) else "left"
            out.append(f'<td style="text-align:{a}">{inline(c)}</td>')
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def _directive(kind: str, meta: str, body: list[str], *, shift: int,
               anchor_prefix: str) -> str:
    """把 :::kind 块渲染成带语义的 HTML。"""
    if kind in FIG_KINDS:
        spec = (f"caption: {meta}\n" if meta else "") + "\n".join(body)
        return _svg.draw(kind, spec)

    cls, label = PROSE_KINDS[kind]
    title = f'<div class="chkt">{inline(meta)}</div>' if meta else ""

    if kind == "check":
        items = []
        for ln in body:
            t = ln.strip()
            if not t:
                continue
            t = re.sub(r"^[-*]\s*\[\s*\]\s*", "", t) or re.sub(r"^[-*]\s*", "", t)
            items.append(f'<li><span class="box"></span><span>{inline(t)}</span></li>')
        return f'<div class="{cls}">{title}<ul>{"".join(items)}</ul></div>'

    inner = render("\n".join(body), shift=shift, anchor_prefix=anchor_prefix)
    if kind in ("decision", "params", "trap", "evidence"):
        inner = inner.replace('<div class="tw">', f'<div class="tw {cls}">')
    badge = f'<span class="lb">{label}</span>' if label else ""
    return f'<div class="{cls}">{badge}{title}{inner}</div>'


def render(md: str, *, shift: int = 1, anchor_prefix: str = "s") -> str:
    """shift: 标题整体降级级数（笔记的 # 标题常被页面外层占用）。"""
    lines = md.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    h2n = 0
    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i]
        s = ln.strip()

        if not s:
            i += 1
            continue

        if s.startswith("```"):
            i += 1
            buf: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>" + _esc("\n".join(buf)) + "</code></pre>")
            continue

        if s.startswith(":::"):
            head = s[3:].strip()
            kind, _, meta = head.partition(" ")
            buf = []
            i += 1
            while i < n and lines[i].strip() != ":::":
                buf.append(lines[i])
                i += 1
            i += 1
            if kind in PROSE_KINDS or kind in FIG_KINDS:
                out.append(_directive(kind, meta.strip(), buf, shift=shift,
                                      anchor_prefix=anchor_prefix))
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            lvl = min(4, len(m.group(1)) + shift)
            txt = m.group(2).strip()
            if lvl <= 2:
                h2n += 1
                hid = f"{anchor_prefix}{h2n}"
                out.append(f'<h{lvl} id="{hid}">{inline(txt)}</h{lvl}>')
            else:
                out.append(f"<h{lvl}>{inline(txt)}</h{lvl}>")
            i += 1
            continue

        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote>" + inline(" ".join(buf)) + "</blockquote>")
            continue

        if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|?$", lines[i + 1].strip()):
            buf = []
            while i < n and lines[i].strip().startswith("|"):
                buf.append(lines[i])
                i += 1
            out.append(_table(buf))
            continue

        if re.match(r"^[-*]\s+", s):
            buf = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                buf.append(re.sub(r"^[-*]\s+", "", lines[i].strip()))
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in buf) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", s):
            buf = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                buf.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in buf) + "</ol>")
            continue

        if re.fullmatch(r"-{3,}|\*{3,}", s):
            out.append("<hr>")
            i += 1
            continue

        # 段落：吃到空行或下一个块级起始
        buf = [s]
        i += 1
        while i < n:
            t = lines[i].strip()
            if (not t or t.startswith(("#", ">", "|", "```"))
                    or re.match(r"^[-*]\s+", t) or re.match(r"^\d+\.\s+", t)):
                break
            buf.append(t)
            i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")

    return "\n".join(out)
