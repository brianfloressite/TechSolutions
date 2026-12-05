"""Registro de pasarelas (GRASP: Fabricación Pura + Variaciones Protegidas).

Cada adaptador se auto-registra con el decorador ``@registrar_pasarela``.
Agregar una pasarela nueva (p. ej. Mercado Pago) = crear un adaptador nuevo;
ninguna otra clase se modifica (principio Abierto/Cerrado).
"""
from __future__ import annotations

from typing import Callable, Type

from .procesador_pago import ProcesadorPago

_REGISTRO: dict[str, Callable[[dict], ProcesadorPago]] = {}


def registrar_pasarela(codigo: str):
    def decorador(cls: Type[ProcesadorPago]):
        cls.codigo = codigo
        _REGISTRO[codigo] = cls
        return cls
    return decorador


class RegistroPasarelas:
    def __init__(self, opciones: dict | None = None):
        self._opciones = opciones or {}

    @staticmethod
    def codigos() -> list[str]:
        return list(_REGISTRO.keys())

    @staticmethod
    def existe(codigo: str) -> bool:
        return codigo in _REGISTRO

    def crear(self, codigo: str) -> ProcesadorPago:
        try:
            fabrica = _REGISTRO[codigo]
        except KeyError as exc:
            raise KeyError(f"Pasarela no registrada: {codigo}") from exc
        return fabrica(self._opciones)

    def todas(self) -> list[ProcesadorPago]:
        return [self.crear(c) for c in _REGISTRO]
