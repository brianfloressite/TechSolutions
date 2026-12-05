from app.core.exceptions import NoEncontradoError, ValidacionError
from app.models import Notificacion, Producto
from app.patterns.observer import GestorInventario


class InventarioService:
    def __init__(self, session, gestor: GestorInventario):
        self._session = session
        self._gestor = gestor

    def obtener(self, producto_id: int) -> Producto:
        p = self._session.get(Producto, producto_id)
        if p is None:
            raise NoEncontradoError(f"Producto #{producto_id} no existe.")
        return p

    def listar(self, solo_bajo_stock: bool = False) -> list[dict]:
        productos = self._session.query(Producto).order_by(Producto.nombre).all()
        if solo_bajo_stock:
            productos = [p for p in productos if p.stock_bajo()]
        return [p.to_dict() for p in productos]

    def ajustar_stock(self, producto_id: int, delta: int, motivo: str = "") -> Producto:
        if not isinstance(delta, int) or delta == 0:
            raise ValidacionError("La cantidad a ajustar debe ser un entero distinto de 0.")
        producto = self.obtener(producto_id)
        self._gestor.ajustar_stock(producto, delta, motivo or "Ajuste manual")
        return producto

    def configurar_minimo(self, producto_id: int, minimo: int) -> Producto:
        producto = self.obtener(producto_id)
        self._gestor.configurar_stock_minimo(producto, minimo)
        return producto

    def crear_producto(self, datos: dict) -> Producto:
        requeridos = ("sku", "nombre", "categoria", "precio_base")
        faltan = [c for c in requeridos if not datos.get(c)]
        if faltan:
            raise ValidacionError(f"Faltan campos: {', '.join(faltan)}")
        if self._session.query(Producto).filter_by(sku=datos["sku"]).first():
            raise ValidacionError("Ya existe un producto con ese SKU.")
        p = Producto(sku=datos["sku"], nombre=datos["nombre"], categoria=datos["categoria"],
                     descripcion=datos.get("descripcion"),
                     precio_base=float(datos["precio_base"]),
                     stock=int(datos.get("stock", 0)),
                     stock_minimo=int(datos.get("stock_minimo", 5)),
                     demanda=int(datos.get("demanda", 50)))
        if p.precio_base <= 0 or p.stock < 0 or p.stock_minimo < 0:
            raise ValidacionError("Precio debe ser > 0 y stock/mínimo >= 0.")
        self._session.add(p)
        self._session.flush()
        return p

    def actualizar_producto(self, producto_id: int, datos: dict) -> Producto:
        p = self.obtener(producto_id)
        for campo, conv in (("nombre", str), ("descripcion", str), ("categoria", str),
                            ("precio_base", float), ("demanda", int), ("activo", bool)):
            if campo in datos:
                setattr(p, campo, conv(datos[campo]))
        if p.precio_base <= 0 or not 0 <= p.demanda <= 100:
            raise ValidacionError("Precio debe ser > 0 y demanda entre 0 y 100.")
        return p


class NotificacionService:
    def __init__(self, session):
        self._session = session

    def listar(self, usuario_id: int, solo_no_leidas: bool = False) -> list[dict]:
        q = self._session.query(Notificacion).filter_by(usuario_id=usuario_id)
        if solo_no_leidas:
            q = q.filter(Notificacion.leida.is_(False))
        return [n.to_dict() for n in q.order_by(Notificacion.id.desc()).limit(100)]

    def no_leidas(self, usuario_id: int) -> int:
        return (self._session.query(Notificacion)
                .filter_by(usuario_id=usuario_id, leida=False).count())

    def marcar_leidas(self, usuario_id: int, ids: list[int] | None = None) -> int:
        q = self._session.query(Notificacion).filter_by(usuario_id=usuario_id, leida=False)
        if ids:
            q = q.filter(Notificacion.id.in_(ids))
        filas = q.all()
        for n in filas:
            n.leida = True
        return len(filas)
