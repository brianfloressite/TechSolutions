from app.extensions import db


class Producto(db.Model):
    __tablename__ = "productos"

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(30), unique=True, nullable=False)
    nombre = db.Column(db.String(150), nullable=False, index=True)
    descripcion = db.Column(db.String(400))
    categoria = db.Column(db.String(60), nullable=False, index=True)
    precio_base = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    stock_minimo = db.Column(db.Integer, nullable=False, default=5)   # RF6
    demanda = db.Column(db.Integer, nullable=False, default=50)       # 0..100, usada por precio dinámico
    activo = db.Column(db.Boolean, nullable=False, default=True)

    # --- Experto en información ---
    def stock_bajo(self) -> bool:
        return self.stock < self.stock_minimo

    def hay_stock(self, cantidad: int) -> bool:
        return self.stock >= cantidad

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "sku": self.sku,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "categoria": self.categoria,
            "precio_base": round(self.precio_base, 2),
            "stock": self.stock,
            "stock_minimo": self.stock_minimo,
            "demanda": self.demanda,
            "stock_bajo": self.stock_bajo(),
            "activo": self.activo,
        }
