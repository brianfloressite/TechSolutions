from flask import current_app

from app.extensions import db


class ControladorBase:
    """Controlador GRASP: recibe los eventos del sistema que llegan desde la UI
    (vía API) y los delega en servicios/patrones. No contiene lógica de negocio."""

    @property
    def c(self):
        return current_app.extensions["contenedor"]

    @staticmethod
    def _confirmar(fn):
        try:
            resultado = fn()
            db.session.commit()
            return resultado
        except Exception:
            db.session.rollback()
            raise
