"""把 trading-kb 的 Markdown/JSONL 构建成单文件可互动 H5（离线可用）。

支持两本书：
  Harris 2003  Trading and Exchanges（29 章，p.1–620）
  Chan   2021  Quantitative Trading 2nd ed.（5 章 / 6 篇笔记，p.1–204）

输入：notes/*.md、index/{chapters.json,chapters-chan.json,concepts.jsonl,glossary.md,themes.md}
输出：docs/index.html（数据内联，无外部依赖；可直接 file:// 打开，也可作为
      GitHub Pages 的发布目录：Settings → Pages → Deploy from a branch → /docs）
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import md as mdrender  # noqa: E402

SITE = ROOT / "docs"
TEMPLATE = ROOT / "scripts" / "site_template.html"
NOTES = ROOT / "notes"

HARRIS_LAST_PAGE = 620

# Chan 一章可能拆成上/下两篇笔记；key 即路由标识
CHAN_CHAPTERS = [
    dict(key="ck2", n=2, glob="chan-ch02-*.md", p0=11, p1=32, suffix=""),
    dict(key="ck3", n=3, glob="chan-ch03-*.md", p0=33, p1=80, suffix=""),
    dict(key="ck5", n=5, glob="chan-ch05-*.md", p0=93, p1=108, suffix=""),
    dict(key="ck6", n=6, glob="chan-ch06-*.md", p0=109, p1=132, suffix=""),
    dict(key="ck7a", n=7, glob="chan-ch07a-*.md", p0=133, p1=159,
         suffix="（一）均值回归与协整", lbl="Special Topics（一）均值回归·协整"),
    dict(key="ck7b", n=7, glob="chan-ch07b-*.md", p0=160, p1=192,
         suffix="（二）因子·退出·季节性", lbl="Special Topics（二）因子·退出·季节"),
]


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def strip_title(text: str) -> tuple[str, str]:
    lines = text.split("\n")
    title = ""
    if lines and lines[0].startswith("# "):
        title = lines[0][2:].strip()
        lines = lines[1:]
    return title, "\n".join(lines).lstrip("\n")


def plain(md_text: str) -> str:
    t = re.sub(r"```.*?```", " ", md_text, flags=re.S)
    t = re.sub(r"[*_>#`|]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def clean_title(title: str) -> str:
    return re.sub(r"^Ch\s*\d+[a-z]?\s*[·:：]?\s*", "", title).strip()


def render_note(paths: list[Path], prefix: str) -> tuple[str, str]:
    """把一章的（可能多篇）笔记渲染成 HTML，返回 (html, 纯文本)。"""
    html_parts, text_parts = [], []
    for i, p in enumerate(paths):
        title, body = strip_title(read(p))
        shift = 0 if len(paths) == 1 else 1  # 多篇时把 ## 降为 ###，避免目录重复
        html_parts.append(mdrender.render(body, shift=shift,
                                          anchor_prefix=f"{prefix}{i}-s"))
        text_parts.append(plain(body))
    sep = '<hr class="soft">' if len(paths) > 1 else ""
    return sep.join(html_parts), " ".join(text_parts)


def pgstart(card: dict) -> int:
    """卡片的书内起始页；解析失败时返回 -1。"""
    m = re.search(r"\d+", str(card.get("page") or ""))
    return int(m.group()) if m else -1


def build_books() -> tuple[list[dict], list[dict]]:
    concepts = [json.loads(l) for l in
                read(ROOT / "index" / "concepts.jsonl").splitlines() if l.strip()]
    by_ch: dict[tuple[str, int], list[dict]] = {}
    for c in concepts:
        by_ch.setdefault((c.get("book") or "harris", int(c["chapter"])), []).append(c)

    chapters: list[dict] = []
    books: list[dict] = []

    # ---------- Harris ----------
    meta = json.loads(read(ROOT / "index" / "chapters.json"))
    parts, cur = [], {"label": "导论 · 总览", "chapters": []}
    parts.append(cur)
    for i, m in enumerate(meta):
        n = int(m["chapter"])
        if m.get("part"):
            cur = {"label": m["part"], "chapters": []}
            parts.append(cur)
        key = f"ch{n}"
        cur["chapters"].append(key)
        note = next(NOTES.glob(f"ch{n:02d}-*.md"), None)
        note = note if note and not note.name.startswith("chan-") else None
        if note:
            title, body = strip_title(read(note))
            nt = clean_title(title)
            html = mdrender.render(body, shift=0, anchor_prefix=f"c{n}-s")
            text = plain(body)
        else:
            nt, html, text = "", "", ""
        p0 = int(m["book_page"])
        p1 = (int(meta[i + 1]["book_page"]) - 1) if i + 1 < len(meta) else HARRIS_LAST_PAGE
        chapters.append(dict(key=key, rt=f"ch/{n}", bk="harris", bshort="Harris",
                             n=n, num=f"{n:02d}", title=m["title"], nt=nt,
                             lbl=m["title"],
                             part=cur["label"], p0=p0, p1=p1,
                             secs=len(m.get("sections") or []),
                             html=html, text=text,
                             nc=len(by_ch.get(("harris", n), []))))
    books.append(dict(key="harris", short="Harris 2003",
                      tag="市场微观结构 · Trading and Exchanges",
                      parts=parts, order=[c["key"] for c in chapters]))

    # ---------- Chan ----------
    cmeta = {int(m["chapter"]): m for m in
             json.loads(read(ROOT / "index" / "chapters-chan.json"))}
    cparts = [{"label": "Part I · 想法与回测（p.11–80）", "chapters": []},
              {"label": "Part II · 系统与专题（p.93–192）", "chapters": []}]
    for spec in CHAN_CHAPTERS:
        m = cmeta[spec["n"]]
        key = spec["key"]
        grp = cparts[0] if spec["n"] in (2, 3) else cparts[1]
        grp["chapters"].append(key)
        paths = sorted(NOTES.glob(spec["glob"]))
        if paths:
            html, text = render_note(paths, f"{key}")
            nt = clean_title(strip_title(read(paths[0]))[0]) + spec["suffix"]
        else:
            html, text, nt = "", "", m["title"] + spec["suffix"]
        chapters.append(dict(key=key, rt=f"ck/{spec['n']}", bk="chan", bshort="Chan",
                             n=spec["n"], num=str(spec["n"]), title=m["title"],
                             nt=nt or m["title"], lbl=spec.get("lbl") or m["title"] + spec["suffix"],
                             part=grp["label"],
                             p0=spec["p0"], p1=spec["p1"],
                             secs=len(m.get("sections") or []),
                             html=html, text=text,
                             nc=len([o for o in by_ch.get(("chan", spec["n"]), [])
                                     if spec["p0"] <= pgstart(o) <= spec["p1"]])))
    books.append(dict(key="chan", short="Chan 2021",
                      tag="量化交易实务 · Quantitative Trading",
                      parts=cparts,
                      order=[c["key"] for c in chapters if c["bk"] == "chan"]))
    return chapters, books


def build_concepts() -> list[dict]:
    rows = []
    for line in read(ROOT / "index" / "concepts.jsonl").splitlines():
        if not line.strip():
            continue
        c = json.loads(line)
        bk = c.get("book") or "harris"
        ch = int(c["chapter"])
        rows.append({
            "id": c["id"], "bk": bk, "k": (f"ch{ch}" if bk == "harris" else None),
            "rt": (f"ch/{ch}" if bk == "harris" else f"ck/{ch}"),
            "bshort": "Harris" if bk == "harris" else "Chan",
            "num": f"{ch:02d}" if bk == "harris" else str(ch),
            "zh": c["term_zh"], "en": c["term_en"], "ch": ch,
            "pg": c["page"].replace("p.", ""), "tp": c["type"],
            "df": c["definition"], "fm": c.get("formula") or "",
            "ai": c.get("ai_use") or "", "tg": c.get("tags") or [],
        })
    rows.sort(key=lambda r: (r["bk"] != "harris", r["ch"],
                             [int(x) for x in re.findall(r"\d+", r["pg"])] or [0]))
    return rows


def build_glossary() -> list[dict]:
    rows = []
    for line in read(ROOT / "index" / "glossary.md").splitlines():
        s = line.strip()
        if not s.startswith("|") or set(s) <= set("|-: "):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 7 or cells[0] == "English":
            continue
        ids = re.findall(r"`([^`]+)`", cells[6])
        rows.append({"en": cells[0], "zh": cells[1], "tp": cells[2],
                     "bk": cells[3], "ch": cells[4], "pg": cells[5], "ids": ids})
    return rows


def build_pages() -> dict:
    pages = {}
    for key, fname in (("lens", "00-ai-trading-lens.md"),
                       ("gap", "98-gap-map.md"),
                       ("rules", "99-hard-rules.md")):
        p = next(NOTES.glob(fname.split("-")[0] + "-*.md"))
        title, body = strip_title(read(p))
        pages[key] = {"title": title,
                      "html": mdrender.render(body, shift=0, anchor_prefix=key + "-s")}
    themes = ROOT / "index" / "themes.md"
    if themes.exists():
        title, body = strip_title(read(themes))
        pages["themes"] = {"title": title,
                           "html": mdrender.render(body, shift=0, anchor_prefix="th-s")}
    return pages


def main() -> None:
    chapters, books = build_books()
    concepts = build_concepts()
    glossary = build_glossary()
    pages = build_pages()

    tags: dict[str, int] = {}
    types: dict[str, int] = {}
    for c in concepts:
        types[c["tp"]] = types.get(c["tp"], 0) + 1
        for t in c["tg"]:
            tags[t] = tags.get(t, 0) + 1

    data = {
        "meta": {
            "title": "AI 交易知识库",
            "books": len(books),
            "chapters": len(chapters),
            "concepts": len(concepts),
            "terms": len(glossary),
            "chars": sum(len(re.findall(r"[\u4e00-\u9fff]", c["text"])) for c in chapters),
        },
        "books": books,
        "chapters": chapters,
        "concepts": concepts,
        "glossary": glossary,
        "pages": pages,
        "tags": sorted(tags.items(), key=lambda kv: -kv[1]),
        "types": sorted(types.items(), key=lambda kv: -kv[1]),
    }

    payload = json.dumps(data, ensure_ascii=False,
                         separators=(",", ":")).replace("<", "\\u003c")
    html_out = TEMPLATE.read_text(encoding="utf-8").replace("__KB_DATA__", payload)

    SITE.mkdir(exist_ok=True)
    # GitHub Pages：.nojekyll 跳过 Jekyll 处理；404 兜底回首页（本页用 hash 路由）
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    (SITE / "404.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<script>location.replace("/" + location.hash);</script>'
        '<p style="font:15px system-ui;padding:24px">'
        '<a href="/">回到知识库首页</a></p>',
        encoding="utf-8")
    (SITE / "index.html").write_text(html_out, encoding="utf-8")
    kb = (SITE / "index.html").stat().st_size / 1024
    print(f"docs/index.html  {kb:.0f} KB · {len(books)} 书 · {len(chapters)} 篇 "
          f"· {len(concepts)} 概念卡 · {len(glossary)} 术语")


if __name__ == "__main__":
    main()
