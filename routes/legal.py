from urllib.parse import urlparse
from flask import Blueprint, render_template, request, session, url_for
from utils.session_helpers import get_current_language
from login import _get_valid_token

legal_bp = Blueprint("legal", __name__)

LEGAL_PATHS = ("/impressum", "/datenschutz", "/dpa", "/agb")


def _back_url(fallback_url):
    """Seite, von der aus die Rechtstexte geöffnet wurden; Wechsel zwischen ihnen ändern sie nicht."""
    parsed = urlparse(request.referrer or "")
    if parsed.netloc == request.host and parsed.scheme in ("http", "https") and parsed.path not in LEGAL_PATHS:
        session["legal_back_url"] = request.referrer
    return session.get("legal_back_url") or fallback_url


def _legal_page(name, title_key):
    # Texte liegen unter templates/legal/<name>_<sprache>.html
    is_authenticated = _get_valid_token() is not None
    return render_template(
        "legal.html", title_key=title_key,
        document=f"legal/{name}_{get_current_language()}.html",
        back_url=_back_url(url_for("home.home" if is_authenticated else "auth.login")),
        is_authenticated=is_authenticated,
    )


@legal_bp.route("/impressum")
def impressum():
    return _legal_page("impressum", "menu.impressum")


@legal_bp.route("/dpa")  # frühere Adresse
@legal_bp.route("/datenschutz")
def datenschutz():
    return _legal_page("datenschutz", "menu.dpa")


@legal_bp.route("/agb")
def agb():
    return _legal_page("agb", "menu.agb")
