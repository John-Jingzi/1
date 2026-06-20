"""
ASCII charts and markdown report — stdlib only.

We don't have matplotlib in the sandbox, so we draw line charts as
text. The charts are reasonable to skim in a terminal, in a markdown
preview, or on GitHub. Each chart is a fenced code block in the
generated Markdown so the alignment is preserved.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional, Sequence, Tuple

from .backtest import BacktestResult, Metrics
from .data import MarketData
from .stats import rolling_corr, pct_change, rolling_change
from .strategy import StrategyOutput


Number = Optional[float]


# -- ASCII plotter ------------------------------------------------------------


@dataclass
class Series:
    name: str
    values: List[Number]
    marker: str = "*"          # single character


def _drop_none_in_place(s: Series) -> Series:
    """For ASCII rendering we just need numeric values. None becomes the
    previous value or skipped column; we keep the column but mark it
    absent by returning a parallel mask."""
    return s


def ascii_line_plot(
    title: str,
    series: Sequence[Series],
    width: int = 96,
    height: int = 20,
    y_label_fmt: str = "{:>9.2f}",
) -> str:
    """
    Render multiple series as overlaid ASCII line plot.

    - All series must share the same length.
    - None values are simply not plotted (column may be blank for that
      series).
    - The x-axis is downsampled by averaging into `width` columns.
    - The y-axis ranges over the union of valid points.
    """
    if not series:
        return "(no data)"

    n_raw = len(series[0].values)
    if any(len(s.values) != n_raw for s in series):
        raise ValueError("All series must have equal length")
    if n_raw == 0:
        return "(empty)"

    # Downsample to `width` columns by simple mean of non-None values.
    def downsample(vals: List[Number]) -> List[Number]:
        if width >= n_raw:
            return list(vals)
        out: List[Number] = []
        for c in range(width):
            lo = c * n_raw // width
            hi = (c + 1) * n_raw // width
            if hi <= lo:
                hi = lo + 1
            chunk = [v for v in vals[lo:hi] if v is not None]
            out.append(sum(chunk) / len(chunk) if chunk else None)
        return out

    cols = [downsample(s.values) for s in series]

    valid = [v for col in cols for v in col if v is not None]
    if not valid:
        return f"{title}\n(no plottable points)"

    y_min = min(valid)
    y_max = max(valid)
    if y_max == y_min:
        y_max = y_min + 1.0

    # Build empty grid: list of `height` rows, each a list of `width` chars.
    grid = [[" "] * width for _ in range(height)]

    for s_idx, col in enumerate(cols):
        marker = series[s_idx].marker
        for c, v in enumerate(col):
            if v is None:
                continue
            # Top of plot is row 0; map y_max -> 0, y_min -> height-1.
            frac = (v - y_min) / (y_max - y_min)
            row = int(round((1.0 - frac) * (height - 1)))
            row = max(0, min(height - 1, row))
            existing = grid[row][c]
            grid[row][c] = marker if existing == " " else "#"

    # Build y-axis labels: first row -> y_max, last row -> y_min.
    rows_out: List[str] = []
    for r in range(height):
        frac = 1 - r / (height - 1)
        y = y_min + frac * (y_max - y_min)
        rows_out.append(y_label_fmt.format(y) + " | " + "".join(grid[r]))
    rows_out.append(" " * 9 + " +" + "-" * width)

    legend_parts = [f"{s.marker} {s.name}" for s in series]
    legend = "          " + "    ".join(legend_parts)

    return "\n".join([title, ""] + rows_out + [legend])


# -- Drawdown helper ----------------------------------------------------------


def _drawdown_series(equity: List[float]) -> List[float]:
    out: List[float] = []
    peak = equity[0] if equity else 1.0
    for x in equity:
        peak = max(peak, x)
        out.append(x / peak - 1.0)
    return out


# -- Markdown report ----------------------------------------------------------


def _fmt_pct(x: float) -> str:
    return f"{x * 100:+.2f}%"


def _fmt_metric_row(name: str, m: Metrics) -> str:
    return (
        f"| {name:<20} "
        f"| {_fmt_pct(m.total_return):>12} "
        f"| {_fmt_pct(m.cagr):>10} "
        f"| {_fmt_pct(m.ann_vol):>10} "
        f"| {m.sharpe:>7.2f} "
        f"| {_fmt_pct(m.max_drawdown):>12} "
        f"| {m.calmar:>7.2f} "
        f"| {_fmt_pct(m.hit_rate_monthly):>10} |"
    )


def build_report(
    md: MarketData,
    sig: StrategyOutput,
    br: BacktestResult,
    metrics: Dict[str, Metrics],
) -> str:
    n = len(md)
    start, end = md.dates[0].isoformat(), md.dates[-1].isoformat()

    # Equity curves
    equity_chart = ascii_line_plot(
        "Equity curves (start = 1.00)",
        [
            Series("strategy", br.strategy_equity, "*"),
            Series("buy&hold dividend", br.buyhold_div_equity, "+"),
            Series("buy&hold broad", br.buyhold_broad_equity, "."),
        ],
    )

    # Drawdown of strategy vs buy&hold dividend
    dd_strat = _drawdown_series(br.strategy_equity)
    dd_div = _drawdown_series(br.buyhold_div_equity)
    drawdown_chart = ascii_line_plot(
        "Drawdown (0 = peak; values shown as fraction)",
        [
            Series("strategy DD", dd_strat, "*"),
            Series("buy&hold div DD", dd_div, "+"),
        ],
        y_label_fmt="{:>9.3f}",
    )

    # Dividend index vs 10Y yield (dual story) — normalise both to start=1
    div_norm = [v / md.dividend_index[0] for v in md.dividend_index]
    yld_norm = [v / md.yield_10y[0] for v in md.yield_10y]
    div_vs_yld = ascii_line_plot(
        "Dividend index vs 10Y yield  (both normalised to 1.00 at start)",
        [
            Series("dividend index", div_norm, "*"),
            Series("10Y yield", yld_norm, "+"),
        ],
        y_label_fmt="{:>9.3f}",
    )

    # Rolling 120d correlation between dividend daily returns and
    # daily change in 10Y yield. Negative is the dividend-bullish regime.
    div_returns = pct_change(md.dividend_index)
    yld_change = rolling_change(md.yield_10y, 1)
    div_returns_clean = [0.0 if r is None else r for r in div_returns]
    yld_change_clean = [0.0 if r is None else r for r in yld_change]
    corr = rolling_corr(div_returns_clean, yld_change_clean, 120)
    corr_chart = ascii_line_plot(
        "120-day rolling correlation: dividend daily return vs 10Y yield daily change",
        [Series("rolling corr", corr, "*")],
        y_label_fmt="{:>9.3f}",
    )

    # Position overlay — show the binary position over time
    position_chart = ascii_line_plot(
        "Strategy position over time  (1 = long dividend, 0 = cash)",
        [Series("position", [float(p) for p in br.position], "#")],
        height=4,
        y_label_fmt="{:>9.0f}",
    )

    # Latest snapshot
    last_score = sig.score[-1]
    last_pos = br.position[-1]
    last_yield = md.yield_10y[-1]
    last_div = md.dividend_index[-1]
    last_broad = md.broad_index[-1]

    score_str = f"{last_score:.2f}" if last_score is not None else "N/A"

    factor_table = (
        "| Factor              | Latest level | Latest z-score |\n"
        "|---------------------|-------------:|---------------:|\n"
        f"| yield spread (5% - 10Y) | {sig.yield_spread[-1]:.3f}% | "
        f"{(sig.z_spread[-1] if sig.z_spread[-1] is not None else float('nan')):+.2f} |\n"
        f"| 60d momentum        | {(sig.momentum[-1] or 0)*100:+.2f}% | "
        f"{(sig.z_momentum[-1] if sig.z_momentum[-1] is not None else float('nan')):+.2f} |\n"
        f"| 20d realised vol    | {(sig.realized_vol[-1] or 0)*100:.3f}% | "
        f"{(sig.z_vol[-1] if sig.z_vol[-1] is not None else float('nan')):+.2f} |\n"
        f"| 60d yield change    | {sig.yield_change[-1]:+.3f}pp | "
        f"{(sig.z_yield_change[-1] if sig.z_yield_change[-1] is not None else float('nan')):+.2f} |\n"
    )

    metrics_table = (
        "| Strategy            | Total return | CAGR       | Vol        | "
        "Sharpe  | Max DD       | Calmar  | Hit rate   |\n"
        "|---------------------|-------------:|-----------:|-----------:|"
        "--------:|-------------:|--------:|-----------:|\n"
        + _fmt_metric_row("4-factor rotation", metrics["strategy"]) + "\n"
        + _fmt_metric_row("Buy & hold dividend", metrics["buyhold_dividend"]) + "\n"
        + _fmt_metric_row("Buy & hold broad", metrics["buyhold_broad"]) + "\n"
    )

    # Notes lines from MarketData
    notes_block = "\n".join(f"- {line}" for line in md.notes) if md.notes else "- (none)"

    long_days = sum(1 for p in br.position if p == 1)
    long_share = long_days / max(n, 1)

    return f"""# 红利股 vs 10Y 国债收益率：轮动分析报告

