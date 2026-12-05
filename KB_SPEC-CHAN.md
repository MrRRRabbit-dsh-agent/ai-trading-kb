# 撰稿规范（第二本书：Chan 2021）

本文件是 `KB_SPEC.md` 的**增量补丁**。写第二本书的笔记与概念卡时，
两份规范都要遵守；本文件覆盖其中与"书别、编号、页码、标签"相关的部分。

## 0. 一句话

Harris 2003 讲**市场为什么这样运转**；Chan 2021 讲**怎么把策略做出来并验证它**。
写 Chan 的卡片时，默认读者已经读过 Harris，**不要重复解释价差、逆向选择、做市商**，
只在需要时用一行引用（例：「成本口径见 Harris ch21」）。

## 1. 身份与编号

- 概念卡 id：`chan.chNN.slug`
  - `NN` 两位章号（`ch02`/`ch03`/`ch05`/`ch06`/`ch07`）
  - `slug` 全小写英文下划线，≤ 40 字符，语义化（`sharpe_ratio`、`survivorship_bias`）
  - 例：`chan.ch03.deflated_sharpe`、`chan.ch06.fractional_kelly`
- 概念卡 JSONL 必须**多一个字段** `"book": "chan"`（放在 `id` 之后）。
- 其余 10 个字段顺序与含义不变：
  `id, book, term_zh, term_en, chapter, page, type, definition, formula, ai_use, tags`
- `chapter` 是**整数**（2/3/5/6/7），不是字符串。

## 2. 页码

- 一律用**书内页码**：`书内页码 = PDF 页码 − 24`。
- 正文范围 p.1–204（附录 MATLAB p.199–204，Bibliography p.205 之后不引）。
- 格式严格 `p.NNN` 或区间 `p.NNN-MMM`，例：`p.47`、`p.57-71`。
- 引用必须真实存在于你读到的文本里。**禁止推断页码**：拿不准就引章节内已确认的锚点页码。

## 3. 标签词表

现有 18 个（Harris 制度词汇）：`microstructure, liquidity, execution, cost, risk,
measurement, market-design, regulation, orders, data, informed, performance,
manipulation, volatility, arbitrage, adverse-selection, labeling, inventory`

Chan 新增 4 个，**只在这四种语义下使用**：

| tag | 用于 |
|---|---|
| `backtest` | 回测方法论、回测偏差、平台、样本外验证、参数稳定性 |
| `statistics` | 估计量、显著性、多重检验、协整与平稳性检验、分布假设 |
| `risk` | 仓位、杠杆、Kelly、回撤控制、风险预算、破产概率（已有，扩展用法） |
| `ops` | 工程与运维：架构、下单状态机、对账、监控、数据管道、灾备 |

一张卡 1–3 个 tag，首选最具体的那一个。

## 4. 内容要求（比 Harris 更硬）

1. **可执行性**：每张卡的 `ai_use` 必须回答"这条在代码/流程里约束了什么"，
   写成可检验的句子（例：「回测输出必须同时给毛收益、成本、净收益三段，缺一段视为未验证」），
   不要写"有助于理解风险"这类空话。
2. **数值必须精确**：书里给了数字就照抄（如四语言回测 Sharpe ≈ 0.7837、4 个标准差异常阈值、
   Kelly 公式的 f*）。不要四舍五入成"约 0.8"。
3. **区分"书说"与"公认"**：Chan 的个人主张（如"日频散户不必看盘口"）要标成
   `type: "warning"` 或 `empirical`，不要当成定律。
4. **公式**：用 Unicode 数学符号写纯文本（`f* = (m − r)/s²`），不要 LaTeX。
   每个公式必须紧跟一句"各符号含义 + 适用前提"。
5. **不虚构**：书里没有的方法（Johansen、Kalman、Almgren-Chriss、Hurst、XGBoost 等）
   **不得**写成"Chan 提到"。如需交叉引用，写在"与其他章的联系"里并注明是外部补充。
6. **术语首次出现给英文**，此后用本库固定译名（见 `index/glossary.md`）。

## 5. 笔记模板（7 段，与 Harris 一致）

```
# ChNN 中文标题 · English Title

> 所属部分：… ｜ 书页 p.X–Y ｜ 章节小节数：N（N.1–N.M）

## 一句话定位
## 核心机制
## 关键定义与公式
## 数量与参数
## 对 AI 交易系统的含义
## 常见误读
## 与其他章的联系
```

- `## 对 AI 交易系统的含义`：写**接口/参数/验收标准**，不写感想。
- `## 常见误读`：至少 2 条，写"很多人以为…实际上…"。
- 正文 ≥ 1200 汉字（ch3/ch7 这类大章 ≥ 2000）。
