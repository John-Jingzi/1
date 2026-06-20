"""
Lightweight statistical helpers — all pure-stdlib, list-based.

We deliberately avoid numpy/pandas so this module runs in any Python
environment (including air-gapped sandboxes) without `pip install`.

All functions follow the same convention:
- Inputs are plain Python lists of floats.
- Outputs are plain Python lists of floats, same length as the input,
  with `None` used for positions where the rolling window is not yet
  full (instead of NaN).
"""

from __future__ import annotations

import math
from typing import List, Optional, Sequence


Number = Optional[float]


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs)


def stdev(xs: Sequence[float], ddof: int = 1) -> float:
    n = len(xs)
    if n - ddof <= 0:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - ddof))


def rolling_mean(xs: Sequence[float], window: int) -> List[Number]:
    out: List[Number] = []
    s = 0.0
    for i, x in enumerate(xs):
        s += x
        if i >= window:
            s -= xs[i - window]
        if i >= window - 1:
            out.append(s / window)
        else:
            out.append(None)
    return out


def rolling_std(xs: Sequence[float], window: int) -> List[Number]:
    """Rolling sample standard deviation (ddof=1)."""
    out: List[Number] = []
    for i in range(len(xs)):
        if i < window - 1:
            out.append(None)
            continue
        slice_ = xs[i - window + 1 : i + 1]
        out.append(stdev(slice_, ddof=1))
    return out


def rolling_change(xs: Sequence[float], window: int) -> List[Number]:
    """xs[i] - xs[i-window]. Useful for `delta_yield_60d`."""
    out: List[Number] = []
    for i, x in enumerate(xs):
        if i < window:
            out.append(None)
        else:
            out.append(x - xs[i - window])
    return out


def rolling_return(prices: Sequence[float], window: int) -> List[Number]:
    """Simple return over `window` periods."""
    out: List[Number] = []
    for i, p in enumerate(prices):
        if i < window or prices[i - window] == 0:
            out.append(None)
        else:
            out.append(p / prices[i - window] - 1.0)
    return out


def rolling_corr(
    a: Sequence[float], b: Sequence[float], window: int
) -> List[Number]:
    if len(a) != len(b):
        raise ValueError("Series must have equal length")
    out: List[Number] = []
    for i in range(len(a)):
        if i < window - 1:
            out.append(None)
            continue
        sa = a[i - window + 1 : i + 1]
        sb = b[i - window + 1 : i + 1]
        ma, mb = mean(sa), mean(sb)
        num = sum((sa[k] - ma) * (sb[k] - mb) for k in range(window))
        denom = math.sqrt(
            sum((sa[k] - ma) ** 2 for k in range(window))
            * sum((sb[k] - mb) ** 2 for k in range(window))
        )
        out.append(num / denom if denom > 0 else 0.0)
    return out


def zscore(xs: Sequence[Number]) -> List[Number]:
    """Cross-sectional z-score that ignores leading None values."""
    valid = [x for x in xs if x is not None]
    if len(valid) < 2:
        return [None] * len(xs)
    m = mean(valid)
    s = stdev(valid, ddof=1) or 1e-9
    return [None if x is None else (x - m) / s for x in xs]


def rolling_zscore(xs: Sequence[Number], window: int) -> List[Number]:
    """Rolling z-score: where each point is normalised by its own
    trailing window. Good for stationary signal construction."""
    out: List[Number] = []
    for i in range(len(xs)):
        if i < window - 1 or xs[i] is None:
            out.append(None)
            continue
        slice_ = [x for x in xs[i - window + 1 : i + 1] if x is not None]
        if len(slice_) < 2:
            out.append(None)
            continue
        m = mean(slice_)
        s = stdev(slice_, ddof=1) or 1e-9
        out.append((xs[i] - m) / s)
    return out


def pct_change(xs: Sequence[float]) -> List[Number]:
    out: List[Number] = [None]
    for i in range(1, len(xs)):
        prev = xs[i - 1]
        out.append((xs[i] - prev) / prev if prev != 0 else 0.0)
    return out
