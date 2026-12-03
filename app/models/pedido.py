from datetime import datetime

from app.extensions import db
from app.patterns.memento.pedido_memento import ItemSnapshot, PedidoMemento
from app.patterns.state.estados_pedido import ESTADOS, EstadoPedido


def _ahora():
    return datetime.now()  # hora local del servidor


class Pedido(db.Model):
    """Pedido de venta.

    * Contexto del patrón State (delegación en ``self.estado_obj``).
    * Originador del patrón Memento (``crear_memento`` / ``restaurar``).
    * Creador (GRASP) de sus ``DetallePedido``.
    * Experto (GRASP) en el cálculo de subtotal y total.
    """
    __tablename__ = "pedidos"

    id = db.Column(db.Integer, primary_key=True)
    cliente = db.Column(db.String(120), nullable=False)
    cliente_contacto = db.Column(db.String(120))
    estado = db.Column(db.String(20), nullable=False, default="PENDIENTE", index=True)
    descuento_pct = db.Column(db.Float, nullable=False, default=0.0)
    estrategia_precio = db.Column(db.String(30), nullable=False, default="ESTANDAR")
    metodo_pago = db.Column(db.String(20))
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"))
    creado_en = db.Column(db.DateTime, default=_ahora, nullable=False, index=True)
    actualizado_en = db.Column(db.DateTime, default=_ahora, onupdate=_ahora)

    items = db.relationship(
        "DetallePedido", back_populates="pedido", cascade="all, delete-orphan", lazy="selectin"
    )
    pagos = db.relationship("Pago", back_populates="pedido", cascade="all, delete-orphan")
    usuario = db.relationship("Usuario")

    # ------------------------------------------------------------- State
    @property
    def estado_obj(self) -> EstadoPedido:
        return ESTADOS[self.estado]

    def cambiar_estado(self, nuevo: EstadoPedido) -> None:
        self.estado = nuevo.nombre

    def aplicar_descuento(self, porcentaje: float) -> None:
        self.estado_obj.aplicar_descuento(self, porcentaje)

    def procesar(self) -> None:
        self.estado_obj.procesar(self)

    def cancelar(self) -> None:
        self.estado_obj.cancelar(self)

    # ----------------------------------------------------------- Creador
    def agregar_item(self, producto, cantidad: int, precio_unitario: float) -> "DetallePedido":
        item = DetallePedido(producto=producto, cantidad=cantidad,
                             precio_unitario=round(precio_unitario, 2))
        self.items.append(item)
        return item

    # ----------------------------------------------------------- Experto
    @property
    def subtotal(self) -> float:
        return round(sum(i.importe for i in self.items), 2)

    @property
    def monto_descuento(self) -> float:
        return round(self.subtotal * self.descuento_pct / 100, 2)

    @property
    def total(self) -> float:
        return round(self.subtotal - self.monto_descuento, 2)

    def unidades_reservadas(self) -> dict[int, int]:
        """Unidades que este pedido mantiene descontadas del inventario."""
        if not self.estado_obj.reserva_stock():
            return {}
        reservas: dict[int, int] = {}
        for item in self.items:
            reservas[item.producto_id] = reservas.get(item.producto_id, 0) + item.cantidad
        return reservas

    # ----------------------------------------------------------- Memento
    def crear_memento(self) -> PedidoMemento:
        return PedidoMemento(
            pedido_id=self.id,
            estado=self.estado,
            descuento_pct=self.descuento_pct,
            metodo_pago=self.metodo_pago,
            items=tuple(
                ItemSnapshot(i.producto_id, i.cantidad, i.precio_unitario) for i in self.items
            ),
        )

    def restaurar(self, memento: PedidoMemento) -> None:
        if memento.pedido_id != self.id:
            raise ValueError("El memento no pertenece a este pedido.")
        self.estado = memento.estado
        self.descuento_pct = memento.descuento_pct
        self.metodo_pago = memento.metodo_pago
        actuales = [ItemSnapshot(i.producto_id, i.cantidad, i.precio_unitario) for i in self.items]
        if tuple(actuales) != memento.items:
            self.items.clear()
            for snap in memento.items:
                self.items.append(DetallePedido(producto_id=snap.producto_id,
                                                cantidad=snap.cantidad,
                                                precio_unitario=snap.precio_unitario))

    def to_dict(self, detalle: bool = True) -> dict:
        data = {
            "id": self.id,
            "cliente": self.cliente,
            "cliente_contacto": self.cliente_contacto,
            "estado": self.estado,
            "acciones_permitidas": list(self.estado_obj.acciones),
            "descuento_pct": self.descuento_pct,
            "estrategia_precio": self.estrategia_precio,
            "metodo_pago": self.metodo_pago,
            "subtotal": self.subtotal,
            "monto_descuento": self.monto_descuento,
            "total": self.total,
            "creado_en": self.creado_en.isoformat(timespec="seconds") if self.creado_en else None,
            "vendedor": self.usuario.username if self.usuario else None,
        }
        if detalle:
            data["items"] = [i.to_dict() for i in self.items]
        return data