**Data source:** `{md.source}`  
**Window:** `{start}` → `{end}` ({n} trading days)  
**Notes:**
{notes_block}

---

## 1. Why is the dividend trade falling now?

The synthetic dataset was deliberately calibrated to reproduce the
regime that the user asked about — see the project README for the full
narrative. The four observable signals each tell a piece of the story:

{factor_table}

**Latest composite score:** `{score_str}` → position **{last_pos}**
({"long dividend index" if last_pos == 1 else "out / in cash"}).

Last close — dividend index = `{last_div:.2f}`,
broad-market proxy = `{last_broad:.2f}`,
10Y yield = `{last_yield:.2f}%`.

---

## 2. Equity curves

```
{equity_chart}
```

```
{drawdown_chart}
```

```
{position_chart}
```

The strategy was **long for {long_days}/{n} days ({long_share*100:.1f}%)**
of the window and traded **{br.turnover_count}** times (round trips
counted as two changes).

---

## 3. Dividend index vs 10Y yield

```
{div_vs_yld}
```

```
{corr_chart}
```

A persistently *negative* rolling correlation is the textbook
"dividend = duration" regime — when bond yields fall, the dividend
index rallies. When the correlation drifts towards zero or flips
positive, the duration logic has broken down (often because of
crowded-trade unwind, equity-style rotation, or supply / regulation
shocks unrelated to rates).

---

## 4. Performance summary

{metrics_table}

The point of the rotation strategy is **not** to beat buy-and-hold in
total return — it is to keep most of the upside while sidestepping the
regime where all four factors turn against the dividend trade
simultaneously (which is exactly what 2025 H2 → 2026 H1 looks like in
this dataset).

---

## 5. How the score is built

```
score_t = z(yield_spread_t)        # 5% - 10Y, big spread = carry edge
        + z(momentum_60d_t)        # trend confirmation
        - z(realized_vol_20d_t)    # de-risk when volatility spikes
        - z(yield_change_60d_t)    # bullish only when yield is FALLING

position_t = 1 if score_t > 0 else 0     (next-day execution)
```

Each z-score is computed over a rolling 3-trading-year window so the
signal is stationary across regimes. There is no look-ahead: the
position used on day `t` only depends on data up to day `t-1`.

"""


def write_report(text: str, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
