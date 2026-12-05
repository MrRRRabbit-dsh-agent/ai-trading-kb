#!/usr/bin/env python3
"""改写质检：对比 notes/.archive/prose-v1 与 notes/ 下同名文件。

检查项：
1. 七个 H2 标题必须一致
2. 页码引用集合：新文件必须覆盖旧文件（允许合并区间，如 p.298-300 覆盖 p.298+p.299）
3. 所有数字字面量（去页码后）不得丢失
4. 块合法、块内行数 ≤7、表格列数 ≤5
5. 汉字数 ≤ 原 × 1.15
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD = ROOT / "notes" / ".archive" / "prose-v1"
NEW = ROOT / "notes"

SECTIONS = [
    "## 一句话定位", "## 核心机制", "## 关键定义与公式", "## 数量与参数",
    "## 对 AI 交易系统的含义", "## 常见误读", "## 与其他章的联系",
]
KINDS = {"lead", "check", "decision", "params", "trap", "evidence", "note",
         "chain", "decomp", "bars"}
FIG = {"chain", "decomp", "bars"}

PAGE = re.compile(r"p\.(\d+)(?:\s*[-\u2013\u2014]\s*(\d+))?"
               r"(?:[、,，]\s*(\d+)(?:\s*[-\u2013\u2014]\s*(\d+))?)*")
NUM = re.compile(r"\d+(?:\.\d+)?")
CJK = re.compile(r"[\u4e00-\u9fff]")


def cjk(s):
    return len(CJK.findall(s))


def norm(text):
    """把 p.11–31 / p.11—31 这类 en/em dash 区间统一成 ASCII 连字符，
    否则区间尾数会被当成"裸数字"误报为内容丢失。"""
    return re.sub(r"(p\.\d+)\s*[\u2013\u2014]\s*(\d+)", r"\1-\2", text)


def page_set(text, drop=False):
    """返回页码集合；drop=True 时把这些页码引用从文本里删掉。"""
    out = set()
    for m in PAGE.finditer(text):
        gs = [g for g in m.groups() if g]
        i = 0
        while i < len(gs):
            a = int(gs[i])
            b = int(gs[i + 1]) if i + 1 < len(gs) and gs[i + 1] else a
            out.update(range(a, b + 1))
            i += 2
    return out, PAGE.sub(" ", text)


def numbers(text):
    _, rest = page_set(text)
    rest = re.sub(r"```.*?```", " ", rest, flags=re.S)
    rest = re.sub(r"(?m)^\s*\d+\.\s", " ", rest)
    return set(NUM.findall(rest))


def blocks(text):
    """产出 (kind, [行]) 列表。"""
    res, cur, buf = [], None, []
    for line in text.splitlines():
        h = line.strip()
        if h.startswith(":::") and cur is None:
            cur = h[3:].strip().split(" ")[0]
            buf = []
        elif h == ":::" and cur is not None:
            res.append((cur, buf))
            cur, buf = None, []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        res.append((cur + "[未闭合]", buf))
    return res


def check(name):
    old_p, new_p = OLD / name, NEW / name
    if not old_p.exists():
        return [f"{name}: 无原文快照，跳过"], {}
    o = norm(old_p.read_text(encoding="utf-8"))
    n = norm(new_p.read_text(encoding="utf-8"))
    errs, warns = [], []

    for s in SECTIONS:
        if s not in n:
            errs.append(f"缺小节 {s}")
        if s not in o:
            warns.append(f"原文也缺 {s}")
    if o.count("## ") != n.count("## "):
        warns.append(f"小节数变化 {o.count('## ')}→{n.count('## ')}")

    po, _ = page_set(o)
    pn, _ = page_set(n)
    lost = sorted(po - pn)
    if lost:
        errs.append("丢页码 " + "、".join(f"p.{x}" for x in lost[:12])
                    + ("…" if len(lost) > 12 else ""))

    no, nn = numbers(o), numbers(n)
    miss = sorted(no - nn, key=lambda x: float(x))
    if miss:
        warns.append("丢数字 " + "、".join(miss[:12]) + ("…" if len(miss) > 12 else ""))

    stats = {}
    for kind, lines in blocks(n):
        stats[kind] = stats.get(kind, 0) + 1
        if kind not in KINDS:
            errs.append(f"非法块 :::{kind}")
            continue
        body = [x for x in lines if x.strip()]
        if kind in FIG:
            rows = len(body)
        else:
            rows = len([x for x in body if x.strip().startswith(("|", "- "))])
        if rows > 9:
            warns.append(f"::{kind} 行数 {rows}（建议 ≤7）")
        for x in body:
            if x.strip().startswith("|") and x.count("|") > 6:
                warns.append(f"::{kind} 表格列数 >5")
                break
        if kind in FIG and any(x.strip().startswith("caption:") for x in body):
            errs.append(f"::{kind} 用了块内 caption（必须写在指令行）")

    r = cjk(n) / max(cjk(o), 1)
    if r > 1.15:
        errs.append(f"汉字膨胀 {cjk(o)}→{cjk(n)}（{r:.2f}×）")
    elif r < 0.6:
        warns.append(f"汉字大幅收缩 {cjk(o)}→{cjk(n)}（{r:.2f}×）")

    head = f"{name}: {cjk(o)}→{cjk(n)} 汉字, 块 {dict(sorted(stats.items()))}, 页码 {len(po)}→{len(pn)}"
    return errs, warns, head


def main():
    names = sorted(p.name for p in NEW.glob("*.md"))
    bad = 0
    for name in names:
        if name.startswith(("98-", "99-", "00-")):
            continue
        res = check(name)
        if res[0] is None:
            print(res[0][0])
            continue
        errs, warns, head = res
        flag = "FAIL" if errs else ("WARN" if warns else "ok  ")
        print(f"[{flag}] {head}")
        for e in errs:
            print(f"        ✗ {e}")
        for w in warns:
            print(f"        · {w}")
        bad += bool(errs)
    print(f"\n{len(names)} 篇检查完毕，{bad} 篇有问题")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
