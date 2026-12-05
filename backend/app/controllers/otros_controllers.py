from datetime import date

from app.core.exceptions import ValidacionError
from app.patterns.iterator import FiltroCatalogo
from app.patterns.proxy import RangoFechas

from .base import ControladorBase


def _float(valor):
    if valor in (None, ""):
        return None
    try:
        return float(valor)
    except (TypeError, ValueError):
        raise ValidacionError(f"Valor numérico inválido: {valor}")


def _fecha(valor):
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        raise ValidacionError(f"Fecha inválida (use AAAA-MM-DD): {valor}")


class AuthController(ControladorBase):
    def login(self, datos):
        token, usuario = self.c.auth_service().login(datos.get("username"), datos.get("password"))
        return {"token": token, "usuario": usuario.to_dict()}


class CatalogoController(ControladorBase):
    """Cliente del Iterator: solo pide páginas; no conoce la colección interna."""

    def pagina(self, params: dict):
        filtro = FiltroCatalogo(
            texto=(params.get("q") or "").strip() or None,
            categoria=params.get("categoria") or None,
            precio_min=_float(params.get("precio_min")),
            precio_max=_float(params.get("precio_max")),
            solo_disponibles=str(params.get("disponibles", "")).lower() in ("1", "true", "si"),
            orden=params.get("orden") or "nombre",
        )
        tamano = int(params.get("tamano") or 8)
        iterador = self.c.catalogo().crear_iterador_paginado(filtro, tamano)
        pagina = iterador.ir_a(int(params.get("pagina") or 1))
        contexto = self.c.precio_service().contexto()                 # Strategy
        return {
            "items": [{**p.to_dict(), "precio_final": contexto.precio(p)} for p in pagina.items],
            "pagina": pagina.numero, "tamano": pagina.tamano, "total": pagina.total,
            "total_paginas": pagina.total_paginas,
            "tiene_siguiente": pagina.tiene_siguiente, "tiene_anterior": pagina.tiene_anterior,
            "estrategia": contexto.estrategia.describir(),
        }

    def categorias(self):
        return self.c.catalogo().categorias()


class InventarioController(ControladorBase):
    def listar(self, solo_bajo=False):
        return self.c.inventario_service().listar(solo_bajo)

    def ajustar(self, producto_id, datos):
        try:
            delta = int(datos.get("cantidad"))
        except (TypeError, ValueError):
            raise ValidacionError("Cantidad inválida.")
        return self._confirmar(lambda: self.c.inventario_service()
                               .ajustar_stock(producto_id, delta, datos.get("motivo", "")).to_dict())

    def configurar_minimo(self, producto_id, datos):
        try:
            minimo = int(datos.get("stock_minimo"))
        except (TypeError, ValueError):
            raise ValidacionError("Stock mínimo inválido.")
        return self._confirmar(lambda: self.c.inventario_service()
                               .configurar_minimo(producto_id, minimo).to_dict())

    def crear(self, datos):
        return self._confirmar(lambda: self.c.inventario_service().crear_producto(datos).to_dict())

    def actualizar(self, producto_id, datos):
        return self._confirmar(lambda: self.c.inventario_service()
                               .actualizar_producto(producto_id, datos).to_dict())


class NotificacionController(ControladorBase):
    def listar(self, usuario, solo_no_leidas=False):
        srv = self.c.notificacion_service()
        return {"no_leidas": srv.no_leidas(usuario.id),
                "items": srv.listar(usuario.id, solo_no_leidas)}

    def marcar_leidas(self, usuario, datos):
        return {"marcadas": self._confirmar(
            lambda: self.c.notificacion_service().marcar_leidas(usuario.id, datos.get("ids")))}


class ReporteController(ControladorBase):
    """El controlador nunca toca el servicio real: siempre usa el Proxy."""

    @staticmethod
    def _rango(params):
        return RangoFechas(_fecha(params.get("desde")), _fecha(params.get("hasta")))

    def resumen(self, credencial, params):
        return self.c.proxy_reportes(credencial).resumen_ventas(self._rango(params))

    def financiero(self, credencial, params):
        return self.c.proxy_reportes(credencial).reporte_financiero(self._rango(params))

    def auditoria(self):
        return self.c.auditor_reportes().ultimos()


class ConfiguracionController(ControladorBase):
    def pasarelas(self, solo_habilitadas=False):
        return self.c.pago_service().listar(solo_habilitadas)

    def cambiar_pasarela(self, codigo, datos):
        if "habilitada" not in datos:
            raise ValidacionError("Indique 'habilitada': true/false.")
        return self._confirmar(lambda: self.c.pago_service()
                               .cambiar_estado(codigo.upper(), bool(datos["habilitada"])))

    def estrategia(self):
        srv = self.c.precio_service()
        return {"actual": srv.estrategia_actual().describir(), "disponibles": srv.disponibles()}

    def cambiar_estrategia(self, datos):
        srv = self.c.precio_service()
        self._confirmar(lambda: srv.cambiar_estrategia((datos.get("codigo") or "").upper(),
                                                       datos.get("parametros") or {}))
        return self.estrategia()

    def parametros(self):
        return self.c.config_service().todas()
