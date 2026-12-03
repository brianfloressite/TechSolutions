from functools import wraps

from flask import current_app, g, request

from app.core.exceptions import AccesoDenegadoError


def token_actual() -> str | None:
    cabecera = request.headers.get("Authorization", "")
    if cabecera.lower().startswith("bearer "):
        return cabecera[7:].strip()
    return None


def requiere_login(fn):
    @wraps(fn)
    def envoltura(*args, **kwargs):
        contenedor = current_app.extensions["contenedor"]
        g.usuario = contenedor.auth_service().autenticar(token_actual())
        return fn(*args, **kwargs)
    return envoltura


def requiere_roles(*roles):
    def decorador(fn):
        @wraps(fn)
        @requiere_login
        def envoltura(*args, **kwargs):
            if not g.usuario.tiene_rol(*roles):
                raise AccesoDenegadoError(f"Esta acción requiere rol: {', '.join(roles)}.")
            return fn(*args, **kwargs)
        return envoltura
    return decorador


def cuerpo() -> dict:
    return request.get_json(silent=True) or {}
