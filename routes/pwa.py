from flask import Blueprint, jsonify, url_for

from utils.design import design_token

pwa_bp = Blueprint('pwa', __name__)


@pwa_bp.route('/manifest.webmanifest')
def manifest():
    icon = {
        "src": url_for('static', filename='img/appicons/512x512.png'),
        "type": "image/png",
        "sizes": "512x512",
    }
    response = jsonify(
        name="Arbeitszeiten",
        icons=[icon, {**icon, "purpose": "maskable"}],
        start_url="/home",
        display="standalone",
        background_color=design_token('page'),
        theme_color=design_token('page'),
    )
    response.mimetype = 'application/manifest+json'
    return response
