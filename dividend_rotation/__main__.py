"""Allow `python -m dividend_rotation` to work."""

from .main import run

if __name__ == "__main__":
    raise SystemExit(run())
