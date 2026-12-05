"""Patrón STRATEGY — políticas de precios intercambiables (RF9, RF10).

``ContextoPrecios`` calcula precios sin saber qué estrategia usa. La estrategia
activa se construye desde la configuración del sistema mediante
``FabricaEstrategias``; cambiarla no requiere tocar el código cliente.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Protocol


class ProductoPrecio(Protocol):
    precio_base: float
    demanda: int


class EstrategiaPrecio(ABC):
    codigo: str = ""
    nombre: str = ""

    @abstractmethod
    def precio_unitario(self, producto: ProductoPrecio) -> float: ...

    def parametros(self) -> dict:
        return {}

    def describir(self) -> dict:
        return {"codigo": self.codigo, "nombre": self.nombre, "parametros": self.parametros()}


class PrecioEstandar(EstrategiaPrecio):
    codigo = "ESTANDAR"
    nombre = "Precio estándar"

    def precio_unitario(self, producto):
        return round(producto.precio_base, 2)


class PrecioDescuentoPorcentual(EstrategiaPrecio):
    codigo = "DESCUENTO"
    nombre = "Precio con descuento porcentual"

    def __init__(self, porcentaje: float = 10.0):
        if not 0 <= porcentaje < 100:
            raise ValueError("El porcentaje debe estar entre 0 y 99.")
        self.porcentaje = float(porcentaje)

    def precio_unitario(self, producto):
        return round(producto.precio_base * (1 - self.porcentaje / 100), 2)

    def parametros(self):
        return {"porcentaje": self.porcentaje}


class PrecioDinamico(EstrategiaPrecio):
    """Ajusta el precio por demanda del producto (0..100) y por temporada.

    factor_demanda = 1 + (demanda - 50) / 50 * sensibilidad
      demanda 50  -> sin ajuste; demanda 100 -> +sensibilidad; demanda 0 -> -sensibilidad
    precio = base * factor_demanda * factor_temporada
    """
    codigo = "DINAMICO"
    nombre = "Precio dinámico (demanda / temporada)"

    def __init__(self, factor_temporada: float = 1.0, sensibilidad: float = 0.20):
        if factor_temporada <= 0:
            raise ValueError("El factor de temporada debe ser positivo.")
        self.factor_temporada = float(factor_temporada)
        self.sensibilidad = float(sensibilidad)

    def precio_unitario(self, producto):
        demanda = max(0, min(100, producto.demanda))
        factor_demanda = 1 + (demanda - 50) / 50 * self.sensibilidad
        return round(producto.precio_base * factor_demanda * self.factor_temporada, 2)

    def parametros(self):
        return {"factor_temporada": self.factor_temporada, "sensibilidad": self.sensibilidad}


class FabricaEstrategias:
    """Construye la estrategia a partir de la configuración (clave/valor)."""

    _constructores = {
        PrecioEstandar.codigo: lambda cfg: PrecioEstandar(),
        PrecioDescuentoPorcentual.codigo: lambda cfg: PrecioDescuentoPorcentual(
            float(cfg.get("descuento_porcentaje", 10))),
        PrecioDinamico.codigo: lambda cfg: PrecioDinamico(
            float(cfg.get("factor_temporada", 1.0)), float(cfg.get("sensibilidad_demanda", 0.20))),
    }

    @classmethod
    def disponibles(cls) -> list[dict]:
        return [
            {"codigo": PrecioEstandar.codigo, "nombre": PrecioEstandar.nombre},
            {"codigo": PrecioDescuentoPorcentual.codigo, "nombre": PrecioDescuentoPorcentual.nombre},
            {"codigo": PrecioDinamico.codigo, "nombre": PrecioDinamico.nombre},
        ]

    @classmethod
    def existe(cls, codigo: str) -> bool:
        return codigo in cls._constructores

    @classmethod
    def crear(cls, codigo: str, config: dict | None = None) -> EstrategiaPrecio:
        if codigo not in cls._constructores:
            raise ValueError(f"Estrategia de precio desconocida: {codigo}")
        return cls._constructores[codigo](config or {})


class ContextoPrecios:
    def __init__(self, estrategia: EstrategiaPrecio):
        self._estrategia = estrategia

    @property
    def estrategia(self) -> EstrategiaPrecio:
        return self._estrategia

    def cambiar_estrategia(self, estrategia: EstrategiaPrecio) -> None:
        self._estrategia = estrategia

    def precio(self, producto: ProductoPrecio) -> float:
        return self._estrategia.precio_unitario(producto)

    def total_linea(self, producto: ProductoPrecio, cantidad: int) -> float:
        return round(self.precio(producto) * cantidad, 2)
