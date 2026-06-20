"""
Command-line driver. Wires `data -> strategy -> backtest -> report`
and writes outputs into `outputs/`.

Usage:
    python -m dividend_rotation
    python -m dividend_rotation --source synthetic --seed 42 --out outputs
    python -m dividend_rotation --source akshare         # needs network
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Tuple

from . import backtest as bt
from . import data as data_mod
from . import report as report_mod
from . import strategy as strat_mod


def parse_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="dividend_rotation",
        description=(
            "Run the 红利股 vs 10Y 国债 rotation analysis end-to-end. "
            "Default backend is a deterministic synthetic dataset that "
            "needs no network access."
        ),
    )
    p.add_argument(
        "--source",
        choices=["synthetic", "akshare"],
        default="synthetic",
        help="Data backend (default: synthetic).",
    )
    p.add_argument(
        "--seed",
        type=int,
        default=42,
        help="RNG seed for the synthetic backend (default: 42).",
    )
    p.add_argument(
        "--out",
        default="outputs",
        help="Output directory for CSVs and report.md (default: outputs).",
    )
    p.add_argument(
        "--cost-bps",
        type=float,
        default=5.0,
        help="One-way transaction cost in basis points (default: 5).",
    )
    p.add_argument(
        "--threshold",
        type=float,
        default=0.0,
        help="Score threshold for going long (default: 0.0).",
    )
    return p.parse_args(argv)


def run(argv=None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])

    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)

    # -- 1. Load data
    if args.source == "synthetic":
        md = data_mod.synthetic_dataset(seed=args.seed)
    else:
        md = data_mod.akshare_dataset()
    data_mod.to_csv(md, os.path.join(out_dir, "prices.csv"))

    # -- 2. Build signals
    params = strat_mod.StrategyParams(score_threshold=args.threshold)
    sig = strat_mod.build_signals(md, params)
    strat_mod.to_csv(sig, os.path.join(out_dir, "signals.csv"))

    # -- 3. Backtest
    br = bt.run_backtest(md, sig, cost_bps=args.cost_bps)
    bt.to_csv(br, os.path.join(out_dir, "equity.csv"))
    metrics = bt.all_metrics(br)

    # -- 4. Report
    md_text = report_mod.build_report(md, sig, br, metrics)
    report_path = os.path.join(out_dir, "report.md")
    report_mod.write_report(md_text, report_path)

    # -- 5. Console summary
    print(f"Source              : {md.source}")
    print(f"Window              : {md.dates[0]} -> {md.dates[-1]} "
          f"({len(md)} trading days)")
    print(f"Strategy CAGR       : {metrics['strategy'].cagr * 100:+.2f}%")
    print(f"Strategy Sharpe     : {metrics['strategy'].sharpe:.2f}")
    print(f"Strategy Max DD     : {metrics['strategy'].max_drawdown * 100:+.2f}%")
    print(f"BuyHold dividend CAGR: "
          f"{metrics['buyhold_dividend'].cagr * 100:+.2f}%, "
          f"Max DD {metrics['buyhold_dividend'].max_drawdown * 100:+.2f}%")
    print(f"BuyHold broad CAGR  : "
          f"{metrics['buyhold_broad'].cagr * 100:+.2f}%, "
          f"Max DD {metrics['buyhold_broad'].max_drawdown * 100:+.2f}%")
    print(f"Final position      : {br.position[-1]} "
          f"(score={sig.score[-1]:.2f})" if sig.score[-1] is not None
          else f"Final position      : {br.position[-1]}")
    print(f"Turnover (changes)  : {br.turnover_count}")
    print(f"Outputs written to  : {os.path.abspath(out_dir)}")
    print(f"  - prices.csv, signals.csv, equity.csv, report.md")
    return 0


if __name__ == "__main__":
    sys.exit(run())
