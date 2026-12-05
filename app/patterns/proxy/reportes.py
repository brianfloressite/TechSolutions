"""Patrón PROXY — acceso protegido a reportes financieros (RF3, RF4).

``ProxyReportes`` implementa la misma interfaz que el servicio real y lo
sustituye ante el cliente. Es un *proxy inteligente* que añade:

1. **Protección**: valida la credencial (token) y el rol antes de delegar.
   Solo GERENTE y CONTADOR obtienen el reporte completo; cualquier usuario
   autenticado obtiene un resumen sin montos.
2. **Carga perezosa**: el servicio real (costoso, ejecuta consultas
   agregadas) solo se instancia cuando hay una petición autorizada.
3. **Caché**: los resultados se guardan con TTL; se invalidan cuando cambian
   los pedidos.
4. **Auditoría**: registra cada intento de acceso, permitido o no.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Callable, Protocol

from app.core.exceptions import AccesoDenegadoError, AutenticacionError

ROLES_REPORTE_COMPLETO = ("GERENTE", "CONTADOR")


@dataclass(frozen=True)
class RangoFechas:
    desde: date | None = None
    hasta: date | None = None

    def clave(self) -> str:
        return f"{self.desde or '-'}:{self.hasta or '-'}"

    def limites(self) -> tuple[datetime | None, datetime | None]:
        ini = datetime.combine(self.desde, datetime.min.time()) if self.desde else None
        fin = datetime.combine(self.hasta + timedelta(days=1), datetime.min.time()) if self.hasta else None
        return ini, fin


class ServicioReportes(ABC):
    """Sujeto: interfaz común del servicio real y del proxy."""

    @abstractmethod
    def resumen_ventas(self, rango: RangoFechas) -> dict: ...

    @abstractmethod
    def reporte_financiero(self, rango: RangoFechas) -> dict: ...


class CacheReportes:
    """Caché en memoria con expiración (TTL). El reloj es inyectable para pruebas."""

    def __init__(self, ttl_segundos: int = 60, reloj: Callable[[], float] = time.monotonic):
        self.ttl = ttl_segundos
        self._reloj = reloj
        self._datos: dict[str, tuple[float, dict]] = {}

    def obtener(self, clave: str) -> dict | None:
        entrada = self._datos.get(clave)
        if not entrada:
            return None
        expira, valor = entrada
        if self._reloj() >= expira:
            self._datos.pop(clave, None)
            return None
        return valor

    def guardar(self, clave: str, valor: dict) -> None:
        self._datos[clave] = (self._reloj() + self.ttl, valor)

    def invalidar(self) -> None:
        self._datos.clear()

    def __len__(self):
        return len(self._datos)


class Autenticador(Protocol):
    def autenticar(self, token: str | None): ...


class Auditor(Protocol):
    def registrar(self, usuario, reporte: str, permitido: bool, motivo: str,
                  desde_cache: bool = False) -> None: ...


class ProxyReportes(ServicioReportes):
    def __init__(self, credencial: str | None, autenticador: Autenticador,
                 fabrica_servicio_real: Callable[[], ServicioReportes],
                 cache: CacheReportes, auditor: Auditor):
        self._credencial = credencial
        self._autenticador = autenticador
        self._fabrica = fabrica_servicio_real
        self._real: ServicioReportes | None = None     # carga perezosa
        self._cache = cache
        self._auditor = auditor
        self.ultimo_desde_cache = False

    # -------------------------------------------------------- control de acceso
    def _usuario_autorizado(self, reporte: str, roles: tuple[str, ...] | None):
        try:
            usuario = self._autenticador.autenticar(self._credencial)
        except AutenticacionError as exc:
            self._auditor.registrar(None, reporte, False, exc.mensaje)
            raise
        if roles and not usuario.tiene_rol(*roles):
            motivo = f"Rol {usuario.rol_nombre} sin permiso; requiere {' o '.join(roles)}."
            self._auditor.registrar(usuario, reporte, False, motivo)
            raise AccesoDenegadoError(
                "Solo usuarios con rol Gerente o Contador pueden acceder al reporte financiero completo.")
        return usuario

    def _servicio_real(self) -> ServicioReportes:
        if self._real is None:
            self._real = self._fabrica()
        return self._real

    @property
    def servicio_real_cargado(self) -> bool:
        return self._real is not None

    def _con_cache(self, usuario, reporte: str, rango: RangoFechas, calcular) -> dict:
        clave = f"{reporte}|{rango.clave()}"
        resultado = self._cache.obtener(clave)
        self.ultimo_desde_cache = resultado is not None
        if resultado is None:
            resultado = calcular(self._servicio_real())
            self._cache.guardar(clave, resultado)
        self._auditor.registrar(usuario, reporte, True, "Acceso concedido",
                                self.ultimo_desde_cache)
        return {**resultado, "desde_cache": self.ultimo_desde_cache}

    # -------------------------------------------------------- interfaz Sujeto
    def resumen_ventas(self, rango: RangoFechas) -> dict:
        usuario = self._usuario_autorizado("RESUMEN", None)
        return self._con_cache(usuario, "RESUMEN", rango, lambda s: s.resumen_ventas(rango))

    def reporte_financiero(self, rango: RangoFechas) -> dict:
        usuario = self._usuario_autorizado("FINANCIERO", ROLES_REPORTE_COMPLETO)
        return self._con_cache(usuario, "FINANCIERO", rango, lambda s: s.reporte_financiero(rango))
