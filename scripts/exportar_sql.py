"""Genera database/schema_<motor>.sql a partir de los modelos SQLAlchemy.

Uso:  python scripts/exportar_sql.py mysql      (también: postgresql, mssql, sqlite)
El script incluye CREATE TABLE + datos iniciales (roles, usuarios, productos,
pasarelas y configuración) para quien prefiera crear la BD manualmente.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy.dialects import mssql, mysql, postgresql, sqlite  # noqa: E402
from sqlalchemy.schema import CreateIndex, CreateTable  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

from app.extensions import db  # noqa: E402
from app import models  # noqa: E402,F401
from app.patterns.adapter import RegistroPasarelas  # noqa: E402
from app.seed import DESCRIPCION_ROLES, PRODUCTOS, USUARIOS  # noqa: E402
from app.services.config_service import VALORES_POR_DEFECTO  # noqa: E402

DIALECTOS = {"mysql": mysql.dialect(), "postgresql": postgresql.dialect(),
             "mssql": mssql.dialect(), "sqlite": sqlite.dialect()}


def q(v):
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def generar(motor: str) -> str:
    dialecto = DIALECTOS[motor]
    out = [f"-- TechSolutions - esquema para {motor}", "-- Generado con backend/scripts/exportar_sql.py", ""]
    if motor == "mysql":
        out += ["CREATE DATABASE IF NOT EXISTS techsolutions CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;",
                "USE techsolutions;", ""]
    for tabla in db.metadata.sorted_tables:
        ddl = str(CreateTable(tabla).compile(dialect=dialecto)).strip()
        if motor == "mysql":
            ddl += " ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"
        out.append(ddl + ";")
        for indice in sorted(tabla.indexes, key=lambda i: i.name):
            out.append(str(CreateIndex(indice).compile(dialect=dialecto)).strip() + ";")
        out.append("")
    out.append("-- ---------------- Datos iniciales ----------------")
    B = "TRUE" if motor == "postgresql" else "1"
    roles = list(DESCRIPCION_ROLES)
    for i, r in enumerate(roles, 1):
        out.append(f"INSERT INTO roles (id, nombre, descripcion) VALUES ({i}, {q(r)}, {q(DESCRIPCION_ROLES[r])});")
    for i, (u, nombre, rol) in enumerate(USUARIOS, 1):
        out.append("INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES "
                   f"({i}, {q(u)}, {q(nombre)}, {q(u + '@techsolutions.pe')}, "
                   f"{q(generate_password_hash(u + '123'))}, {roles.index(rol) + 1}, {B});")
    for i, (sku, nombre, cat, precio, stock, minimo, demanda) in enumerate(PRODUCTOS, 1):
        out.append("INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, "
                   f"stock_minimo, demanda, activo) VALUES ({i}, {q(sku)}, {q(nombre)}, "
                   f"{q(nombre + ' - categoría ' + cat)}, {q(cat)}, {precio}, {stock}, {minimo}, {demanda}, {B});")
    for i, p in enumerate(RegistroPasarelas().todas(), 1):
        out.append(f"INSERT INTO pasarelas_pago (id, codigo, nombre, habilitada) VALUES ({i}, {q(p.codigo)}, {q(p.nombre)}, {B});")
    for clave, (valor, desc) in VALORES_POR_DEFECTO.items():
        out.append(f"INSERT INTO configuracion (clave, valor, descripcion) VALUES ({q(clave)}, {q(valor)}, {q(desc)});")
    if motor == "postgresql":
        for t in ("roles", "usuarios", "productos", "pasarelas_pago"):
            out.append(f"SELECT setval(pg_get_serial_sequence('{t}', 'id'), (SELECT MAX(id) FROM {t}));")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    motor = (sys.argv[1] if len(sys.argv) > 1 else "mysql").lower()
    destino = os.path.join(os.path.dirname(__file__), "..", "..", "database", f"schema_{motor}.sql")
    with open(destino, "w", encoding="utf-8") as f:
        f.write(generar(motor))
    print(f"Escrito {os.path.abspath(destino)}")
