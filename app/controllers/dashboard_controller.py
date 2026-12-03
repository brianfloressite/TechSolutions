"""Controlador del panel de inicio (GRASP Controlador).

Solo coordina: reúne en una respuesta lo que ya calculan los servicios y patrones.
Los montos financieros se piden SIEMPRE a través del Proxy de reportes, de modo que
el panel respeta exactamente las mismas reglas de acceso que la pantalla de reportes.
"""
from datetime import date, timedelta

from app.core.exceptions import AccesoDenegadoError
from app.patterns.proxy import RangoFechas

from .base import ControladorBase

ROLES_FINANCIEROS = ("GERENTE", "CONTADOR")
DIAS_TENDENCIA = 14


class DashboardController(ControladorBase):

    def resumen(self, usuario, credencial: str | None) -> dict:
        hoy = date.today()
        rango = RangoFechas(hoy - timedelta(days=DIAS_TENDENCIA - 1), hoy)
        proxy = self.c.proxy_reportes(credencial)

        inventario = self.c.inventario_service().listar()
        bajo = [p for p in inventario if p["stock_bajo"]]
        pasarelas = self.c.pago_service().listar(solo_habilitadas=True)

        datos = {
            "usuario": usuario.to_dict(),
            "periodo": {"desde": rango.desde.isoformat(), "hasta": rango.hasta.isoformat(),
                        "dias": DIAS_TENDENCIA},
            "ventas": proxy.resumen_ventas(rango),                   # cualquier rol (Proxy)
            "inventario": {
                "productos": len(inventario),
                "unidades": sum(p["stock"] for p in inventario),
                "stock_bajo": len(bajo),
                "criticos": sorted(bajo, key=lambda p: p["stock"] - p["stock_minimo"])[:5],
            },
            "pasarelas_activas": [g["nombre"] for g in pasarelas],
            "estrategia_precios": self.c.precio_service().estrategia_actual().describir(),
            "notificaciones_no_leidas": self.c.notificacion_service().no_leidas(usuario.id),
            "financiero": None,
        }

        # Los montos solo se solicitan para roles financieros; aun así el Proxy
        # vuelve a validar credencial y rol (defensa en profundidad).
        if usuario.tiene_rol(*ROLES_FINANCIEROS):
            try:
                f = proxy.reporte_financiero(rango)
                datos["financiero"] = {
                    "ingresos_netos": f["ingresos_netos"],
                    "ticket_promedio": f["ticket_promedio"],
                    "pedidos_procesados": f["pedidos_procesados"],
                    "monto_pendiente_cobro": f["monto_pendiente_cobro"],
                    "ventas_por_dia": self._serie_diaria(f["ventas_por_dia"], rango),
                    "ventas_por_pasarela": f["ventas_por_pasarela"],
                    "desde_cache": f.get("desde_cache", False),
                }
            except AccesoDenegadoError:
                datos["financiero"] = None
        return datos

    @staticmethod
    def _serie_diaria(por_dia: dict, rango: RangoFechas) -> list[dict]:
        """Completa con 0 los días sin ventas para que el gráfico sea continuo."""
        serie, dia = [], rango.desde
        while dia <= rango.hasta:
            serie.append({"fecha": dia.isoformat(), "monto": por_dia.get(dia.isoformat(), 0.0)})
            dia += timedelta(days=1)
        return serie

    def salud(self) -> dict:
        """Estado de la conexión a la base de datos (usado por scripts y monitoreo)."""
        from sqlalchemy import text

        from app.extensions import db
        from app.models import Pedido, Producto, Usuario
        motor = db.engine.dialect.name
        consulta = {"mysql": "SELECT VERSION()", "postgresql": "SHOW server_version",
                    "sqlite": "SELECT sqlite_version()"}.get(motor)
        version = db.session.execute(text(consulta)).scalar() if consulta else "desconocida"
        return {
            "estado": "ok",
            "base_datos": {"motor": motor, "version": str(version),
                           "nombre": db.engine.url.database},
            "registros": {"usuarios": db.session.query(Usuario).count(),
                          "productos": db.session.query(Producto).count(),
                          "pedidos": db.session.query(Pedido).count()},
        }
