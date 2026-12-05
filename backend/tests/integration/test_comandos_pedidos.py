"""Command + Memento + State + Observer + Adapter trabajando juntos con BD."""
import pytest

from app.core.exceptions import (PagoError, PasarelaDeshabilitadaError, StockInsuficienteError,
                                 TransicionInvalidaError)
from app.extensions import db
from app.models import HistorialComando, Notificacion, PasarelaPago, Producto, Usuario
from app.patterns.command import (AplicarDescuentoComando, CancelarPedidoComando,
                                  CrearPedidoComando, ProcesarPedidoComando,
                                  RestaurarMementoComando)

YAPE_OK = {"celular": "987654321", "codigo_aprobacion": "123456"}


@pytest.fixture()
def ctx(contenedor):
    vendedor = db.session.query(Usuario).filter_by(username="vendedor").one()
    producto = db.session.query(Producto).filter_by(sku="LAP-003").one()   # stock 15, min 5
    return contenedor, vendedor.id, producto


def _crear(c, uid, producto, cantidad=2):
    return c.invocador.ejecutar(CrearPedidoComando(
        c.pedido_service(), uid, "Cliente Test", [{"producto_id": producto.id, "cantidad": cantidad}]))


def test_crear_reserva_stock_y_registra_historial(ctx):
    c, uid, prod = ctx
    pedido = _crear(c, uid, prod, 3)
    assert pedido.estado == "PENDIENTE" and prod.stock == 12
    h = db.session.query(HistorialComando).filter_by(pedido_id=pedido.id).all()
    assert [x.comando for x in h] == ["CREAR"]


def test_flujo_completo_y_deshacer(ctx):
    c, uid, prod = ctx
    pedido = _crear(c, uid, prod, 2)
    c.invocador.ejecutar(AplicarDescuentoComando(c.pedido_service(), uid, pedido.id, 10))
    c.invocador.ejecutar(ProcesarPedidoComando(c.pedido_service(), uid, pedido.id, "YAPE", YAPE_OK))
    assert pedido.estado == "PROCESADO" and pedido.pagos[0].estado == "APROBADO"

    c.invocador.deshacer_ultimo(pedido.id, c.pedido_service(), uid)    # deshace PROCESAR
    assert pedido.estado == "PENDIENTE" and pedido.descuento_pct == 10
    assert pedido.pagos[0].estado == "REVERTIDO"

    c.invocador.deshacer_ultimo(pedido.id, c.pedido_service(), uid)    # deshace DESCUENTO
    assert pedido.descuento_pct == 0

    c.invocador.deshacer_ultimo(pedido.id, c.pedido_service(), uid)    # deshace CREAR
    assert pedido.estado == "CANCELADO" and prod.stock == 15


def test_cancelar_devuelve_stock_y_reembolsa(ctx):
    c, uid, prod = ctx
    pedido = _crear(c, uid, prod, 4)
    c.invocador.ejecutar(ProcesarPedidoComando(c.pedido_service(), uid, pedido.id, "PLIN",
                                               {"celular": "912345678"}))
    c.invocador.ejecutar(CancelarPedidoComando(c.pedido_service(), uid, pedido.id))
    assert prod.stock == 15 and pedido.pagos[0].estado == "REVERTIDO"


def test_restaurar_memento_reaplica_reserva_de_stock(ctx):
    c, uid, prod = ctx
    pedido = _crear(c, uid, prod, 5)
    c.invocador.ejecutar(CancelarPedidoComando(c.pedido_service(), uid, pedido.id))
    assert prod.stock == 15
    punto = [m for m in c.caretaker().listar(pedido.id) if m["estado"] == "PENDIENTE"][0]
    c.invocador.ejecutar(RestaurarMementoComando(c.pedido_service(), uid, pedido.id,
                                                 punto["id"], c.caretaker()))
    assert pedido.estado == "PENDIENTE" and prod.stock == 10


def test_transicion_invalida_no_deja_rastro(ctx):
    c, uid, prod = ctx
    pedido = _crear(c, uid, prod)
    c.invocador.ejecutar(CancelarPedidoComando(c.pedido_service(), uid, pedido.id))
    total_mementos = len(c.caretaker().listar(pedido.id))
    with pytest.raises(TransicionInvalidaError):
        c.invocador.ejecutar(AplicarDescuentoComando(c.pedido_service(), uid, pedido.id, 5))
    assert len(c.caretaker().listar(pedido.id)) == total_mementos     # rollback


def test_pago_rechazado_mantiene_pedido_pendiente(ctx):
    c, uid, prod = ctx
    pedido = _crear(c, uid, prod)
    with pytest.raises(PagoError):
        c.invocador.ejecutar(ProcesarPedidoComando(c.pedido_service(), uid, pedido.id, "YAPE",
                                                   {"celular": "111", "codigo_aprobacion": "1"}))
    db.session.refresh(pedido)
    assert pedido.estado == "PENDIENTE" and pedido.pagos == []


def test_pasarela_deshabilitada(ctx):
    c, uid, prod = ctx
    db.session.query(PasarelaPago).filter_by(codigo="PAYPAL").one().habilitada = False
    db.session.commit()
    pedido = _crear(c, uid, prod)
    with pytest.raises(PasarelaDeshabilitadaError):
        c.invocador.ejecutar(ProcesarPedidoComando(c.pedido_service(), uid, pedido.id, "PAYPAL",
                                                   {"email": "a@b.pe"}))


def test_stock_insuficiente(ctx):
    c, uid, prod = ctx
    with pytest.raises(StockInsuficienteError):
        _crear(c, uid, prod, 999)
    db.session.refresh(prod)
    assert prod.stock == 15


def test_observer_notifica_a_gerente_y_compras(ctx):
    c, uid, prod = ctx
    _crear(c, uid, prod, 11)                                        # 15 -> 4 < 5
    notifs = db.session.query(Notificacion).filter_by(producto_id=prod.id).all()
    roles = sorted(db.session.get(Usuario, n.usuario_id).rol_nombre for n in notifs)
    assert roles == ["COMPRAS", "GERENTE"]


def test_cola_de_comandos(ctx):
    c, uid, prod = ctx
    srv = c.pedido_service
    c.invocador.encolar(CrearPedidoComando(srv(), uid, "Cola 1", [{"producto_id": prod.id, "cantidad": 1}]))
    c.invocador.encolar(CrearPedidoComando(srv(), uid, "Cola 2", [{"producto_id": prod.id, "cantidad": 999}]))
    assert len(c.invocador.pendientes()) == 2
    resultados = c.invocador.ejecutar_cola()
    assert [r["ok"] for r in resultados] == [True, False]
    assert c.invocador.pendientes() == [] and prod.stock == 14


def test_precio_se_calcula_con_la_estrategia_activa(ctx):
    c, uid, prod = ctx
    c.precio_service().cambiar_estrategia("DESCUENTO", {"descuento_porcentaje": 20})
    db.session.commit()
    pedido = _crear(c, uid, prod, 1)
    assert pedido.items[0].precio_unitario == round(prod.precio_base * 0.8, 2)
    assert pedido.estrategia_precio == "DESCUENTO"
