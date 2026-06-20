"""
A simple, transparent 4-factor rotation strategy for the dividend index.

Idea
----
The narrative the user asked about ("why is the dividend trade falling
when the broad market is also weak?") boils down to four observable
signals.  We turn each into a rolling z-score and sum them:

   score_t  =  z(yield_spread_t)              # carry
              + z(momentum_60d_t)             # trend
              - z(realized_vol_20d_t)         # risk-off penalty
              - z(yield_change_60d_t)         # rate-direction tailwind

  position_t = 1 if score_t > threshold else 0      (long-only timing)

Every component is stationary by construction (rolling z-score over a
3-year window), so the threshold can be a fixed number (default 0.0).

The strategy does NOT cheat with future information: at any time `t`
we only use data up to and including day `t`, then trade at the close
of `t+1` (one-day execution lag enforced inside the backtest).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .data import MarketData
from .stats import (
    pct_change,
    rolling_change,
    rolling_return,
    rolling_std,
    rolling_zscore,
)


Number = Optional[float]


@dataclass
class StrategyParams:
    # Assumed structural dividend yield of the index, in %.
    # The CSI Dividend Index has historically yielded 4-6%; we use 5%
    # as a constant. The strategy only depends on the *spread*'s
    # z-score, so the absolute level mostly cancels out.
    assumed_dividend_yield: float = 5.0

    momentum_window: int = 60       # ~3 months
    vol_window: int = 20            # ~1 month
    yield_change_window: int = 60   # ~3 months

    # Rolling lookback used to z-score each factor.
    zscore_window: int = 252 * 3    # 3 trading years

    # Score threshold for going long.
    score_threshold: float = 0.0


@dataclass
class StrategyOutput:
    dates: list
    yield_spread: List[Number]
    momentum: List[Number]
    realized_vol: List[Number]
    yield_change: List[Number]

    z_spread: List[Number]
    z_momentum: List[Number]
    z_vol: List[Number]
    z_yield_change: List[Number]

    score: List[Number] = field(default_factory=list)
    position: List[int] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.dates)


def build_signals(md: MarketData, p: StrategyParams = StrategyParams()) -> StrategyOutput:
    n = len(md)

    # --- raw factor levels ---------------------------------------------------
    yield_spread = [
        p.assumed_dividend_yield - md.yield_10y[i] for i in range(n)
    ]

    momentum = rolling_return(md.dividend_index, p.momentum_window)

    div_returns = pct_change(md.dividend_index)
    # Replace leading None with 0.0 so rolling_std has a numeric series.
    div_returns_clean = [0.0 if r is None else r for r in div_returns]
    realized_vol = rolling_std(div_returns_clean, p.vol_window)

    yield_change = rolling_change(md.yield_10y, p.yield_change_window)

    # --- z-scored factors (rolling, no look-ahead) ---------------------------
    z_spread = rolling_zscore(yield_spread, p.zscore_window)
    z_momentum = rolling_zscore(momentum, p.zscore_window)
    z_vol = rolling_zscore(realized_vol, p.zscore_window)
    z_yield_change = rolling_zscore(yield_change, p.zscore_window)

    # --- composite score & long-only position --------------------------------
    score: List[Number] = []
    position: List[int] = []
    for i in range(n):
        components = (z_spread[i], z_momentum[i], z_vol[i], z_yield_change[i])
        if any(c is None for c in components):
            score.append(None)
            position.append(0)
            continue
        s = (
            z_spread[i]
            + z_momentum[i]
            - z_vol[i]
            - z_yield_change[i]
        )
        score.append(s)
        position.append(1 if s > p.score_threshold else 0)

    return StrategyOutput(
        dates=md.dates,
        yield_spread=yield_spread,
        momentum=momentum,
        realized_vol=realized_vol,
        yield_change=yield_change,
        z_spread=z_spread,
        z_momentum=z_momentum,
        z_vol=z_vol,
        z_yield_change=z_yield_change,
        score=score,
        position=position,
    )


def to_csv(s: StrategyOutput, path: str) -> None:
    def fmt(x: Number) -> str:
        return "" if x is None else f"{x:.6f}"

    with open(path, "w", encoding="utf-8") as f:
        f.write(
            "date,yield_spread,momentum,realized_vol,yield_change,"
            "z_spread,z_momentum,z_vol,z_yield_change,score,position\n"
        )
        for i in range(len(s)):
            f.write(
                f"{s.dates[i].isoformat()},"
                f"{fmt(s.yield_spread[i])},"
                f"{fmt(s.momentum[i])},"
                f"{fmt(s.realized_vol[i])},"
                f"{fmt(s.yield_change[i])},"
                f"{fmt(s.z_spread[i])},"
                f"{fmt(s.z_momentum[i])},"
                f"{fmt(s.z_vol[i])},"
                f"{fmt(s.z_yield_change[i])},"
                f"{fmt(s.score[i])},"
                f"{s.position[i]}\n"
            )
