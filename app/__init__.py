"""Fábrica de la aplicación Flask (backend + entrega del frontend)."""
import logging
import os

from flask import Flask, send_from_directory
from flask_cors import CORS

from .config import Config
from .extensions import db


def create_app(config_class=Config, seed: bool | None = None) -> Flask:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_class)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    db.init_app(app)

    from . import models  # noqa: F401  (registra tablas)
    from .container import Contenedor
    app.extensions["contenedor"] = Contenedor(app.config)

    from .api import registrar_api
    registrar_api(app)

    frontend = app.config["FRONTEND_DIR"]

    @app.get("/")
    def index():
        return send_from_directory(frontend, "index.html")

    @app.get("/<path:ruta>")
    def estaticos(ruta):
        if ruta.startswith("api/"):
            from flask import abort
            abort(404)
        if os.path.isfile(os.path.join(frontend, ruta)):
            return send_from_directory(frontend, ruta)
        return send_from_directory(frontend, "index.html")

    with app.app_context():
        db.create_all()
        if app.config["SEED_ON_START"] if seed is None else seed:
            from .seed import poblar
            poblar(app)
    return app
