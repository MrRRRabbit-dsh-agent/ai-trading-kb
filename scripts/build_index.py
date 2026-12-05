#!/usr/bin/env python3
"""合并 concepts/*.jsonl -> index/concepts.jsonl，并生成 index/glossary.md、index/by_tag.json。

支持多书：
  Harris 2003 -> concepts/chNN.jsonl         id 前缀 harris.chNN.
  Chan   2021 -> concepts/chan-chNN.jsonl    id 前缀 chan.chNN.

用法：  python3 scripts/build_index.py
幂等：  每次从 concepts/ 全量重建，不要手改 index/concepts.jsonl。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONCEPTS = ROOT / "concepts"
INDEX = ROOT / "index"

REQUIRED = ["id", "term_zh", "term_en", "chapter", "page", "type",
            "definition", "formula", "ai_use", "tags"]
VALID_TYPES = {"definition", "formula", "mechanism", "rule",
               "empirical", "taxonomy", "warning"}

# 文件名 -> 书别（顺序即输出顺序）
BOOK_OF_FILE = {"harris": "ch*.jsonl", "chan": "chan-ch*.jsonl"}
BOOK_SHORT = {"harris": "Harris 2003", "chan": "Chan 2021"}


def page_key(page: str) -> tuple[int, int]:
    m = re.search(r"(\d+)", page or "")
    return (int(m.group(1)) if m else 10**6, 0)


def book_of(row: dict) -> str:
    return row.get("book") or "harris"


def short_id(row: dict) -> str:
    """glossary 里显示的短 id：ch14.foo / chan.ch03.foo。"""
    tail = row["id"].split(".")[-1]
    ch = f"{int(row['chapter']):02d}"
    pre = "ch" if book_of(row) == "harris" else "chan.ch"
    return f"`{pre}{ch}.{tail}`"


def load() -> tuple[list[dict], list[str]]:
    rows, problems = [], []
    files = [(b, sorted(CONCEPTS.glob(g))) for b, g in BOOK_OF_FILE.items()]
    # harris 的 glob 会匹配到 chan-*，按前缀剔除
    for b, fs in files:
        for f in fs:
            if b == "harris" and f.name.startswith("chan-"):
                continue
            for lineno, line in enumerate(f.read_text().splitlines(), 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as e:
                    problems.append(f"{f.name}:{lineno} JSON 解析失败: {e}")
                    continue
                missing = [k for k in REQUIRED if k not in obj]
                if missing:
                    problems.append(f"{f.name}:{lineno} 缺字段 {missing}")
                    continue
                if book_of(obj) != b:
                    problems.append(f"{f.name}:{lineno} book 字段={obj.get('book')}，应在 {b} 目录")
                rows.append(obj)
    return rows, problems


def main() -> int:
    rows, problems = load()
    INDEX.mkdir(exist_ok=True)

    seen: dict[str, str] = {}
    for r in rows:
        b = book_of(r)
        prefix = "harris.ch" if b == "harris" else "chan.ch"
        if r["id"] in seen:
            problems.append(f"重复 id: {r['id']}（{seen[r['id']]} 与 {b} ch{r['chapter']}）")
        seen.setdefault(r["id"], f"{b} ch{r['chapter']}")
        if r["type"] not in VALID_TYPES:
            problems.append(f"{r['id']}: 非法 type={r['type']}")
        if not re.fullmatch(r"p\.\d+(?:-\d+)?", str(r["page"])):
            problems.append(f"{r['id']}: page 格式应为 p.NNN，实为 {r['page']}")
        if not str(r["id"]).startswith(prefix):
            problems.append(f"{r['id']}: id 前缀应为 {prefix}")
        if not isinstance(r["chapter"], int):
            problems.append(f"{r['id']}: chapter 应为整数，实为 {type(r['chapter']).__name__}")

    rows.sort(key=lambda r: (book_of(r) != "harris", int(r["chapter"]),
                             page_key(r["page"]), r["id"]))
    with (INDEX / "concepts.jsonl").open("w") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    # glossary：同一本书内按 term_en 归并（跨书同名词不合并，保留各自译名）
    gl: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        gl.setdefault((book_of(r), r["term_en"].strip().lower()), []).append(r)

    lines = [
        "# 术语表（Harris 2003 + Chan 2021）",
        "",
        "> 由 `scripts/build_index.py` 从 `concepts/*.jsonl` 生成，勿手改。",
        "> 每条给出：英文 → 固定中文译名 · 书别 · 出现章节 · 书内页码",
        "",
        "| English | 中文（本库固定译名） | 类型 | 书 | 章 | 页 | 条目 id |",
        "|---|---|---|---|---|---|---|",
    ]
    for key in sorted(gl, key=lambda k: (k[0] != "harris", k[1])):
        items = sorted(gl[key], key=lambda r: (int(r["chapter"]), page_key(r["page"])))
        first = items[0]
        b = book_of(first)
        ids = ", ".join(short_id(i) for i in items[:3])
        if len(items) > 3:
            ids += f" …(+{len(items) - 3})"
        lines.append(
            f"| {first['term_en']} | {first['term_zh']} | {first['type']} "
            f"| {BOOK_SHORT[b]} | {first['chapter']} | {first['page']} | {ids} |"
        )
    (INDEX / "glossary.md").write_text("\n".join(lines) + "\n")

    # 按 tag 的倒排索引
    tags: dict[str, list[str]] = {}
    for r in rows:
        for t in r["tags"]:
            tags.setdefault(t, []).append(r["id"])
    (INDEX / "by_tag.json").write_text(
        json.dumps({k: sorted(v) for k, v in sorted(tags.items())},
                   ensure_ascii=False, indent=1) + "\n")

    per_book = {b: sum(1 for r in rows if book_of(r) == b) for b in BOOK_OF_FILE}
    print(f"概念卡 {len(rows)} 条（Harris {per_book['harris']} / Chan {per_book['chan']}），"
          f"术语 {len(gl)} 个，tag {len(tags)} 种")
    if problems:
        print(f"⚠ {len(problems)} 个问题：")
        for p in problems[:40]:
            print("  -", p)
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
