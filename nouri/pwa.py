from flask import Blueprint, current_app, send_from_directory

bp = Blueprint("pwa", __name__)


@bp.get("/sw.js")
def worker():
    return send_from_directory(current_app.static_folder, "sw.js", mimetype="text/javascript")
