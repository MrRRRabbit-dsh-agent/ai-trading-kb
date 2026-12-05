# 信息呈现规范（VISUAL_SPEC）

知识库的正文不用连续散文。每条内容按**它的推理形状**选一种块，块有固定语义，
读者看标签就知道该块回答什么问题、可信度来自哪里。

这一套不是自创：每个块都对应一个已有的、被行业或标准组织用了几十年的做法，
下表列出出处与它解决的问题。

## 一、依据的标准

| 标准 / 实践 | 出处 | 在本库中的落点 |
|---|---|---|
| 金字塔原理（结论先行，SCQA） | Barbara Minto, *The Pyramid Principle*, 1987 | `:::lead` 块：每章第一块就是结论 |
| BLUF（Bottom Line Up Front） | 美军公文写作规范（Army AR 25-50 等） | 同上；章首不铺垫 |
| DITA 主题类型（concept / task / reference / glossary） | OASIS DITA 1.3（2015） | 卡片 type 枚举：definition / mechanism / rule / empirical / warning |
| Information Mapping 块类型 | Robert Horn, *Mapping Hypertext*, 1989 | 七段模板本身就是块分类：定义、过程、原理、分类、事实 |
| 决策表（Decision Table） | DMN 1.3（OMG，2019）；更早见结构化分析 | `:::decision`：条件 → 结果 → 机制 → 页码 |
| 断言–证据–反驳（Toulmin 论证模型） | Stephen Toulmin, *The Uses of Argument*, 1958 | `:::evidence`：断言 / 机制 / 出处 三列 |
| 架构决策记录（ADR） | Michael Nygard, 2011 | `:::note` 记录边界与取舍，不写进主张 |
| 规范动词（MUST / SHOULD / MAY） | RFC 2119 / RFC 8174 | 检查单条目写成可判定句，不用"应该注意" |
| 检查单（do-confirm） | Gawande, *The Checklist Manifesto*, 2009；航空与 WHO 手术安全表 | `:::check`：上线前逐条打勾 |
| 数据墨水比与图形诚实 | Tufte, *The Visual Display of Quantitative Information*, 1983；Cleveland & McGill (1984) 图形感知排序 | SVG 图元：零基线、无装饰、数值直接标注 |
| IBCS 图表规范（SUCCESS） | Hichert + Schettler, International Business Communication Standards | 同一口径才能同图比较；图必带单位与出处 |
| 分块与认知负荷 | Miller (1956) 7±2；Sweller 认知负荷理论 | 每块 ≤7 行；一张表只回答一个问题 |
| 简明语言 | ISO 24495-1:2023；US Plain Writing Act (2010) | 一句话一个断言，动词开头，不嵌套从句 |
| 文档四分法 | Diátaxis（Procida）：tutorial / how-to / reference / explanation | 笔记 = explanation，硬规则 = how-to，术语表 = reference，本文件 = 规范 |

## 二、块词表

写作时只用下面这些块，别的排版都不认。

| 指令 | 语义 | 什么时候用 | 硬性要求 |
|---|---|---|---|
| `:::lead` | 本章结论 | 每章开头一次 | 3 句以内，含"是什么 + 为什么值钱"；不带页码 |
| `:::chain` | 因果链 / 流程 | 机制有先后顺序时 | 每步 ≤14 字；用 `标题｜说明` 可加副注 |
| `:::decomp` | 分解（整体 = 分量） | 结构可加（成本、价差、收益、缺口） | 首行写整体，后面每行一个分量，可带右标签 |
| `:::bars` | 同口径数值比较 | 三个以上数字要比大小 | 零基线，禁截断轴，数字直接标在条上 |
| `:::decision` | 决策表 | "在什么条件下变成什么" | 列顺序固定：条件 / 结果 / 机制 / 页码 |
| `:::params` | 参数表 | 可核对的数字、比例、阈值 | 必须写条件列；缺条件的数字不许进表 |
| `:::trap` | 常见误读 | 有"以为 X 其实 Y，代价 Z"时 | 列固定：以为 / 实际 / 代价 |
| `:::evidence` | 断言与出处 | 机制类主张，一段话压成一行 | 列固定：断言 / 机制 / 页码 |
| `:::check` | 检查单 | 上线、复盘、评审前 | 每条能被"是/否"判定，不许写"注意…" |
| `:::note` | 边界声明 | 限定条件、版本差异、书的矛盾 | 只写约束，不写新主张 |

图元（`chain` / `decomp` / `bars`）由 `scripts/svg.py` 生成 SVG，跟着主题换色，
离线可用、可 diff、不依赖任何 JS 库。

## 三、写作规则

1. **一个块只回答一个问题。** 超过 7 行就拆。
2. **每个数字必须带条件与页码。** 参数表没有条件列等于没写。
3. **散文只保留两类**：块与块之间的过渡句（≤2 句），以及无法结构化的原书引文（用引用块）。
4. **不用形容词替代数字。** "价差很宽" → "1 美元股票 10 美分价差 = 10%"（p.312）。
5. **矛盾照写。** 书里两处数字冲突时，用 `:::trap` 或 `:::note` 并列，不替作者圆场。
6. **推断要点名。** 书里没说的推论，前面加"（推断）"字样，或直接不写。
7. **图必有 caption 与页码。** 图脱离出处等于装饰。

## 四、验收清单（改完一章逐条过）

- [ ] 章首是 `:::lead`，读三句能知道这章值多少钱
- [ ] 机制不是连续段落，而是 `chain` / `decomp` / `decision` / `evidence` 之一
- [ ] 所有数字都在 `params` 表里，且有条件列与页码
- [ ] 至少一个 `:::trap`，写清误读的代价
- [ ] 至少一个 `:::check`，每条可判定
- [ ] 每块 ≤7 行；表格列数 ≤5
- [ ] 与原文核对过：数字、页码、术语

## 五、落地状态

- 渲染器：`scripts/md.py`（`:::` 指令解析）+ `scripts/svg.py`（`chain` / `decomp` / `bars` 三种图元）
- 样式：`scripts/site_template.html` 的「结构化块」段（`.lead / .chk / .dt / .pt / .trap / .ev / .note / .fig`）
- 全库状态：**35 篇全部改写完成**（2 本书、841 张概念卡未被改动）

  | 块类型 | 数量 | 说明 |
  |---|---|---|
  | `:::lead` | 35 | 每篇一章一个，无例外 |
  | `:::evidence` | 48 | 断言 / 机制 / 页码 |
  | `:::params` | 88 | 所有数字的落脚点 |
  | `:::decision` | 41 | 条件 → 结果 → 机制 → 页码 |
  | `:::trap` | 38 | 以为 / 实际 / 代价 |
  | `:::check` | 36 | 上线前可判定项 |
  | `:::note` | 43 | 口径声明与书内矛盾 |
  | 图（SVG） | 79 | chain / decomp / bars |
  | 表格 | 263 | 含上述块内表格 |

- 逐篇改写前后的汉字数、页码集合、块分布由 `scripts/check_rewrite.py` 自动核对：**38 篇全部 `ok`，0 WARN 0 FAIL**（页码集合必须为超集、数字字面量不得丢失、七个小节标题一字不改、块行数与列数合规）。
- 散文版留档：`notes/.archive/prose-v1/`（38 个文件，改写前快照）、`notes/.archive/ch14-bidask-v1-prose.md`
- 复现命令：`python3 scripts/check_rewrite.py && python3 scripts/build_index.py && python3 scripts/validate.py && python3 scripts/build_site.py`
