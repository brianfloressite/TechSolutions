"""Patrón COMMAND — acciones de pedido encapsuladas como objetos (RF7).

Cada comando guarda todo lo necesario para ejecutar la solicitud (receptor +
parámetros), por lo que puede ejecutarse de inmediato, **encolarse** para más
tarde, registrarse en el historial y **deshacerse**.

* Comando abstracto: ``ComandoPedido``
* Comandos concretos: Crear, Procesar, AplicarDescuento, Cancelar, RestaurarMemento
* Receptor: ``PedidoService`` (lógica de negocio real)
* Invocador: ``InvocadorPedidos`` (invocador.py)

El *deshacer* se apoya en el patrón Memento: antes de ejecutar, el invocador
toma una instantánea del pedido; deshacer = restaurarla.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:  # pragma: no cover
    from app.services.pedido_service import PedidoService

COMANDOS: dict[str, type["ComandoPedido"]] = {}


def comando(cls):
    COMANDOS[cls.codigo] = cls
    return cls


class ComandoPedido(ABC):
    codigo: ClassVar[str] = ""
    requiere_respaldo: ClassVar[bool] = True     # ¿tomar memento antes de ejecutar?

    def __init__(self, receptor: "PedidoService", usuario_id: int | None = None,
                 pedido_id: int | None = None):
        self.receptor = receptor
        self.usuario_id = usuario_id
        self.pedido_id = pedido_id

    @abstractmethod
    def ejecutar(self):
        """Ejecuta la acción y devuelve el pedido afectado."""

    @abstractmethod
    def descripcion(self) -> str: ...

    @classmethod
    def deshacer(cls, receptor: "PedidoService", historial, caretaker):
        """Deshacer por defecto: restaurar el memento tomado antes de ejecutar."""
        memento = caretaker.obtener(historial.memento_id, historial.pedido_id)
        return receptor.restaurar(historial.pedido_id, memento)

    def to_dict(self) -> dict:
        return {"comando": self.codigo, "pedido_id": self.pedido_id,
                "descripcion": self.descripcion()}


@comando
class CrearPedidoComando(ComandoPedido):
    codigo = "CREAR"
    requiere_respaldo = False

    def __init__(self, receptor, usuario_id, cliente: str, items: list[dict],
                 cliente_contacto: str | None = None):
        super().__init__(receptor, usuario_id)
        self.cliente = cliente
        self.cliente_contacto = cliente_contacto
        self.items = items

    def ejecutar(self):
        pedido = self.receptor.crear(self.cliente, self.items, self.usuario_id,
                                     self.cliente_contacto)
        self.pedido_id = pedido.id
        return pedido

    def descripcion(self):
        unidades = sum(int(i.get("cantidad", 0)) for i in self.items)
        return f"Crear pedido para {self.cliente} ({unidades} unidades)"

    @classmethod
    def deshacer(cls, receptor, historial, caretaker):
        # Deshacer una creación = anular el pedido y devolver el stock.
        return receptor.cancelar(historial.pedido_id)


@comando
class ProcesarPedidoComando(ComandoPedido):
    codigo = "PROCESAR"

    def __init__(self, receptor, usuario_id, pedido_id: int, pasarela: str, datos_pago: dict):
        super().__init__(receptor, usuario_id, pedido_id)
        self.pasarela = pasarela
        self.datos_pago = datos_pago or {}

    def ejecutar(self):
        return self.receptor.procesar(self.pedido_id, self.pasarela, self.datos_pago)

    def descripcion(self):
        return f"Procesar pedido #{self.pedido_id} con {self.pasarela}"


@comando
class AplicarDescuentoComando(ComandoPedido):
    codigo = "DESCUENTO"

    def __init__(self, receptor, usuario_id, pedido_id: int, porcentaje: float):
        super().__init__(receptor, usuario_id, pedido_id)
        self.porcentaje = porcentaje

    def ejecutar(self):
        return self.receptor.aplicar_descuento(self.pedido_id, self.porcentaje)

    def descripcion(self):
        return f"Aplicar descuento de {self.porcentaje}% al pedido #{self.pedido_id}"


@comando
class CancelarPedidoComando(ComandoPedido):
    codigo = "CANCELAR"

    def ejecutar(self):
        return self.receptor.cancelar(self.pedido_id)

    def descripcion(self):
        return f"Cancelar pedido #{self.pedido_id}"


@comando
class RestaurarMementoComando(ComandoPedido):
    """RF8: revertir el pedido a un estado anterior. También es deshacible."""
    codigo = "RESTAURAR"

    def __init__(self, receptor, usuario_id, pedido_id: int, memento_id: int, caretaker):
        super().__init__(receptor, usuario_id, pedido_id)
        self.memento_id = memento_id
        self.caretaker = caretaker

    def ejecutar(self):
        memento = self.caretaker.obtener(self.memento_id, self.pedido_id)
        return self.receptor.restaurar(self.pedido_id, memento)

    def descripcion(self):
        return f"Restaurar pedido #{self.pedido_id} al punto #{self.memento_id}"
