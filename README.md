# AI 交易知识库（Trading KB）

面向 AI/量化交易系统的**机制事实库**。目标不是"读完多少书"，而是把每一份材料拆成
可以被代码直接调用的三种资产：

| 层 | 目录 | 形态 | 谁用 |
|---|---|---|---|
| **结构层** | [`index/`](index) | 章节/小节/页码索引、概念卡 JSONL、术语表 | 检索、RAG、引用定位 |
| **语义层** | [`notes/`](notes) | 每章一篇结构化笔记（机制、公式、参数、误读） | 人读、模型上下文注入 |
| **证据层** | [`raw/`](raw) | 原文抽取（带书内页码标记）+ 章节切分 | 回溯核对、二次抽取 |

三层用同一套 id 对齐：`harris.ch14.spread_decomposition` 同时出现在概念卡、
笔记的 `## 关键定义与公式` 表、以及 `raw/chapters/ch14.txt` 的 `<<<P303>>>` 附近。

## 为什么这样组织

交易策略的失败极少来自"不知道原理"，而来自**把制度细节当成理所当然**：

- 回测里市价单立刻成交、按中间价成交 —— 真实世界里市价单吃价差、限价单承担
  逆向选择，两者成本结构完全不同。
- 把"流动性"当成标的的静态属性 —— 它是内生变量，随波动率、信息不对称、
  竞争结构实时变化，你的策略自己就是它的成因之一。
- 用 VWAP 当业绩基准 —— VWAP 是可被操纵的基准，用它会奖励特定下单模式。
- 把价差当成一个数 —— 它是两笔补偿的叠加：做市商提供即时性的成本，以及他面对
  知情交易者的预期亏损（逆向选择）。只有后者会随你的信息优势变化。

知识库要能对以上每一条给出**可判定的事实 + 页码**，而不是"一般来说成本很重要"。

## 当前书目

| ID | 材料 | 状态 | 规模 |
|---|---|---|---|
| `harris` | Larry Harris, *Trading and Exchanges: Market Microstructure for Practitioners*, Oxford University Press, 2003 | 全文抽取 + 29 章笔记 + 概念卡 | 656 页 / 29 章 / 8 部分 / 250 小节 / 512 卡 |
| `chan` | Ernest P. Chan, *Quantitative Trading: How to Build Your Own Algorithmic Trading Business*, **2nd ed.**, Wiley, 2021 | 全文抽取 5 章（跳过 ch1/4/8）+ 6 篇笔记 + 概念卡 | 256 页 / 入库 5 章 / 46 小节 / 329 卡 |

两本书是**互补而非重复**：Harris 给机制（市场为什么这样运转、成本从哪来、
对手盘是谁），Chan 给度量（怎么算 Sharpe、怎么拆回测偏差、仓位多大）。
接口是「成本」这一项——Harris 定义它、Chan 把它塞进回测并判断策略还剩什么。

入库范围与读数见 [`sources/harris-2003.md`](sources/harris-2003.md)、
[`sources/chan-2021.md`](sources/chan-2021.md)；
到实盘的缺口清单见 [`notes/98-gap-map.md`](notes/98-gap-map.md)。

## 怎么用

**先读这一篇**：[20 条硬规则](notes/99-hard-rules.md) —— 全库的 review checklist。

**给模型注入上下文**（优先，省 token）：

```bash
# 单章语义层
cat notes/ch14-bid-ask-spreads.md
cat notes/chan-ch03-backtesting.md
# 按 tag 捞概念卡
grep '"tags".*"execution"' index/concepts.jsonl | jq -r '.id + " | " + .definition'
```

**回溯原文**：

```bash
# 书内页码 p.303 → PDF 第 316 页
sed -n '/<<<P303>>>/,/<<<P304>>>/p' raw/chapters/ch14.txt
```

**校验新增内容**（写完新笔记/概念卡后跑）：

```bash
python3 scripts/validate.py     # 检查 JSONL schema、id 唯一性、页码格式、章节覆盖
python3 scripts/build_index.py  # 重建 index/concepts.jsonl 与 index/glossary.md
```

## 目录约定

```
trading-kb/
├── README.md              # 本文件：章程、约定、增长路线
├── KB_SPEC.md             # 撰稿规范：模板、术语统一表、概念卡字段
├── raw/
│   ├── harris_full.txt    # 全文，<<<PAGE n>>> 为 PDF 页码
│   ├── harris_pages.json  # 逐页文本数组（0-based）
│   └── chapters/ch01..29.txt  # 按章切分，<<<P{书内页码}>>> 标记
├── notes/
│   ├── 00-ai-trading-lens.md  # 编者按：这本书怎么用在一个 AI 交易系统里
│   ├── ch01..ch29-*.md        # 每章一篇（29 篇）
│   └── 99-hard-rules.md       # ★ 蒸馏出的 20 条判据，review checklist
├── concepts/ch01..ch29.jsonl  # 每章概念卡
├── index/
│   ├── chapters.json      # 机器可读章节/小节/页码
│   ├── outline.md         # 人读版全书结构
│   ├── themes.md          # 作者自述的 9 条贯穿主线 → 章节映射
│   ├── by_tag.json        # tag 倒排索引（按用途检索，不按章节）
│   ├── concepts.jsonl     # 合并后的概念卡（build_index.py 生成）
│   └── glossary.md        # 术语表（含首次出现位置）
├── sources/harris-2003.md # 来源卡：版本、结构、可靠性、已知缺陷
└── scripts/{build_index,validate}.py
```

