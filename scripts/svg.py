"""把「关系」画成 SVG，供笔记里的 ::: 图表块使用。

只做三种最小图元，够用且不会画错：
  chain  —— 线性因果/流程（A → B → C），一段话压成一条链
  decomp —— 分解（整体 = 分量之和），用于成本、价差、收益这类可加结构
  bars   —— 量级对比（同一口径下的几个数），零基线横向条形

设计约束（对应 VISUAL_SPEC.md 的图元规则）：
  * 不画装饰、不画 3D、不画渐变；一个像素只承载一个信息。
  * 每张图必须有标题（caption）与来源页码，图不能脱离出处单独存在。
  * bars 一律零基线 + 显式数值标签，禁止截断坐标轴放大差异。
"""
from __future__ import annotations

import re

_CJK = re.compile(r"[\u3000-\u9fff\uff00-\uffef]")


def _w(text: str) -> int:
    """粗略估宽：CJK 记 2，其余记 1（单位：半个字宽 ≈ 6.6px）。"""
    return sum(2 if _CJK.match(ch) else 1 for ch in text)


def _esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def _fig(body: str, caption: str, width: int, height: int) -> str:
    cap = f'<figcaption>{_esc(caption)}</figcaption>' if caption else ""
    return (f'<figure class="fig"><svg viewBox="0 0 {width} {height}" '
            f'role="img" preserveAspectRatio="xMinYMin meet">{body}</svg>{cap}</figure>')


def _wrap(text: str, limit: float) -> list[str]:
    """折行：CJK 逐字可断，ASCII 单词整体保留；CJK 记 2 单位。"""
    units, buf = [], ""
    for c in text:
        if ord(c) > 0x2E7F:          # 非 ASCII（含 CJK、全角标点）
            if buf:
                units.append(buf)
                buf = ""
            units.append(c)
        elif c in " ,.;:、，。；：":
            buf += c
            units.append(buf)
            buf = ""
        else:
            buf += c
    if buf:
        units.append(buf)

    def w_of(t: str) -> float:
        return sum(1.0 if ord(c) > 0x2E7F else 0.52 for c in t)

    lines, cur, curw = [], "", 0.0
    for u in units:
        uw = w_of(u)
        if u in (" ", "\t"):
            if cur:
                cur += u
                curw += uw
            continue
        if curw + uw > limit and cur.strip():
            lines.append(cur.strip())
            cur, curw = u, uw
        else:
            cur += u
            curw += uw
    if cur.strip():
        lines.append(cur.strip())
    return lines or [""]


def chain(spec: str, caption: str = "") -> str:
    """A → B → C，也接受换行分隔的步骤；每步支持 `标题｜说明`。

    说明文字画在框内标题下方，按框宽折行；框高随最长说明增长，因此说明
    永远不会溢出框外。整行超过一屏时自动折行（elbow 连接）。
    """
    raw = [x.strip() for x in re.split(r"→|->|\n", spec) if x.strip()]
    steps = []
    for item in raw:
        head, _, note = item.partition("｜")
        steps.append((head.strip(), note.strip()))

    pad, fs, max_w = 14, 13, 660
    note_fs, note_lh, title_h = 10.5, 13, 30
    def _longest_token(t: str) -> float:
        toks = re.split(r"[\s、，,。;；:：]+", t)
        return max((_w(x) for x in toks), default=0)

    def tw(t: str, em: float) -> float:      # 标题按 fs 量
        return sum(1.0 if ord(c) > 0x2E7F else 0.52 for c in t) * em

    widths = []
    for t, n in steps:
        w = max(108, tw(t, fs) + 26, tw(n, note_fs) * 0.55 + 24)
        widths.append(min(w, max_w * 0.62))
    notes = []
    for i, (_, n) in enumerate(steps):
        lines = _wrap(n, (widths[i] - 14) / note_fs) if n else []
        if len(lines) > 3:                     # 框内最多三行，超出省略
            lines = lines[:3]
            lines[-1] = lines[-1][: max(6, len(lines[-1]) - 1)] + "…"
        notes.append(lines)

    rows: list[list[int]] = [[]]
    used = pad * 2
    for i, w in enumerate(widths):
        add = w + (26 if rows[-1] else 0)
        if rows[-1] and used + add > max_w:
            rows.append([i])
            used = pad * 2 + w
        else:
            rows[-1].append(i)
            used += add

    def row_h(row: list[int]) -> int:
        m = max((len(notes[i]) for i in row), default=0)
        return title_h + m * note_lh + (10 if m else 8)

    row_gap = 30 if len(rows) > 1 else 0
    height = pad * 2 + sum(row_h(r) for r in rows) + (len(rows) - 1) * row_gap
    out, y = [], pad
    for r, row in enumerate(rows):
        h = row_h(row)
        x = pad
        for k, i in enumerate(row):
            title, _ = steps[i]
            w = int(widths[i])
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" class="cn"/>')
            out.append(f'<text x="{x + w / 2:.0f}" y="{y + 20:.0f}" '
                       f'text-anchor="middle" class="ct" font-size="{fs}">{_esc(title)}</text>')
            for li, line in enumerate(notes[i]):
                out.append(f'<text x="{x + w / 2:.0f}" y="{y + title_h + 9 + li * note_lh:.0f}" '
                           f'text-anchor="middle" class="cnote" font-size="{note_fs}">{_esc(line)}</text>')
            if k < len(row) - 1:
                x0, x1 = x + w + 4, x + w + 22
                cy = y + 20
                out.append(f'<line x1="{x0}" y1="{cy}" x2="{x1}" y2="{cy}" class="ce"/>')
                out.append(f'<path d="M{x1} {cy} l-6 -4 v8 z" class="ch"/>')
                x += w + 26
            else:
                x += w
        if r < len(rows) - 1:
            cy = y + 20
            top2 = y + h + row_gap
            x2 = pad + widths[rows[r + 1][0]] / 2
            bus = max_w - 8
            out.append(f'<path d="M{x} {cy} H{bus} V{top2 - 10:.0f} H{x2:.0f} V{top2}" '
                       f'class="ce" fill="none"/>')
            out.append(f'<path d="M{x2:.0f} {top2} l-4 -6 h8 z" class="ch"/>')
        y += h + row_gap
    return _fig("".join(out), caption, int(max_w), int(height))


