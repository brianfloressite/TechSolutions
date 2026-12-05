"""Sujeto real del Proxy: genera los reportes consultando la base de datos."""
from collections import defaultdict

from app.models import AuditoriaReporte, Pago, Pedido, Producto
from app.patterns.proxy import RangoFechas, ServicioReportes


class ServicioReportesReal(ServicioReportes):
    instancias = 0          # permite comprobar la carga perezosa en pruebas

    def __init__(self, session):
        ServicioReportesReal.instancias += 1
        self._session = session
        self.consultas = 0

    def _pedidos(self, rango: RangoFechas) -> list[Pedido]:
        self.consultas += 1
        ini, fin = rango.limites()
        q = self._session.query(Pedido)
        if ini:
            q = q.filter(Pedido.creado_en >= ini)
        if fin:
            q = q.filter(Pedido.creado_en < fin)
        return q.all()

    def resumen_ventas(self, rango):
        pedidos = self._pedidos(rango)
        por_estado = defaultdict(int)
        for p in pedidos:
            por_estado[p.estado] += 1
        return {"tipo": "RESUMEN", "rango": rango.clave(), "total_pedidos": len(pedidos),
                "pedidos_por_estado": dict(por_estado),
                "unidades_vendidas": sum(i.cantidad for p in pedidos if p.estado == "PROCESADO"
                                         for i in p.items)}

    def reporte_financiero(self, rango):
        pedidos = self._pedidos(rango)
        procesados = [p for p in pedidos if p.estado == "PROCESADO"]
        ingresos = round(sum(p.total for p in procesados), 2)
        descuentos = round(sum(p.monto_descuento for p in procesados), 2)

        por_pasarela = defaultdict(float)
        por_producto = defaultdict(lambda: {"unidades": 0, "importe": 0.0})
        por_dia = defaultdict(float)
        for p in procesados:
            por_pasarela[p.metodo_pago or "N/D"] += p.total
            por_dia[p.creado_en.date().isoformat()] += p.total
            factor = 1 - p.descuento_pct / 100
            for i in p.items:
                fila = por_producto[i.producto.nombre if i.producto else i.producto_id]
                fila["unidades"] += i.cantidad
                fila["importe"] += i.importe * factor

        self.consultas += 1
        reembolsos = sum(pg.monto for pg in self._session.query(Pago).filter_by(estado="REVERTIDO"))
        productos = self._session.query(Producto).filter(Producto.activo.is_(True)).all()
        top = sorted(por_producto.items(), key=lambda kv: kv[1]["importe"], reverse=True)[:10]

        return {
            "tipo": "FINANCIERO", "rango": rango.clave(),
            "ingresos_netos": ingresos,
            "descuentos_otorgados": descuentos,
            "ticket_promedio": round(ingresos / len(procesados), 2) if procesados else 0.0,
            "pedidos_procesados": len(procesados),
            "pedidos_cancelados": sum(1 for p in pedidos if p.estado == "CANCELADO"),
            "pedidos_pendientes": sum(1 for p in pedidos if p.estado == "PENDIENTE"),
            "monto_pendiente_cobro": round(sum(p.total for p in pedidos if p.estado == "PENDIENTE"), 2),
            "reembolsos": round(reembolsos, 2),
            "ventas_por_pasarela": {k: round(v, 2) for k, v in por_pasarela.items()},
            "ventas_por_dia": {k: round(v, 2) for k, v in sorted(por_dia.items())},
            "top_productos": [{"producto": k, "unidades": v["unidades"],
                               "importe": round(v["importe"], 2)} for k, v in top],
            "inventario_valorizado": round(sum(p.precio_base * p.stock for p in productos), 2),
        }


class AuditorReportesBD:
    """Registra en BD cada intento de acceso a reportes."""

    def __init__(self, session):
        self._session = session

    def registrar(self, usuario, reporte, permitido, motivo, desde_cache=False):
        self._session.add(AuditoriaReporte(
            usuario_id=usuario.id if usuario else None,
            username=usuario.username if usuario else None,
            reporte=reporte, permitido=permitido, motivo=motivo, desde_cache=desde_cache))
        self._session.commit()

    def ultimos(self, limite: int = 50) -> list[dict]:
        return [a.to_dict() for a in self._session.query(AuditoriaReporte)
                .order_by(AuditoriaReporte.id.desc()).limit(limite)]
