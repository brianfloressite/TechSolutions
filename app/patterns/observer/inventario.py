"""Patrón OBSERVER — alertas automáticas de stock bajo (RF5, RF6).

* Sujeto:      ``GestorInventario`` (único punto que modifica el stock).
* Observadores: cualquier ``ObservadorStock``; el sujeto solo conoce la
  interfaz, no a las clases concretas (bajo acoplamiento, dependencia 1..N).

Las notificaciones a Gerente y Compras las implementa ``NotificadorPorRol``
(app/services/notificadores.py); se pueden suscribir otros (correo, Slack,
log...) sin modificar el gestor.
"""
from __future__ import annotations

import logging
from collections import deque
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.core.exceptions import StockInsuficienteError, ValidacionError

log = logging.getLogger("techsolutions.inventario")


@dataclass(frozen=True)
class EventoStock:
    tipo: str                 # STOCK_BAJO
    producto_id: int
    sku: str
    nombre: str
    stock_actual: int
    stock_minimo: int
    motivo: str = ""

    @property
    def mensaje(self) -> str:
        return (f"Stock bajo: {self.nombre} ({self.sku}) tiene {self.stock_actual} "
                f"unidades; mínimo configurado {self.stock_minimo}. Reponer inventario.")


class ObservadorStock(ABC):
    @abstractmethod
    def actualizar(self, evento: EventoStock) -> None: ...


class SujetoStock:
    def __init__(self):
        self._observadores: list[ObservadorStock] = []

    def suscribir(self, observador: ObservadorStock) -> None:
        if observador not in self._observadores:
            self._observadores.append(observador)

    def desuscribir(self, observador: ObservadorStock) -> None:
        if observador in self._observadores:
            self._observadores.remove(observador)

    @property
    def observadores(self) -> tuple[ObservadorStock, ...]:
        return tuple(self._observadores)

    def notificar(self, evento: EventoStock) -> None:
        for obs in list(self._observadores):
            obs.actualizar(evento)


class GestorInventario(SujetoStock):
    """Modifica stock y avisa a los observadores cuando cae por debajo del mínimo."""

    def ajustar_stock(self, producto, delta: int, motivo: str = "") -> None:
        nuevo = producto.stock + int(delta)
        if nuevo < 0:
            raise StockInsuficienteError(
                f"Stock insuficiente para {producto.nombre}: disponible {producto.stock}, "
                f"requerido {-int(delta)}.")
        producto.stock = nuevo
        if delta < 0 and producto.stock_bajo():
            self._emitir(producto, motivo)

    def configurar_stock_minimo(self, producto, minimo: int) -> None:
        if minimo is None or int(minimo) < 0:
            raise ValidacionError("El stock mínimo debe ser un entero mayor o igual a 0.")
        estaba_bajo = producto.stock_bajo()
        producto.stock_minimo = int(minimo)
        if producto.stock_bajo() and not estaba_bajo:
            self._emitir(producto, "Cambio de stock mínimo")

    def _emitir(self, producto, motivo: str) -> None:
        evento = EventoStock("STOCK_BAJO", producto.id, producto.sku, producto.nombre,
                             producto.stock, producto.stock_minimo, motivo)
        log.info("Evento %s: %s", evento.tipo, evento.mensaje)
        self.notificar(evento)


class ObservadorLog(ObservadorStock):
    """Observador simple que deja traza en el log (útil para auditoría)."""

    def __init__(self):
        self.eventos: deque[EventoStock] = deque(maxlen=200)

    def actualizar(self, evento):
        self.eventos.append(evento)
        log.warning("[ALERTA INVENTARIO] %s", evento.mensaje)
