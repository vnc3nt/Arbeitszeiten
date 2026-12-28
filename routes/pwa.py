from flask import Blueprint, jsonify, url_for

from utils.design import design_token

pwa_bp = Blueprint('pwa', __name__)


def _icon(name, purpose):
    return {
        "src": url_for('static', filename=f'img/appicons/{name}.png'),
        "type": "image/png",
        "sizes": "512x512",
        "purpose": purpose,
    }


@pwa_bp.route('/manifest.webmanifest')
@pwa_bp.route('/manifest-<any(light, dark):mode>.webmanifest')
def manifest(mode='dark'):
    response = jsonify(
        name="Arbeitszeiten",
        icons=[_icon(mode, "any"), _icon(f"{mode}-maskable", "maskable")],
        id="/home",
        start_url="/home",
        display="standalone",
        background_color=design_token('page', mode),
        theme_color=design_token('page', mode),
    )
    response.mimetype = 'application/manifest+json'
    return response
