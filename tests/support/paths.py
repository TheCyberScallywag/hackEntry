"""Where the repository is, so a test can move without its paths changing."""

from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
