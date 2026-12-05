# KB_SPEC — 知识库写作规范（所有章节笔记必须遵守）

## 0. 这是什么

这是「AI 交易知识库」的第一批摄入内容：Larry Harris, *Trading and Exchanges: Market
Microstructure for Practitioners* (Oxford University Press, 2003)。

知识库不是读书笔记，不是书摘。它是**可被 AI 交易系统的设计与决策直接调用的事实库**：
每一条都必须是可执行的机制、可计算的定义、或可检验的约束。

## 1. 硬性要求

- 语言：简体中文。**术语首次出现必须给出英文原词**，例如「报价驱动市场（quote-driven market）」。
  英文缩写、公式、变量名、命令保持原样。
- 只写书里**实际写了**的东西。不要补充你自己的市场经验、不要写 2003 年之后的变化、
  不要编造数据。书里没有的，写「本书未涉及」。
- **保留精确值**：数字、比例、天数、tick size、费率、阈值、法条编号、机构名、
  具体案例（如 1987 年崩盘、Nasdaq 1/8 报价、SOES）。凡是书里给了数，就抄下来。
- 页码引用格式：`(p.297)`，指**书内页码**，不是 PDF 页码。
- 公式用代码块或 LaTeX 行内。变量必须解释。
- 不要写「本章讲述了……」这种空话。直接写内容。
- 长度：每章 900–2200 字中文（密度优先，不要注水）。章节越重要越长。

## 2. 每章笔记的文件模板

```markdown
# Ch{NN} {中文标题} · {English Title}

> 所属部分：Part {X} {Part Title}　|　书页 p.{start}–{end}　|　章节小节数：{n}

## 一句话定位
（这一章在整本书的论证链条里负责哪一块。一句话。）

## 核心机制
（这一章讲的因果机制。用「因为…所以…」的句式，不要罗列。3–8 条，每条前面加粗小标题。）

**加粗小标题。** 内容……

## 关键定义与公式
（表格或列表。定义必须可直接判定：给出边界条件与反例。）

| 术语 | 英文 | 定义/公式 | 页 |
|---|---|---|---|

## 数量与参数
（书里出现的具体数值、比例、制度参数。没有就写「本章无硬性数值」。）

## 对 AI 交易系统的含义
（**最重要的一节**。写这一章的机制对建模/回测/执行/风控的具体约束。
必须写成「如果你的系统 X，那么你必须 Y，否则 Z」的形式。3–6 条。）

## 常见误读
（这一章最容易被量化研究者搞错的地方。2–4 条。如果书里明确警告过某个误解，优先写它。）

## 与其他章的联系
（1–3 条，指向具体章号。）
```

## 3. 概念卡（JSONL）规范

每章产出一个 `concepts/ch{NN}.jsonl`，每行一个 JSON 对象，一条概念一行。
**一章 8–25 条**，只收「可被系统调用」的概念：有定义的、有公式的、有判定规则的。
不要收「市场很重要」这种。

字段（严格按此顺序，不要增删）：

```json
{"id":"harris.ch14.spread_decomposition","term_zh":"买卖价差分解","term_en":"bid/ask spread decomposition","chapter":14,"page":"p.303","type":"formula","definition":"一句话可判定定义","formula":"S = ... （无则 null）","ai_use":"这条在 AI 交易系统里用来干什么（一句话，具体到模块）","tags":["execution","cost"]}
```

- `id`：`harris.ch{NN}.{snake_case_en}`，全局唯一。
- `type` 取值之一：`definition` / `formula` / `mechanism` / `rule` / `empirical` / `taxonomy` / `warning`
- `tags` 从固定词表选 1–4 个：`microstructure` `orders` `execution` `cost` `liquidity` `volatility` `informed` `adverse-selection` `inventory` `arbitrage` `manipulation` `regulation` `market-design` `measurement` `performance` `labeling` `risk` `data`
- `page`：书内页码，形如 `p.303` 或 `p.303-305`。找不到精确页码就给小节起点页。
- JSON 必须单行、UTF-8、不加注释。

## 4. 术语统一表（必须遵守，不要自创译名）

| English | 中文（本库固定用法） |
|---|---|
| market microstructure | 市场微观结构 |
| order-driven market | 订单驱动市场 |
| quote-driven market | 报价驱动市场 |
| dealer market | 做市商市场 |
| limit order | 限价指令 |
| market order | 市价指令 |
| stop order | 止损指令 |
| market-if-touched order | 触价指令 |
| tick | 最小价位变动 / tick |
| bid/ask spread | 买卖价差 |
| quoted spread | 报价价差 |
| effective spread | 有效价差 |
| realized spread | 实现价差 |
| price impact | 价格冲击 |
| adverse selection | 逆向选择 |
| informed trader | 知情交易者 |
| uninformed trader | 非知情交易者 |
| liquidity trader | 流动性交易者 |
| order anticipator | 指令预期者（抢跑者） |
| bluffing | 虚张声势 |
| order flow | 订单流 |
| price priority | 价格优先 |
| time precedence | 时间优先 |
| order flow externality | 订单流外部性 |
| price efficiency | 价格效率 |
| price discovery | 价格发现 |
| transaction cost | 交易成本 |
| implementation shortfall | 实施缺口 |
| VWAP | 成交量加权均价（VWAP） |
| block trade | 大宗交易 |
| upstairs market | 楼上市场 |
| crossing network | 撮合网络 |
| ECN | 电子通信网络（ECN） |
| specialist | 专家做市商（specialist） |
| scalping | 抢帽子 |
| front-running | 抢跑 |
| circuit breaker | 断路器 |
| price limit | 涨跌幅限制 |
| insider trading | 内幕交易 |

## 5. 写作口吻

像给一个要上线实盘系统的工程师写内部技术文档。断言要硬，边界要清。
不要「可能」「或许」「一般来说」——除非书里本身就是概率性陈述，那就写清楚概率条件。
