import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app  # noqa: E402
from app.config import TestConfig  # noqa: E402
from app.extensions import db as _db  # noqa: E402


@pytest.fixture()
def app():
    aplicacion = create_app(TestConfig)
    with aplicacion.app_context():
        yield aplicacion
        _db.session.remove()
        _db.drop_all()
        _db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def contenedor(app):
    return app.extensions["contenedor"]


@pytest.fixture()
def auth(client):
    def _headers(username: str) -> dict:
        r = client.post("/api/auth/login", json={"username": username, "password": f"{username}123"})
        assert r.status_code == 200, r.json
        return {"Authorization": f"Bearer {r.json['token']}"}
    return _headers


class ProductoFalso:
    """Doble de prueba para patrones que no requieren BD."""
    _seq = 0

    def __init__(self, nombre="Prod", precio_base=100.0, stock=10, stock_minimo=5, demanda=50,
                 categoria="General", sku=None, activo=True, descripcion=""):
        ProductoFalso._seq += 1
        self.id = ProductoFalso._seq
        self.sku = sku or f"SKU-{self.id:03d}"
        self.nombre, self.precio_base, self.stock = nombre, precio_base, stock
        self.stock_minimo, self.demanda, self.categoria = stock_minimo, demanda, categoria
        self.activo, self.descripcion = activo, descripcion

    def stock_bajo(self):
        return self.stock < self.stock_minimo


@pytest.fixture()
def producto_falso():
    return ProductoFalso
