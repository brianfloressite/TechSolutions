"""Configuración de la aplicación.

La base de datos se define con la variable de entorno DATABASE_URL, de modo que
el mismo código funciona con SQLite (por defecto), MySQL, PostgreSQL o SQL Server.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent          # carpeta backend/
PROJECT_DIR = BASE_DIR.parent                              # raíz del repositorio


def _cargar_env(ruta: Path) -> None:
    """Carga un archivo .env sencillo (CLAVE=valor) sin dependencias externas."""
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip())


_cargar_env(BASE_DIR / ".env")


def _normalizar_sqlite(url: str) -> str:
    """Convierte rutas SQLite relativas en rutas absolutas dentro de backend/."""
    prefijo = "sqlite:///"
    if url.startswith(prefijo) and not url.startswith(prefijo + "/") and ":memory:" not in url:
        return prefijo + str(BASE_DIR / url[len(prefijo):])
    return url


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "techsolutions-dev-secret")
    SQLALCHEMY_DATABASE_URI = _normalizar_sqlite(
        os.getenv("DATABASE_URL", "sqlite:///techsolutions.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    TOKEN_MAX_AGE = int(os.getenv("TOKEN_MAX_AGE", 8 * 3600))       # segundos
    REPORT_CACHE_TTL = int(os.getenv("REPORT_CACHE_TTL", 60))       # segundos
    SEED_ON_START = os.getenv("SEED_ON_START", "1") == "1"
    FRONTEND_DIR = str(PROJECT_DIR / "frontend")
    # Orígenes del frontend cuando se sirve por separado (p. ej. http://localhost:5500)
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]
    JSON_SORT_KEYS = False


class TestConfig(Config):
    """Pruebas: SQLite en memoria por defecto; para probar contra MySQL real defina
    TEST_DATABASE_URL (ej. mysql+pymysql://ts:ts123@localhost/techsolutions_test)."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True} if os.getenv("TEST_DATABASE_URL") else {}
    SEED_ON_START = True
    REPORT_CACHE_TTL = 300
