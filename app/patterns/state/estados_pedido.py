"""Patrón STATE — ciclo de vida del pedido.

El pedido (contexto) delega cada operación en su objeto estado. El comportamiento
del pedido cambia cuando cambia su estado interno, sin cadenas if/elif:

    PENDIENTE --procesar--> PROCESADO --cancelar--> CANCELADO
        \\--------------------cancelar-----------------/

Agregar un estado nuevo (p. ej. ENVIADO) solo requiere una subclase y registrarla
en ESTADOS (GRASP: Polimorfismo y Variaciones Protegidas).
"""
from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING

from app.core.exceptions import TransicionInvalidaError, ValidacionError

if TYPE_CHECKING:  # pragma: no cover
    from app.models.pedido import Pedido

DESCUENTO_MAXIMO = 90.0


class EstadoPedido(ABC):
    nombre: str = ""
    acciones: tuple[str, ...] = ()

    def _rechazar(self, accion: str):
        raise TransicionInvalidaError(
            f"No se puede {accion} un pedido en estado {self.nombre}."
        )

    def aplicar_descuento(self, pedido: "Pedido", porcentaje: float) -> None:
        self._rechazar("aplicar descuento a")

    def procesar(self, pedido: "Pedido") -> None:
        self._rechazar("procesar")

    def cancelar(self, pedido: "Pedido") -> None:
        self._rechazar("cancelar")

    def reserva_stock(self) -> bool:
        """Indica si en este estado el pedido mantiene unidades reservadas."""
        return True

    def permite(self, accion: str) -> bool:
        return accion in self.acciones


class EstadoPendiente(EstadoPedido):
    nombre = "PENDIENTE"
    acciones = ("aplicar_descuento", "procesar", "cancelar")

    def aplicar_descuento(self, pedido, porcentaje):
        if porcentaje is None or not 0 < float(porcentaje) <= DESCUENTO_MAXIMO:
            raise ValidacionError(
                f"El descuento debe ser mayor a 0 y menor o igual a {DESCUENTO_MAXIMO:.0f}%."
            )
        pedido.descuento_pct = round(float(porcentaje), 2)

    def procesar(self, pedido):
        if not pedido.items:
            raise ValidacionError("El pedido no tiene productos.")
        pedido.cambiar_estado(ESTADOS["PROCESADO"])

    def cancelar(self, pedido):
        pedido.cambiar_estado(ESTADOS["CANCELADO"])


class EstadoProcesado(EstadoPedido):
    nombre = "PROCESADO"
    acciones = ("cancelar",)

    def cancelar(self, pedido):
        pedido.cambiar_estado(ESTADOS["CANCELADO"])


class EstadoCancelado(EstadoPedido):
    nombre = "CANCELADO"
    acciones = ()

    def reserva_stock(self) -> bool:
        return False


ESTADOS: dict[str, EstadoPedido] = {
    e.nombre: e for e in (EstadoPendiente(), EstadoProcesado(), EstadoCancelado())
}
