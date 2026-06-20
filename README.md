# 红利股 vs 10Y 国债收益率：一个可跑的多因子轮动分析

> 起因：用户问 "境内最近红利股跌，按理说大盘不好不该涨么？"
>
> 这个仓库把那段定性分析变成了一段可执行的代码：用四个可观察的因子
> （股息利差、动量、波动率、利率方向），在 2020-01 ~ 2026-06 的样本上
> 做轮动回测，输出对照基准（一直持有红利、一直持有沪深300）的业绩
> 和图表。

**完全使用 Python 标准库实现**，不需要 `pip install` 任何东西就能跑
（沙箱友好）。如果本地有网，可以一行切换到 AkShare 真实数据。

---

## 1. 为什么红利股近期跑输？—— 四个可量化的因子

报告 `outputs/report.md` 里有详尽版本。简化版：

| 因子                          | 方向 | 含义 |
|-------------------------------|------|------|
| **股息利差** (5% − 10Y 国债)  | 越大越多头 | "类债资产"对债券的相对吸引力 |
| **60 日动量**                 | 越大越多头 | 趋势确认；右侧 momentum |
| **20 日已实现波动率**         | 越小越多头 | 波动飙升 → 拥挤交易要踩踏 |
| **60 日 10Y 利率变化**        | 越负越多头 | 利率下行 = 红利久期端的顺风 |

把每个因子做 **3 年滚动 z-score**，加总成一个分数：

```
score_t = z(spread)  +  z(momentum)  -  z(vol)  -  z(yield_change)
position_t = 1 if score_t > 0 else 0     # 长仓择时，T+1 执行
```

当 **三件事同时反转**——利率反弹、波动率抬升、动量转负——分数立刻翻
负，策略空仓躲过下跌。这恰好就是 2025 H2 → 2026 H1 红利板块在合成
样本里所演绎的剧本。

---

## 2. 仓库结构

```
1/
├── README.md                       # 本文件
├── run.py                          # 一键入口
├── requirements-optional.txt       # 仅在用 AkShare 真实数据时需要
└── dividend_rotation/
    ├── __init__.py
    ├── __main__.py                 # 支持 python -m dividend_rotation
    ├── stats.py                    # 滚动统计 / 相关 / z-score (纯 stdlib)
    ├── data.py                     # 合成数据生成器 + 可选 AkShare loader
    ├── strategy.py                 # 4 因子打分轮动
    ├── backtest.py                 # 回测引擎 + 业绩指标
    ├── report.py                   # ASCII 图 + Markdown 报告
    └── main.py                     # CLI
```

`outputs/` 是程序生成的，运行后会有：

- `prices.csv` — 合成或真实的 dividend_index / broad_index / yield_10y
- `signals.csv` — 每日的因子值、z-score、score、position
- `equity.csv` — 策略与两个基准的日收益、净值曲线
- `report.md` — **可读的最终报告**（推荐直接看这个）

---

## 3. 跑起来

只要有 Python ≥ 3.10 就行，**不需要装任何依赖**。

```bash
# 默认：合成数据，沙箱友好
python3 run.py

# 或：作为模块运行
python3 -m dividend_rotation

# 调整参数
python3 -m dividend_rotation --seed 7 --threshold 0.5 --cost-bps 10

# 切换到真实数据（需要 pip install akshare pandas + 出网权限）
python3 -m dividend_rotation --source akshare
```

控制台会打印一段简明摘要；完整结果在 `outputs/report.md`。

---

## 4. 合成数据是怎么"造"的（为什么不算作弊）

`data.py::synthetic_dataset` 不是随便撒的随机数，而是**按定性叙事
喂参数**生成的：

1. **2020–2024**：10Y 国债收益率从 3.10% 一路下行到约 2.0%；红利
   指数因为 "资产荒 + 中特估" 主线一路跑赢沪深 300。
2. **2024 末 – 2025 中**：利率见底 ~1.65%，红利指数继续上涨但波动
   率上升（拥挤交易特征）。
3. **2025 H2 起**：利率反弹到 ~2.05%，叠加 AI / 成长股风格切换，
   红利指数被减仓——这是用户原始问题里观察到的现象。
4. 整段样本的相关结构（红利收益对 60 日 yield 变化的 β、红利与
   沪深300 的相关性 ~0.55）都被显式刻进生成函数里。

它**不是预测真实价格**，而是给策略代码一组带"剧本"的数据，让整套
分析端到端可复现。**所有结论必须在真实数据上重新验证**。
切到 AkShare 后端即可。

---

## 5. 设计上的小细节

- **零外部依赖**：`stats.py` 自己实现了 rolling mean/std/corr/zscore，
  全部基于 list。这样在任何 Python 解释器里 `python3 run.py` 都能跑。
- **无未来信息**：策略在 day t 用到的所有输入都是 ≤ t-1 的数据，
  回测里再加一天执行延迟（day t 决策 → day t+1 执行）。
- **3 年滚动 z-score**：因子尺度跨周期可比，不会因为 2020 那段极
  端低利率把后面所有信号"压扁"。
- **真实交易成本**：每次 0/1 切换扣 5bps（默认，可调）。
- **基准是两条**：买持红利 + 买持沪深300，避免单基准误导。

---

## 6. 报告示例（节选自 `outputs/report.md`）

```
Equity curves (start = 1.00)
   ...   * strategy   + buy&hold dividend   . buy&hold broad
   (ASCII line chart)
```

```
| Strategy            | Total return |   CAGR | Vol    | Sharpe | Max DD     | Calmar | Hit rate |
| 4-factor rotation   |       +XX.X% |  +X.X% |  X.X%  |  X.XX  |    -X.X%   |  X.XX  |    XX.X% |
| Buy & hold dividend |       +XX.X% |  +X.X% |  X.X%  |  X.XX  |   -XX.X%   |  X.XX  |    XX.X% |
| Buy & hold broad    |       +XX.X% |  +X.X% |  X.X%  |  X.XX  |   -XX.X%   |  X.XX  |    XX.X% |
```

具体数字以本机 `python3 run.py` 后生成的 `outputs/report.md` 为准。

---

## 7. License / 免责声明

本项目仅作技术演示，**不构成任何投资建议**。合成数据不代表真实
市场行情，回测结果在不同参数 / 数据下会有显著差异。
