"""Receptor de los comandos de pedido: contiene la lógica de negocio real."""
from app.core.exceptions import NoEncontradoError, ValidacionError
from app.models import Pago, Pedido, Producto
from app.patterns.memento.pedido_memento import PedidoMemento
from app.patterns.observer import GestorInventario

from .pago_service import PagoService
from .precio_service import PrecioService


class PedidoService:
    def __init__(self, session, inventario: GestorInventario, pagos: PagoService,
                 precios: PrecioService):
        self._session = session
        self._inventario = inventario
        self._pagos = pagos
        self._precios = precios

    # ---------------------------------------------------------------- lectura
    def obtener(self, pedido_id: int) -> Pedido:
        pedido = self._session.get(Pedido, pedido_id)
        if pedido is None:
            raise NoEncontradoError(f"Pedido #{pedido_id} no existe.")
        return pedido

    def listar(self, estado: str | None = None, limite: int = 200) -> list[Pedido]:
        q = self._session.query(Pedido)
        if estado:
            q = q.filter(Pedido.estado == estado)
        return q.order_by(Pedido.id.desc()).limit(limite).all()

    # ---------------------------------------------------------------- acciones
    def crear(self, cliente: str, items: list[dict], usuario_id: int | None,
              cliente_contacto: str | None = None) -> Pedido:
        if not cliente or not cliente.strip():
            raise ValidacionError("Ingrese el nombre del cliente.")
        cantidades: dict[int, int] = {}
        for it in items or []:
            try:
                pid, cant = int(it["producto_id"]), int(it["cantidad"])
            except (KeyError, TypeError, ValueError):
                raise ValidacionError("Cada ítem requiere producto_id y cantidad enteros.")
            if cant <= 0:
                raise ValidacionError("Las cantidades deben ser mayores a 0.")
            cantidades[pid] = cantidades.get(pid, 0) + cant
        if not cantidades:
            raise ValidacionError("El pedido debe tener al menos un producto.")

        estrategia = self._precios.estrategia_actual()            # Strategy
        pedido = Pedido(cliente=cliente.strip(), cliente_contacto=cliente_contacto,
                        usuario_id=usuario_id, estrategia_precio=estrategia.codigo)
        for pid, cant in cantidades.items():
            producto = self._session.get(Producto, pid)
            if producto is None or not producto.activo:
                raise NoEncontradoError(f"Producto #{pid} no existe o está inactivo.")
            self._inventario.ajustar_stock(producto, -cant, "Reserva por pedido")   # Observer
            pedido.agregar_item(producto, cant, estrategia.precio_unitario(producto))  # Creator
        self._session.add(pedido)
        self._session.flush()
        return pedido

    def procesar(self, pedido_id: int, pasarela: str, datos_pago: dict) -> Pedido:
        pedido = self.obtener(pedido_id)
        pedido.procesar()                                         # State valida la transición
        resultado = self._pagos.cobrar(pasarela, pedido.total,    # Adapter
                                       f"Pedido #{pedido.id} - TechSolutions", datos_pago)
        pedido.metodo_pago = pasarela
        pedido.pagos.append(Pago(pasarela=pasarela, monto=pedido.total,
                                 referencia=resultado.referencia, mensaje=resultado.mensaje))
        return pedido

    def aplicar_descuento(self, pedido_id: int, porcentaje) -> Pedido:
        pedido = self.obtener(pedido_id)
        try:
            porcentaje = float(porcentaje)
        except (TypeError, ValueError):
            raise ValidacionError("El descuento debe ser numérico.")
        pedido.aplicar_descuento(porcentaje)
        return pedido

    def cancelar(self, pedido_id: int) -> Pedido:
        pedido = self.obtener(pedido_id)
        estado_previo = pedido.estado
        reservas = pedido.unidades_reservadas()
        pedido.cancelar()
        self._reconciliar_stock(reservas, pedido.unidades_reservadas(), "Cancelación de pedido")
        if estado_previo == "PROCESADO":
            self._pagos.revertir_pagos(pedido)
        return pedido

    def restaurar(self, pedido_id: int, memento: PedidoMemento) -> Pedido:
        pedido = self.obtener(pedido_id)
        estado_previo = pedido.estado
        reservas_antes = pedido.unidades_reservadas()
        pedido.restaurar(memento)                                 # Memento
        self._session.flush()
        self._reconciliar_stock(reservas_antes, pedido.unidades_reservadas(),
                                "Restauración de pedido")
        if estado_previo == "PROCESADO" and pedido.estado != "PROCESADO":
            self._pagos.revertir_pagos(pedido)
        elif estado_previo != "PROCESADO" and pedido.estado == "PROCESADO":
            self._pagos.reactivar_ultimo_pago(pedido)
        return pedido

    # ---------------------------------------------------------------- apoyo
    def _reconciliar_stock(self, antes: dict[int, int], despues: dict[int, int], motivo: str):
        for pid in set(antes) | set(despues):
            diferencia = despues.get(pid, 0) - antes.get(pid, 0)   # + reservar, - devolver
            if diferencia:
                producto = self._session.get(Producto, pid)
                self._inventario.ajustar_stock(producto, -diferencia, motivo)