class DetallePedido(db.Model):
    __tablename__ = "detalle_pedido"

    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("pedidos.id"), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario = db.Column(db.Float, nullable=False)

    pedido = db.relationship("Pedido", back_populates="items")
    producto = db.relationship("Producto", lazy="joined")

    @property
    def importe(self) -> float:
        return round(self.cantidad * self.precio_unitario, 2)

    def to_dict(self) -> dict:
        return {
            "producto_id": self.producto_id,
            "sku": self.producto.sku if self.producto else None,
            "producto": self.producto.nombre if self.producto else None,
            "cantidad": self.cantidad,
            "precio_unitario": self.precio_unitario,
            "importe": self.importe,
        }


class Pago(db.Model):
    __tablename__ = "pagos"

    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("pedidos.id"), nullable=False)
    pasarela = db.Column(db.String(20), nullable=False)
    monto = db.Column(db.Float, nullable=False)
    referencia = db.Column(db.String(80), nullable=False)
    estado = db.Column(db.String(20), nullable=False, default="APROBADO")  # APROBADO | REVERTIDO
    mensaje = db.Column(db.String(255))
    creado_en = db.Column(db.DateTime, default=_ahora, nullable=False)

    pedido = db.relationship("Pedido", back_populates="pagos")

    def to_dict(self) -> dict:
        return {
            "id": self.id, "pedido_id": self.pedido_id, "pasarela": self.pasarela,
            "monto": self.monto, "referencia": self.referencia, "estado": self.estado,
            "mensaje": self.mensaje,
            "creado_en": self.creado_en.isoformat(timespec="seconds"),
        }


class MementoPedido(db.Model):
    """Almacenamiento persistente de mementos (lo usa el Caretaker)."""
    __tablename__ = "mementos_pedido"

    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("pedidos.id"), nullable=False, index=True)
    etiqueta = db.Column(db.String(120), nullable=False)
    snapshot = db.Column(db.Text, nullable=False)
    creado_en = db.Column(db.DateTime, default=_ahora, nullable=False)


class HistorialComando(db.Model):
    """Registro de comandos ejecutados sobre pedidos (RF7)."""
    __tablename__ = "historial_comandos"

    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("pedidos.id"), index=True)
    comando = db.Column(db.String(40), nullable=False)
    descripcion = db.Column(db.String(255), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"))
    memento_id = db.Column(db.Integer, db.ForeignKey("mementos_pedido.id"))
    deshecho = db.Column(db.Boolean, nullable=False, default=False)
    creado_en = db.Column(db.DateTime, default=_ahora, nullable=False)

    usuario = db.relationship("Usuario")

    def to_dict(self) -> dict:
        return {
            "id": self.id, "pedido_id": self.pedido_id, "comando": self.comando,
            "descripcion": self.descripcion,
            "usuario": self.usuario.username if self.usuario else None,
            "memento_id": self.memento_id, "deshecho": self.deshecho,
            "creado_en": self.creado_en.isoformat(timespec="seconds"),
        }
