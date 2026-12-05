from datetime import datetime

from app.extensions import db


def _ahora():
    return datetime.now()  # hora local del servidor


class PasarelaPago(db.Model):
    """Configuración de pasarelas (RF2: habilitar / deshabilitar)."""
    __tablename__ = "pasarelas_pago"

    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False)
    nombre = db.Column(db.String(60), nullable=False)
    habilitada = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self) -> dict:
        return {"id": self.id, "codigo": self.codigo, "nombre": self.nombre,
                "habilitada": self.habilitada}


class Configuracion(db.Model):
    """Parámetros clave/valor del sistema (estrategia de precios, etc.)."""
    __tablename__ = "configuracion"

    clave = db.Column(db.String(60), primary_key=True)
    valor = db.Column(db.String(255), nullable=False)
    descripcion = db.Column(db.String(255))


class Notificacion(db.Model):
    __tablename__ = "notificaciones"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False, index=True)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"))
    tipo = db.Column(db.String(30), nullable=False, default="STOCK_BAJO")
    mensaje = db.Column(db.String(255), nullable=False)
    leida = db.Column(db.Boolean, nullable=False, default=False)
    creado_en = db.Column(db.DateTime, default=_ahora, nullable=False)

    def to_dict(self) -> dict:
        return {"id": self.id, "producto_id": self.producto_id, "tipo": self.tipo,
                "mensaje": self.mensaje, "leida": self.leida,
                "creado_en": self.creado_en.isoformat(timespec="seconds")}


class AuditoriaReporte(db.Model):
    """Bitácora de accesos a reportes que registra el Proxy."""
    __tablename__ = "auditoria_reportes"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"))
    username = db.Column(db.String(50))
    reporte = db.Column(db.String(40), nullable=False)
    permitido = db.Column(db.Boolean, nullable=False)
    motivo = db.Column(db.String(255))
    desde_cache = db.Column(db.Boolean, nullable=False, default=False)
    creado_en = db.Column(db.DateTime, default=_ahora, nullable=False)

    def to_dict(self) -> dict:
        return {"id": self.id, "username": self.username, "reporte": self.reporte,
                "permitido": self.permitido, "motivo": self.motivo,
                "desde_cache": self.desde_cache,
                "creado_en": self.creado_en.isoformat(timespec="seconds")}
