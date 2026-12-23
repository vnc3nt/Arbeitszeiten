"""Liest die Design-Werte aus static/css/design.css, damit sie nur dort stehen."""

import re
from functools import lru_cache
from pathlib import Path

DESIGN_FILE = Path(__file__).resolve().parent.parent / "static" / "css" / "design.css"


@lru_cache(maxsize=1)
def _tokens():
    css = re.sub(r"/\*.*?\*/", "", DESIGN_FILE.read_text(encoding="utf-8"), flags=re.S)
    root_block = css[css.index(":root"):css.index("}")]
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", root_block))


def design_token(name):
    """Wert der Variable --<name> aus dem Standard-Design (:root)."""
    return _tokens()[name].strip()
