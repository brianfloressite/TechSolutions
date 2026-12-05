"""Patrón ADAPTER — interfaz objetivo (Target) común a todas las pasarelas (RF1).

El código cliente (PagoService) solo conoce ``ProcesadorPago``: siempre envía el
monto en soles (float) y un dict con los datos del pagador, y siempre recibe un
``ResultadoPago``. No sabe nada de USD, céntimos o JSON.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CampoPago:
    nombre: str
    etiqueta: str
    tipo: str = "text"
    ejemplo: str = ""


@dataclass
class ResultadoPago:
    exitoso: bool
    pasarela: str
    monto: float
    referencia: str | None = None
    mensaje: str = ""
    extra: dict = field(default_factory=dict)


class ProcesadorPago(ABC):
    codigo: str = ""
    nombre: str = ""
    campos: tuple[CampoPago, ...] = ()

    def __init__(self, opciones: dict | None = None):
        self._opciones = opciones or {}

    @abstractmethod
    def cobrar(self, monto_soles: float, concepto: str, datos: dict) -> ResultadoPago:
        """Cobra ``monto_soles`` usando los ``datos`` del pagador."""

    @abstractmethod
    def reembolsar(self, referencia: str, monto_soles: float) -> bool:
        """Revierte un cobro previo."""

    def descripcion(self) -> dict:
        return {"codigo": self.codigo, "nombre": self.nombre,
                "campos": [c.__dict__ for c in self.campos]}