def decomp(spec: str, caption: str = "") -> str:
    """第一行是整体，后面 `- 分量｜内容｜标签` 逐行是分量。"""
    lines = [ln.strip() for ln in spec.strip().splitlines() if ln.strip()]
    root = lines[0]
    parts = []
    for ln in lines[1:]:
        ln = re.sub(r"^[-*]\s*", "", ln)
        cells = [c.strip() for c in ln.split("｜")]
        parts.append((cells + ["", "", ""])[:3])

    pad, root_h, row_h, gap = 12, 40, 34, 8
    width = 640
    out = [f'<rect x="{pad}" y="{pad}" width="{width - pad * 2}" height="{root_h}" '
           f'rx="7" class="rt"/>',
           f'<text x="{width / 2:.0f}" y="{pad + root_h / 2 + 5:.0f}" text-anchor="middle" '
           f'class="ct" font-size="13.5">{_esc(root)}</text>']

    y = pad + root_h
    bus = y + 14
    out.append(f'<line x1="{pad + 18}" y1="{y}" x2="{pad + 18}" y2="{bus}" class="ce"/>')
    out.append(f'<line x1="{pad + 18}" y1="{bus}" x2="{width - pad - 18}" y2="{bus}" class="ce"/>')

    y = bus + 10
    col_w = width - pad * 2
    for name, note, tag in parts:
        out.append(f'<line x1="{pad + 18}" y1="{bus}" x2="{pad + 18}" y2="{y}" class="ce"/>')
        out.append(f'<rect x="{pad}" y="{y}" width="{col_w}" height="{row_h}" rx="6" class="pn"/>')
        out.append(f'<text x="{pad + 12}" y="{y + row_h / 2 + 4.5:.0f}" class="ct" '
                   f'font-size="12.5">{_esc(name)}</text>')
        if note:
            out.append(f'<text x="{pad + 12 + max(150, _w(name) * 7)}" y="{y + row_h / 2 + 4.5:.0f}" '
                       f'class="cnote" font-size="12">{_esc(note)}</text>')
        if tag:
            tw = int(_w(tag) * 6.4 + 16)
            out.append(f'<rect x="{width - pad - 10 - tw}" y="{y + 8}" width="{tw}" height="18" '
                       f'rx="9" class="tg"/>')
            out.append(f'<text x="{width - pad - 10 - tw / 2:.0f}" y="{y + 21}" '
                       f'text-anchor="middle" class="cnote" font-size="11">{_esc(tag)}</text>')
        y += row_h + gap
        bus = y - gap
    return _fig("".join(out), caption, width, int(y + 4))


def bars(spec: str, caption: str = "") -> str:
    """每行 `标签｜数值｜注`，数值同口径、可加百分号。"""
    rows = []
    for ln in spec.strip().splitlines():
        if not ln.strip():
            continue
        cells = [c.strip() for c in ln.split("｜")]
        if len(cells) < 2:
            continue          # 不是数据行（说明/空行）就跳过，不猜
        label = cells[0]
        num = float(re.sub(r"[^\d.\-]", "", cells[1]) or 0)
        note = cells[2] if len(cells) > 2 else cells[1]
        rows.append((label, num, note))
    if not rows:
        return ""
    top = max(r[1] for r in rows) or 1
    pad, row_h, gap, label_w = 12, 26, 10, 150
    width = 640
    bar_max = width - pad * 2 - label_w - 92
    out = []
    y = pad
    for label, num, note in rows:
        bw = max(2, int(bar_max * num / top))
        out.append(f'<text x="{pad}" y="{y + 17}" class="ct" font-size="12">{_esc(label)}</text>')
        out.append(f'<rect x="{pad + label_w}" y="{y + 4}" width="{bw}" height="{row_h - 8}" '
                   f'rx="3" class="bar"/>')
        out.append(f'<text x="{pad + label_w + bw + 8}" y="{y + 17}" class="cnote" '
                   f'font-size="12">{_esc(note)}</text>')
        y += row_h + gap
    # 零基线
    out.append(f'<line x1="{pad + label_w}" y1="{pad}" x2="{pad + label_w}" y2="{y - gap}" class="ax"/>')
    return _fig("".join(out), caption, width, int(y))


KINDS = {"chain": chain, "decomp": decomp, "bars": bars}


def draw(kind: str, spec: str) -> str:
    """spec 首行若是 `caption: ...` 则作为图注。"""
    caption = ""
    lines = spec.strip().splitlines()
    if lines and lines[0].strip().startswith("caption:"):
        caption = lines[0].split(":", 1)[1].strip()
        spec = "\n".join(lines[1:])
    fn = KINDS.get(kind)
    return fn(spec, caption) if fn else ""
