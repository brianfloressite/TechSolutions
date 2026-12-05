"""Patrones State y Memento sobre el modelo Pedido (sin persistir)."""
import pytest

from app.core.exceptions import TransicionInvalidaError, ValidacionError
from app.models import DetallePedido, Pedido
from app.patterns.memento.pedido_memento import PedidoMemento
from app.patterns.state.estados_pedido import ESTADOS


def _pedido(app):
    p = Pedido(id=1, cliente="Cliente", estado="PENDIENTE", descuento_pct=0.0)
    p.items.append(DetallePedido(producto_id=10, cantidad=2, precio_unitario=50.0))
    p.items.append(DetallePedido(producto_id=11, cantidad=1, precio_unitario=100.0))
    return p


def test_totales_experto_en_informacion(app):
    p = _pedido(app)
    p.aplicar_descuento(10)
    assert (p.subtotal, p.monto_descuento, p.total) == (200.0, 20.0, 180.0)


def test_pendiente_permite_todo(app):
    p = _pedido(app)
    p.aplicar_descuento(5)
    p.procesar()
    assert p.estado == "PROCESADO" and p.estado_obj is ESTADOS["PROCESADO"]


def test_procesado_cambia_su_comportamiento(app):
    p = _pedido(app)
    p.procesar()
    with pytest.raises(TransicionInvalidaError):
        p.aplicar_descuento(10)
    with pytest.raises(TransicionInvalidaError):
        p.procesar()
    p.cancelar()
    assert p.estado == "CANCELADO"


def test_cancelado_es_final_y_libera_stock(app):
    p = _pedido(app)
    assert p.unidades_reservadas() == {10: 2, 11: 1}
    p.cancelar()
    assert p.unidades_reservadas() == {}
    for accion in (p.procesar, p.cancelar, lambda: p.aplicar_descuento(1)):
        with pytest.raises(TransicionInvalidaError):
            accion()


@pytest.mark.parametrize("pct", [0, -5, 95, None])
def test_descuento_invalido(app, pct):
    with pytest.raises(ValidacionError):
        _pedido(app).aplicar_descuento(pct)


def test_memento_es_inmutable_y_serializable(app):
    m = _pedido(app).crear_memento()
    with pytest.raises(Exception):
        m.estado = "X"
    copia = PedidoMemento.from_json(m.to_json())
    assert copia == m and copia.resumen()["total"] == 200.0


def test_restaurar_vuelve_al_estado_anterior(app):
    p = _pedido(app)
    m = p.crear_memento()
    p.aplicar_descuento(20)
    p.procesar()
    p.restaurar(m)
    assert (p.estado, p.descuento_pct, p.total) == ("PENDIENTE", 0.0, 200.0)


def test_memento_de_otro_pedido_es_rechazado(app):
    p = _pedido(app)
    otro = PedidoMemento(pedido_id=999, estado="PENDIENTE", descuento_pct=0, metodo_pago=None, items=())
    with pytest.raises(ValueError):
        p.restaurar(otro)