## 增长路线

这份知识库按"**机制 → 度量 → 策略 → 工程**"四层扩，不按书单扩。

- [x] **L1 机制层**（市场怎么运转）：Harris 2003 —— 交易制度、指令类型、
      参与者、价差与流动性来源。**当前批次。**
- [ ] **L2 度量层**：交易成本与业绩评价的现代实现（实现价差与冲击的估计、
      高频波动率估计、多重检验与 deflated Sharpe、回测过拟合的诊断）。
- [ ] **L3 策略层**：可检验的收益来源（趋势/截面动量/套利/做市/事件），
      每条必须带"为什么对手方会持续亏钱"的经济学解释。
- [ ] **L4 工程层**：数据管道、撮合模拟器、执行算法、风控与运维。

每条新增材料必须先定义：**它补齐了哪一层、哪一个可判定的问题**。
补不上就不入库 —— 知识库的最大风险是变成读书笔记堆积。

## 已知边界

- Harris 2003 描述的是**美国市场 2003 年前后**的制度：NYSE 专家制度、
  Nasdaq 做市商、1/8 与 1/16 报价、Regulation NMS 之前的碎片化格局。
  这些制度大半已经消失，但**机制不会消失**：凡是笔记里出现具体制度，
  都要能回答"这个机制在今天以什么形式继续存在"。
- 本书不涉及：资产定价模型、因子构造、机器学习、组合优化、加密市场。
  这些是 L2/L3 的缺口，不要从这本书里硬凑。
- 抽取自 PDF 文本层，表格与图注有错行；凡引用数字必须回原文核对页码。

## 呈现规范（不是纯文字）

笔记正文按块组织，块有固定语义，读者看标签就知道该块回答什么：结论框 / 因果链 /
分解图 / 决策表 / 参数表 / 误读表 / 断言-证据表 / 检查单 / 边界声明。
依据 Minto 金字塔、BLUF、DITA 主题类型、DMN 决策表、Toulmin 论证、RFC 2119、
IBCS 与 Tufte 的图形规则。完整词表与验收清单见 [VISUAL_SPEC.md](VISUAL_SPEC.md)。

**全库 35 篇已按该规范改写完毕**：365 个语义块（35 结论框 / 48 断言-证据 / 88 参数表 /
41 决策表 / 38 误读 / 36 检查单 / 43 边界声明）+ 79 张 SVG 图 + 263 张表，纯散文只剩过渡句与
原书引文段落。改写前后的事实一致性由 `scripts/check_rewrite.py` 自动核对（页码集合必须为超集、
数字字面量不得丢失、七个小节标题一字不改）：38 篇全部 `ok`。

样板章：[notes/ch14-bid-ask-spreads.md](notes/ch14-bid-ask-spreads.md)。改写前的散文版留档在
`notes/.archive/prose-v1/`，可用于对照两种表达方式的信息密度。

## 手机上随时看（GitHub Pages）

`docs/` 就是发布目录（单文件 + `.nojekyll` + 404 兜底），开启 Pages 之后手机浏览器直接打开：

```
https://<你的 GitHub 用户名>.github.io/<仓库名>/
```

- 结构：`Settings → Pages → Source: Deploy from a branch → Branch: main / docs`
- 手机端已适配：抽屉式目录、44px 触控高度、表格与图元横向滚动而不撑破页面、
  深色/浅色跟随系统、记住上次读到的章节（localStorage）。
- 重发版式：改完笔记跑 `python3 scripts/build_site.py`，提交并推送 `docs/index.html` 即可。
- **不发布 `raw/`**：那里是原书逐页文本（版权物），留在本地做证据层；`.gitignore` 已排除。

## 交互式浏览（docs/index.html）

知识库另有一个单文件网页版，用于"翻着看"而不是"grep 着查"：

- **打开**：直接双击 `docs/index.html`（file:// 即可，零外部依赖、无网络请求）；
  手机上看则用 GitHub Pages，见下节。
- **六个视图**：概览 / 正文（2 书 35 篇，含页内目录与上一章下一章）/ 841 张概念卡
  （按 tag、章节筛选，可看每卡出处书章页）/ 术语表 808 条（点列头排序、点 id 跳概念卡）/
  20 条硬规则与缺口图 / 全文搜索（命中带上下文摘录）。
- **两套路由**：Harris `#/ch/14`，Chan `#/ck/3`（ch7 分两篇：`#/ck/7a`、`#/ck/7b`）；
  另有 `#/c` 概念卡、`#/g` 术语表、`#/l` 主线、`#/p` 缺口图、`#/r` 硬规则。
- **重建**：`python3 scripts/build_site.py` —— 读 `notes/*.md` 与 `index/*.json`，
  在 Python 侧把 Markdown 预渲染成 HTML（`scripts/md.py`），数据内联进单文件。
  改完笔记重跑一次即可，不需要 npm、不需要联网。
- **事实源仍是 Markdown/JSONL**：H5 只是渲染层，永远不要把内容改在 `docs/` 里。

编辑完笔记后的标准动作：`python3 scripts/validate.py && python3 scripts/build_index.py && python3 scripts/build_site.py`。
