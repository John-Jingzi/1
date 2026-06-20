"""
Data loaders.

Two backends:

1. `synthetic_dataset()` — default. Generates a deterministic, reproducible
   time series (~1600 trading days, 2020-01-02 to mid-2026) calibrated to
   roughly mimic the actual statistical properties of:
       - 中证红利 全收益指数  (CSI Dividend total return)
       - 沪深 300 全收益指数  (CSI 300 total return, used as broad-market proxy)
       - 10Y 中国国债到期收益率  (CN 10Y government bond yield, in %)

   The point is NOT to predict real prices; it is to give the strategy
   code something realistic to chew on so the analysis runs end-to-end
   in any sandbox without network access.

2. `akshare_dataset()` — optional. Pulls real series from AkShare.
   Requires `pip install akshare pandas` and outbound network access.
   Provided as a drop-in replacement; the rest of the pipeline does not
   care which backend produced the data.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import List, Tuple


# -- Public dataclass ---------------------------------------------------------


@dataclass
class MarketData:
    dates: List[date]
    dividend_index: List[float]      # 中证红利 全收益（合成或真实）
    broad_index: List[float]         # 沪深300 全收益（基准）
    yield_10y: List[float]           # 10Y 国债收益率，单位 %
    source: str = "synthetic"
    notes: List[str] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.dates)


# -- Synthetic backend --------------------------------------------------------


def _trading_days(start: date, end: date) -> List[date]:
    """Mon–Fri only, no holiday calendar (good enough for synthetic)."""
    days: List[date] = []
    d = start
    one = timedelta(days=1)
    while d <= end:
        if d.weekday() < 5:
            days.append(d)
        d += one
    return days


def _piecewise_linear(n: int, anchors: List[Tuple[float, float]]) -> List[float]:
    """anchors: list of (fraction_in_[0,1], value). Returns interpolated path."""
    anchors = sorted(anchors)
    out: List[float] = []
    for i in range(n):
        t = i / max(n - 1, 1)
        # find segment
        for j in range(len(anchors) - 1):
            t0, v0 = anchors[j]
            t1, v1 = anchors[j + 1]
            if t0 <= t <= t1:
                w = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
                out.append(v0 + w * (v1 - v0))
                break
        else:
            out.append(anchors[-1][1])
    return out


def synthetic_dataset(seed: int = 42) -> MarketData:
    """
    Calibrated synthetic generator.

    The story we are baking in matches the narrative in the README:

      1. 2020-2024: 10Y yield drifts down 3.1% -> ~2.0%.
         Dividend index outperforms broad market thanks to the
         "asset famine + 中特估" tailwind.
      2. Late 2024 - mid 2025: yield bottoms ~1.6%, dividend trade is
         crowded. Dividend keeps rising but volatility creeps up.
      3. Mid-2025 onward: yield reverses to ~2.0%, growth/AI rotation
         starts. Dividend gives back gains while broad market holds up.
      4. 2026 H1: dividend continues to drift down despite a still-soft
         broad market — the very phenomenon the user asked about.
    """
    rng = random.Random(seed)

    days = _trading_days(date(2020, 1, 2), date(2026, 6, 19))
    n = len(days)

    # 10Y CGB yield, in %.
    yield_path = _piecewise_linear(
        n,
        [
            (0.00, 3.10),  # 2020-01
            (0.20, 2.80),  # mid-2021
            (0.45, 2.65),  # mid-2022
            (0.65, 2.30),  # late 2023
            (0.78, 1.95),  # mid-2024
            (0.85, 1.65),  # late 2024 — bottom
            (0.92, 1.85),  # mid-2025 — reversal starts
            (1.00, 2.05),  # mid-2026
        ],
    )
    # Add daily noise (~3 bps stdev).
    yield_10y = [y + rng.gauss(0, 0.03) for y in yield_path]

    # Generate dividend & broad-market returns.
    div_returns: List[float] = []
    broad_returns: List[float] = []

    # Annualised baseline drifts (later modulated by regime).
    BASE_DIV_DRIFT = 0.10 / 252       # ~10% baseline carry (incl. dividends)
    BASE_BROAD_DRIFT = 0.05 / 252     # ~5% baseline

    # Daily vols (annualised ~16% / ~20%).
    SIGMA_DIV = 0.16 / math.sqrt(252)
    SIGMA_BROAD = 0.20 / math.sqrt(252)

    # Sensitivity: when 10Y yield FALLS by 1% over 60d, dividend gets
    # an extra annualised tailwind of ~12%.
    BETA_YIELD = -0.12 / 60.0  # per day per % delta-yield over 60d

    # Style rotation factor: latent process that hurts dividend and
    # mildly helps broad market when active. Activates around 2025-09.
    rotation_active_from = int(n * 0.86)  # ~late 2025

    for i in range(n):
        # 60-day yield change, signed (% units)
        if i >= 60:
            dy_60 = yield_10y[i] - yield_10y[i - 60]
        else:
            dy_60 = 0.0

        # Yield-driven excess return for dividend (negative beta to dy)
        yield_kick = BETA_YIELD * dy_60

        # Style rotation drag (active in the last ~13% of the sample)
        rotation_drag = 0.0
        rotation_lift = 0.0
        if i >= rotation_active_from:
            ramp = min(1.0, (i - rotation_active_from) / 60.0)
            rotation_drag = -0.18 / 252 * ramp     # -18% annualised at full strength
            rotation_lift = 0.04 / 252 * ramp      # +4% annualised to broad

        # Crowded-trade unwind: extra gap-down probability when the
        # rotation drag is on AND short-term momentum is positive.
        crowded_shock = 0.0
        if i >= rotation_active_from and rng.random() < 0.04:
            crowded_shock = -rng.uniform(0.005, 0.02)

        # Generate correlated noise: dividend & broad market share ~0.55 corr.
        z_common = rng.gauss(0, 1)
        z_div = 0.55 * z_common + math.sqrt(1 - 0.55 ** 2) * rng.gauss(0, 1)
        z_broad = 0.55 * z_common + math.sqrt(1 - 0.55 ** 2) * rng.gauss(0, 1)

        r_div = (
            BASE_DIV_DRIFT
            + yield_kick
            + rotation_drag
            + crowded_shock
            + SIGMA_DIV * z_div
        )
        r_broad = (
            BASE_BROAD_DRIFT
            + 0.3 * yield_kick      # broad market also benefits from low yield, but less
            + rotation_lift
            + SIGMA_BROAD * z_broad
        )
        div_returns.append(r_div)
        broad_returns.append(r_broad)

    dividend_index = [1000.0]
    broad_index = [4000.0]
    for r in div_returns[1:]:
        dividend_index.append(dividend_index[-1] * (1 + r))
    for r in broad_returns[1:]:
        broad_index.append(broad_index[-1] * (1 + r))

    return MarketData(
        dates=days,
        dividend_index=dividend_index,
        broad_index=broad_index,
        yield_10y=yield_10y,
        source="synthetic",
        notes=[
            "Synthetic data calibrated to the story of crowded dividend trade,",
            "yield-curve reversal, and growth/AI rotation. NOT real prices.",
        ],
    )


# -- AkShare backend (optional, network-only) --------------------------------


def akshare_dataset(
    start: str = "20200102", end: str = "20260619"
) -> MarketData:  # pragma: no cover - requires network
    """
    Real-data backend. Only works if AkShare is installed and outbound
    network is available. Raises a friendly error otherwise so the rest
    of the code can fall back to the synthetic dataset.
    """
    try:
        import akshare as ak  # type: ignore
        import pandas as pd   # type: ignore
    except ImportError as e:
        raise RuntimeError(
            "AkShare backend requires `pip install akshare pandas`. "
            "The default synthetic backend has no extra dependencies."
        ) from e

    # 中证红利全收益: code 000922 on 中证 (use index_zh_a_hist or appropriate)
    # 沪深300全收益: code H00300
    # 10Y CGB yield: macro_china_bond_public for govt bond curve
    div = ak.index_zh_a_hist(symbol="000922", period="daily",
                             start_date=start, end_date=end)
    broad = ak.index_zh_a_hist(symbol="000300", period="daily",
                               start_date=start, end_date=end)
    bond = ak.bond_zh_us_rate()  # CN/US daily yield curve frame
    bond = bond[(bond["日期"] >= pd.to_datetime(start))
                & (bond["日期"] <= pd.to_datetime(end))]

    df = (
        div[["日期", "收盘"]]
        .rename(columns={"收盘": "div"})
        .merge(broad[["日期", "收盘"]].rename(columns={"收盘": "broad"}),
               on="日期")
        .merge(bond[["日期", "中国国债收益率10年"]]
               .rename(columns={"中国国债收益率10年": "y10"}),
               on="日期")
        .dropna()
        .sort_values("日期")
        .reset_index(drop=True)
    )

    return MarketData(
        dates=[d.date() for d in df["日期"].tolist()],
        dividend_index=df["div"].astype(float).tolist(),
        broad_index=df["broad"].astype(float).tolist(),
        yield_10y=df["y10"].astype(float).tolist(),
        source="akshare",
        notes=["Real data via AkShare."],
    )


# -- IO helpers ---------------------------------------------------------------


def to_csv(md: MarketData, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write("date,dividend_index,broad_index,yield_10y\n")
        for i in range(len(md)):
            f.write(
                f"{md.dates[i].isoformat()},"
                f"{md.dividend_index[i]:.4f},"
                f"{md.broad_index[i]:.4f},"
                f"{md.yield_10y[i]:.4f}\n"
            )
