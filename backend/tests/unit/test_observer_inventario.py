"""Patrón Observer: alertas de stock bajo."""
import pytest

from app.core.exceptions import StockInsuficienteError, ValidacionError
from app.patterns.observer import GestorInventario, ObservadorLog, ObservadorStock


class ObservadorEspia(ObservadorStock):
    def __init__(self):
        self.eventos = []

    def actualizar(self, evento):
        self.eventos.append(evento)


@pytest.fixture()
def gestor():
    g = GestorInventario()
    g.espia_gerente, g.espia_compras = ObservadorEspia(), ObservadorEspia()
    g.suscribir(g.espia_gerente)
    g.suscribir(g.espia_compras)
    return g


def test_notifica_a_todos_cuando_el_stock_cae_bajo_el_minimo(gestor, producto_falso):
    p = producto_falso(stock=6, stock_minimo=5)
    gestor.ajustar_stock(p, -1)          # 5: aún no está por debajo
    assert gestor.espia_gerente.eventos == []
    gestor.ajustar_stock(p, -2)          # 3 < 5
    for espia in (gestor.espia_gerente, gestor.espia_compras):
        assert len(espia.eventos) == 1
        assert espia.eventos[0].stock_actual == 3 and espia.eventos[0].tipo == "STOCK_BAJO"


def test_no_notifica_en_reposicion(gestor, producto_falso):
    p = producto_falso(stock=1, stock_minimo=5)
    gestor.ajustar_stock(p, +2)
    assert gestor.espia_gerente.eventos == []


def test_stock_minimo_configurable_por_producto(gestor, producto_falso):
    p = producto_falso(stock=8, stock_minimo=5)
    gestor.configurar_stock_minimo(p, 10)
    assert p.stock_minimo == 10 and len(gestor.espia_compras.eventos) == 1
    with pytest.raises(ValidacionError):
        gestor.configurar_stock_minimo(p, -1)


def test_stock_no_puede_ser_negativo(gestor, producto_falso):
    p = producto_falso(stock=2)
    with pytest.raises(StockInsuficienteError):
        gestor.ajustar_stock(p, -3)
    assert p.stock == 2


def test_desuscribir_reduce_acoplamiento(gestor, producto_falso):
    gestor.desuscribir(gestor.espia_gerente)
    log = ObservadorLog()
    gestor.suscribir(log)
    gestor.ajustar_stock(producto_falso(stock=5, stock_minimo=5), -1)
    assert gestor.espia_gerente.eventos == [] and len(log.eventos) == 1
    assert len(gestor.observadores) == 2


def test_no_duplica_suscripciones(gestor):
    gestor.suscribir(gestor.espia_gerente)
    assert len(gestor.observadores) == 2
