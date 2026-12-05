#!/usr/bin/env python3
"""知识库完整性检查（支持多书：Harris 2003 + Chan 2021）。

检查项：
  1. 每本书的章节笔记齐全且非空（≥ 800 字），且含 KB_SPEC 的 7 个小节标题
  2. 概念卡 JSONL 可解析、字段齐全、id 唯一、type 合法、page 格式合法
  3. id 前缀与 book 字段一致；chapter 为整数
  4. 页码引用落在该书页数范围内

用法：  python3 scripts/validate.py
退出码：0 通过（可有 warning），1 有 error。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECTIONS = ["## 一句话定位", "## 核心机制", "## 关键定义与公式",
            "## 数量与参数", "## 对 AI 交易系统的含义", "## 常见误读",
            "## 与其他章的联系"]
REQUIRED_FIELDS = ["id", "term_zh", "term_en", "chapter", "page", "type",
                   "definition", "formula", "ai_use", "tags"]
VALID_TYPES = {"definition", "formula", "mechanism", "rule",
               "empirical", "taxonomy", "warning"}
VALID_TAGS = {"microstructure", "liquidity", "execution", "cost", "risk",
              "measurement", "market-design", "regulation", "orders", "data",
              "informed", "performance", "manipulation", "volatility",
              "arbitrage", "adverse-selection", "labeling", "inventory",
              "backtest", "statistics", "ops", "empirical"}

BOOKS = [
    dict(key="harris", chapters="chapters.json", id_prefix="harris.ch",
         notes_glob="ch[0-9][0-9]-*.md", cards_glob="ch[0-9][0-9].jsonl",
         page_max=620, expect=29),
    dict(key="chan", chapters="chapters-chan.json", id_prefix="chan.ch",
         notes_glob="chan-ch[0-9][0-9]*-*.md", cards_glob="chan-ch*.jsonl",
         page_max=211, expect=5),
]


def main() -> int:
    errors: list[str] = []
    warns: list[str] = []
    total_cards = 0
    ids: dict[str, str] = {}
    summary = []

    for bk in BOOKS:
        man = {int(m["chapter"]): m for m in
               json.loads((ROOT / "index" / bk["chapters"]).read_text())}
        notes = sorted((ROOT / "notes").glob(bk["notes_glob"]))
        if bk["key"] == "harris":
            notes = [f for f in notes if not f.name.startswith("chan-")]
        # 一章可能有多篇笔记（如 ch07 分上/下篇）
        got: dict[int, list[Path]] = {}
        for f in notes:
            m = re.search(r"ch(\d+)", f.name)
            if m:
                got.setdefault(int(m.group(1)), []).append(f)

        for ch, meta in man.items():
            fs = got.get(ch)
            if not fs:
                errors.append(f"[{bk['key']}] 缺章笔记: ch{ch:02d} {meta['title']}")
                continue
            txt = "\n".join(f.read_text() for f in fs)
            body = re.sub(r"\s+", "", txt)
            if len(body) < 800:
                errors.append(f"[{bk['key']}] ch{ch:02d} 正文仅 {len(body)} 字")
            for s in SECTIONS:
                if s.replace(" ", "") not in body:
                    errors.append(f"[{bk['key']}] ch{ch:02d} 缺小节 “{s}”")
            for pg in re.findall(r"p\.(\d+)", txt):
                if not (1 <= int(pg) <= bk["page_max"]):
                    errors.append(f"[{bk['key']}] ch{ch:02d} 引用 p.{pg} 超出 1-{bk['page_max']}")

        n_cards = 0
        for f in sorted((ROOT / "concepts").glob(bk["cards_glob"])):
            if bk["key"] == "harris" and f.name.startswith("chan-"):
                continue
            for lineno, line in enumerate(f.read_text().splitlines(), 1):
                if not line.strip():
                    continue
                n_cards += 1
                total_cards += 1
                where = f"{f.name}:{lineno}"
                try:
                    o = json.loads(line)
                except json.JSONDecodeError as e:
                    errors.append(f"{where} JSON 错误 {e}")
                    continue
                miss = [k for k in REQUIRED_FIELDS if k not in o]
                if miss:
                    errors.append(f"{where} 缺字段 {miss}")
                    continue
                if o["id"] in ids:
                    errors.append(f"重复 id {o['id']} @ {where}")
                ids[o["id"]] = where
                if not str(o["id"]).startswith(bk["id_prefix"]):
                    errors.append(f"{where} id 前缀应为 {bk['id_prefix']}，实为 {o['id']}")
                if o.get("type") not in VALID_TYPES:
                    errors.append(f"{where} 非法 type={o.get('type')}")
                if not re.fullmatch(r"p\.\d+(?:-\d+)?", str(o.get("page"))):
                    errors.append(f"{where} page 格式={o.get('page')}")
                if not isinstance(o.get("chapter"), int):
                    errors.append(f"{where} chapter 非整数={o.get('chapter')!r}")
                if bk["key"] == "chan" and o.get("book") != "chan":
                    errors.append(f"{where} 缺 book=chan")
                bad = [t for t in (o.get("tags") or []) if t not in VALID_TAGS]
                if bad:
                    errors.append(f"{where} 未知 tag {bad}")
                for pg in re.findall(r"\d+", str(o.get("page"))):
                    if int(pg) > bk["page_max"]:
                        errors.append(f"{where} page p.{pg} 超出 1-{bk['page_max']}")

        if n_cards < 10:
            warns.append(f"[{bk['key']}] 概念卡仅 {n_cards} 条")
        summary.append(f"{bk['key']} {len(got)}/{bk['expect']} 章 · {n_cards} 卡")

    print("｜".join(summary) + f"｜合计 {total_cards} 卡，唯一 id {len(ids)}")
    for w in warns[:20]:
        print("WARN", w)
    for e in errors[:40]:
        print("ERROR", e)
    if len(errors) > 40:
        print(f"... 另有 {len(errors) - 40} 条 error")
    print("PASS" if not errors else "FAIL")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
