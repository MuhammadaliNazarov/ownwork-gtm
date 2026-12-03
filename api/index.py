"""Vercel entry point: every request is rewritten here (see vercel.json)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cloud.handler import CloudHandler  # noqa: E402


class handler(CloudHandler):
    pass
