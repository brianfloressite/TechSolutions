from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db

ROL_ADMIN = "ADMIN"
ROL_GERENTE = "GERENTE"
ROL_CONTADOR = "CONTADOR"
ROL_COMPRAS = "COMPRAS"
ROL_VENDEDOR = "VENDEDOR"
ROLES = (ROL_ADMIN, ROL_GERENTE, ROL_CONTADOR, ROL_COMPRAS, ROL_VENDEDOR)


class Rol(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(30), unique=True, nullable=False)
    descripcion = db.Column(db.String(150))


class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    nombre = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120))
    password_hash = db.Column(db.String(255), nullable=False)
    rol_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)

    rol = db.relationship("Rol", lazy="joined")

    # --- Experto en información: el usuario sabe validar su clave y su rol ---
    def set_password(self, clave: str) -> None:
        self.password_hash = generate_password_hash(clave)

    def check_password(self, clave: str) -> bool:
        return check_password_hash(self.password_hash, clave)

    @property
    def rol_nombre(self) -> str:
        return self.rol.nombre if self.rol else ""

    def tiene_rol(self, *roles: str) -> bool:
        return self.rol_nombre in roles

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "nombre": self.nombre,
            "email": self.email,
            "rol": self.rol_nombre,
            "activo": self.activo,
        }
