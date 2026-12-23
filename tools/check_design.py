"""Prüft, dass Aussehen nur in static/css/design.css festgelegt wird.

Aufruf: python3 tools/check_design.py   (Rückgabewert 1 bei Verstößen)
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "static/css/design.css"

COLOR = re.compile(
    r"#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b|\b(?:rgb|hsl)a?\(|\bcolors\.(?!HexColor\b)[a-z]+\b"
    r"|['\"](?:[0-9A-F]{6})['\"]", re.I)
NAMED_COLOR = re.compile(
    r"(?<![\w-])(?:black|white|red|green|blue|gr[ae]y|yellow|orange|purple|lime|aqua|magenta|silver)(?![\w-])", re.I)

# Diese Eigenschaften dürfen nur Variablen (oder neutrale Werte) enthalten.
DESIGN_PROPERTIES = re.compile(
    r"^(?:border(?!-(?:collapse|spacing)).*|box-shadow|filter|(?:-webkit-)?backdrop-filter|color|background(?:-color)?"
    r"|font(?:-family|-size|-weight)?|opacity|accent-color|stroke(?:-width)?|fill|gap|padding.*|outline)$")
NEUTRAL = {
    "none", "inherit", "transparent", "currentcolor", "0", "1", "auto", "solid",
}
# Abstände der Seitenaufteilung (Kopfbereich, Ränder) sind Layout, kein Design.
LAYOUT = re.compile(r"^padding")


def is_allowed(prop, value):
    value = value.replace("!important", "").strip()
    if "var(--" in value:
        # Neben Variablen keine festen Farben oder Pixelwerte
        return not re.search(r"\d(?:px)\b", re.sub(r"var\([^()]*\)", "", value)) or bool(LAYOUT.match(prop))
    if LAYOUT.match(prop) and re.fullmatch(r"[\d. rem]+", value):
        return True
    return all(part.lower() in NEUTRAL for part in value.split())


def check_css(path, text):
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group().count("\n"), text, flags=re.S)
    for match in re.finditer(r"([\w-]+)\s*:\s*([^;{}]+);", text):
        prop, value = match.group(1), match.group(2)
        line = text.count("\n", 0, match.start()) + 1
        if not prop.startswith("--") and DESIGN_PROPERTIES.match(prop) and not is_allowed(prop, value):
            yield line, match.group().strip()
        elif COLOR.search(value) or NAMED_COLOR.search(re.sub(r"var\([^()]*\)|url\([^()]*\)", "", value)):
            yield line, match.group().strip()


def check_code(path, text):
    for number, line in enumerate(text.splitlines(), 1):
        code = re.sub(r"&#?\w+;|href=\"#[^\"]*\"", "", line)
        if COLOR.search(code) or re.search(
            r"(?<!_)style=\"(?!--)|<style|\.style\.(?:\w*[cC]olor|border\w*|background\w*|boxShadow|opacity|font\w*)", code
        ):
            yield number, line.strip()


def main():
    files = [p for p in (ROOT / "static/css").glob("*.css") if p != DESIGN]
    code = [*ROOT.glob("static/script/*.js"), *ROOT.glob("templates/**/*.html"),
            *ROOT.glob("*.py"), *ROOT.glob("routes/*.py"), *ROOT.glob("utils/*.py")]
    problems = []
    for path in files:
        problems += [(path, *hit) for hit in check_css(path, path.read_text(encoding="utf-8"))]
    for path in code:
        problems += [(path, *hit) for hit in check_code(path, path.read_text(encoding="utf-8"))]

    design = re.sub(r"/\*.*?\*/", "", DESIGN.read_text(encoding="utf-8"), flags=re.S)
    defined = set(re.findall(r"(--[\w-]+)\s*:", design))
    sources = "\n".join(p.read_text(encoding="utf-8") for p in files + code)
    defined |= set(re.findall(r"(--[\w-]+)['\"]?\s*[:,]", sources))
    for name in sorted(set(re.findall(r"var\((--[\w-]+)", sources + design)) - defined):
        problems.append((DESIGN, 0, f"unbekannte Variable {name}"))

    for path, line, text in problems:
        print(f"{path.relative_to(ROOT)}:{line}: {text[:140]}")
    print(f"{len(problems)} Verstöße" if problems else "Design sauber: alle Werte kommen aus design.css")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
