"""
Backtest engine and performance metrics — stdlib only.

Conventions
-----------
- All series are aligned by index (i.e. they share `dates`).
- Strategy returns are computed with a strict 1-day execution lag:
  the position decided at the close of day `t` is held during day `t+1`.
- Transaction cost is charged in basis points on the *change* in
  position size on the day the change happens (so flipping 0 -> 1
  costs `cost_bps` once).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional, Tuple

from .data import MarketData
from .stats import pct_change
from .strategy import StrategyOutput


Number = Optional[float]

TRADING_DAYS = 252


@dataclass
class BacktestResult:
    dates: List[date]
    strategy_equity: List[float]
    buyhold_div_equity: List[float]
    buyhold_broad_equity: List[float]
    strategy_returns: List[float]
    buyhold_div_returns: List[float]
    buyhold_broad_returns: List[float]
    position: List[int]
    turnover_count: int


@dataclass
class Metrics:
    cagr: float
    ann_vol: float
    sharpe: float
    max_drawdown: float
    calmar: float
    hit_rate_monthly: float
    total_return: float
    n_days: int


# -- Engine -------------------------------------------------------------------


def run_backtest(
    md: MarketData,
    sig: StrategyOutput,
    cost_bps: float = 5.0,
) -> BacktestResult:
    if len(md) != len(sig):
        raise ValueError("MarketData and StrategyOutput length mismatch")

    n = len(md)

    div_returns = pct_change(md.dividend_index)        # day t return on dividend
    broad_returns = pct_change(md.broad_index)         # day t return on broad

    # Strategy holds yesterday's position through today.
    held: List[int] = [0]                              # held position during day t
    for i in range(1, n):
        held.append(sig.position[i - 1])

    cost = cost_bps / 1e4
    strat_returns: List[float] = [0.0] * n
    turnover = 0

    for i in range(1, n):
        r_div = div_returns[i] or 0.0
        # Position change happens at the open of day i (we lag signal by 1 day),
        # so the cost is charged on day i if held[i] != held[i-1].
        change = abs(held[i] - held[i - 1])
        if change > 0:
            turnover += 1
        strat_returns[i] = held[i] * r_div - change * cost

    def equity_curve(returns: List[float]) -> List[float]:
        eq = [1.0]
        for r in returns[1:]:
            eq.append(eq[-1] * (1 + r))
        return eq

    bh_div_returns = [0.0 if r is None else r for r in div_returns]
    bh_broad_returns = [0.0 if r is None else r for r in broad_returns]

    return BacktestResult(
        dates=md.dates,
        strategy_equity=equity_curve(strat_returns),
        buyhold_div_equity=equity_curve(bh_div_returns),
        buyhold_broad_equity=equity_curve(bh_broad_returns),
        strategy_returns=strat_returns,
        buyhold_div_returns=bh_div_returns,
        buyhold_broad_returns=bh_broad_returns,
        position=held,
        turnover_count=turnover,
    )


# -- Metrics ------------------------------------------------------------------


def _max_drawdown(equity: List[float]) -> float:
    peak = equity[0]
    mdd = 0.0
    for x in equity:
        if x > peak:
            peak = x
        dd = x / peak - 1.0
        if dd < mdd:
            mdd = dd
    return mdd


def _monthly_returns(dates: List[date], returns: List[float]) -> List[float]:
    """Aggregate daily returns into calendar-month returns."""
    if not dates:
        return []
    monthly: List[float] = []
    cur_year, cur_month = dates[0].year, dates[0].month
    growth = 1.0
    for d, r in zip(dates, returns):
        if (d.year, d.month) != (cur_year, cur_month):
            monthly.append(growth - 1.0)
            growth = 1.0
            cur_year, cur_month = d.year, d.month
        growth *= 1 + r
    monthly.append(growth - 1.0)
    return monthly


def compute_metrics(
    dates: List[date], returns: List[float], equity: List[float]
) -> Metrics:
    n = len(returns)
    if n < 2:
        return Metrics(0, 0, 0, 0, 0, 0, 0, n)

    total_ret = equity[-1] / equity[0] - 1.0
    years = max((dates[-1] - dates[0]).days / 365.25, 1e-9)
    cagr = (equity[-1] / equity[0]) ** (1 / years) - 1.0

    mu = sum(returns) / n
    var = sum((r - mu) ** 2 for r in returns) / max(n - 1, 1)
    daily_vol = math.sqrt(var)
    ann_vol = daily_vol * math.sqrt(TRADING_DAYS)

    sharpe = (mu * TRADING_DAYS) / ann_vol if ann_vol > 0 else 0.0
    mdd = _max_drawdown(equity)
    calmar = cagr / abs(mdd) if mdd < 0 else 0.0

    monthly = _monthly_returns(dates, returns)
    hit = sum(1 for r in monthly if r > 0) / len(monthly) if monthly else 0.0

    return Metrics(
        cagr=cagr,
        ann_vol=ann_vol,
        sharpe=sharpe,
        max_drawdown=mdd,
        calmar=calmar,
        hit_rate_monthly=hit,
        total_return=total_ret,
        n_days=n,
    )


def all_metrics(br: BacktestResult) -> Dict[str, Metrics]:
    return {
        "strategy": compute_metrics(br.dates, br.strategy_returns, br.strategy_equity),
        "buyhold_dividend": compute_metrics(
            br.dates, br.buyhold_div_returns, br.buyhold_div_equity
        ),
        "buyhold_broad": compute_metrics(
            br.dates, br.buyhold_broad_returns, br.buyhold_broad_equity
        ),
    }


# -- IO -----------------------------------------------------------------------


def to_csv(br: BacktestResult, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(
            "date,position,strategy_return,strategy_equity,"
            "buyhold_div_return,buyhold_div_equity,"
            "buyhold_broad_return,buyhold_broad_equity\n"
        )
        for i, d in enumerate(br.dates):
            f.write(
                f"{d.isoformat()},"
                f"{br.position[i]},"
                f"{br.strategy_returns[i]:.6f},"
                f"{br.strategy_equity[i]:.6f},"
                f"{br.buyhold_div_returns[i]:.6f},"
                f"{br.buyhold_div_equity[i]:.6f},"
                f"{br.buyhold_broad_returns[i]:.6f},"
                f"{br.buyhold_broad_equity[i]:.6f}\n"
            )
