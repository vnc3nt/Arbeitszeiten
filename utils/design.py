"""Liest die Design-Werte aus static/css/design.css, damit sie nur dort stehen."""

import re
from functools import lru_cache
from pathlib import Path

DESIGN_FILE = Path(__file__).resolve().parent.parent / "static" / "css" / "design.css"


@lru_cache
def _tokens(selector):
    css = re.sub(r"/\*.*?\*/", "", DESIGN_FILE.read_text(encoding="utf-8"), flags=re.S)
    block = css[css.index(selector):]
    block = block[:block.index("}")]
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", block))


def design_token(name, mode="dark"):
    """Wert der Variable --<name>; hell nur, wo html.light-mode vom Standard (:root) abweicht."""
    tokens = _tokens(":root")
    if mode == "light":
        tokens = {**tokens, **_tokens("html.light-mode")}
    return tokens[name].strip()
