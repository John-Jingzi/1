#!/usr/bin/env python3
"""Tiny convenience shim so `python run.py` works from the repo root."""

from dividend_rotation.main import run

if __name__ == "__main__":
    raise SystemExit(run())
