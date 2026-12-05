import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from app.core.exceptions import DomainError
from app.extensions import db

from .rutas import api

log = logging.getLogger("techsolutions.api")


def registrar_api(app):
    app.register_blueprint(api)

    @app.errorhandler(DomainError)
    def error_dominio(exc: DomainError):
        db.session.rollback()
        return jsonify(exc.to_dict()), exc.status_code

    @app.errorhandler(ValueError)
    def error_valor(exc):
        db.session.rollback()
        return jsonify({"error": "VALIDACION", "mensaje": str(exc)}), 400

    @app.errorhandler(HTTPException)
    def error_http(exc: HTTPException):
        return jsonify({"error": exc.name.upper().replace(" ", "_"),
                        "mensaje": exc.description}), exc.code

    @app.errorhandler(Exception)
    def error_inesperado(exc):
        db.session.rollback()
        log.exception("Error no controlado")
        return jsonify({"error": "ERROR_INTERNO", "mensaje": "Ocurrió un error inesperado."}), 500
