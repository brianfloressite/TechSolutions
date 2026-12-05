"""Patrón Proxy: protección, carga perezosa, caché y auditoría."""
import pytest

from app.core.exceptions import AccesoDenegadoError, AutenticacionError
from app.patterns.proxy import CacheReportes, ProxyReportes, RangoFechas, ServicioReportes


class UsuarioFalso:
    def __init__(self, username, rol):
        self.id, self.username, self.rol_nombre = 1, username, rol

    def tiene_rol(self, *roles):
        return self.rol_nombre in roles


class AutenticadorFalso:
    usuarios = {"tok-gerente": UsuarioFalso("g", "GERENTE"),
                "tok-contador": UsuarioFalso("c", "CONTADOR"),
                "tok-vendedor": UsuarioFalso("v", "VENDEDOR"),
                "tok-admin": UsuarioFalso("a", "ADMIN")}

    def autenticar(self, token):
        if token not in self.usuarios:
            raise AutenticacionError("Credencial inválida.")
        return self.usuarios[token]


class ServicioReal(ServicioReportes):
    creados = 0

    def __init__(self):
        ServicioReal.creados += 1
        self.llamadas = 0

    def resumen_ventas(self, rango):
        self.llamadas += 1
        return {"tipo": "RESUMEN"}

    def reporte_financiero(self, rango):
        self.llamadas += 1
        return {"tipo": "FINANCIERO", "ingresos_netos": 1000}


class AuditorEspia:
    def __init__(self):
        self.registros = []

    def registrar(self, usuario, reporte, permitido, motivo, desde_cache=False):
        self.registros.append((getattr(usuario, "username", None), reporte, permitido, desde_cache))


class Reloj:
    t = 0.0

    def __call__(self):
        return self.t


@pytest.fixture()
def entorno():
    ServicioReal.creados = 0
    reloj = Reloj()
    cache = CacheReportes(ttl_segundos=60, reloj=reloj)
    auditor = AuditorEspia()

    def proxy(token):
        return ProxyReportes(token, AutenticadorFalso(), ServicioReal, cache, auditor)
    return proxy, cache, auditor, reloj


@pytest.mark.parametrize("token", ["tok-gerente", "tok-contador"])
def test_gerente_y_contador_acceden_al_reporte_completo(entorno, token):
    proxy, *_ = entorno
    assert proxy(token).reporte_financiero(RangoFechas())["ingresos_netos"] == 1000


@pytest.mark.parametrize("token", ["tok-vendedor", "tok-admin"])
def test_otros_roles_son_rechazados_sin_crear_el_servicio_real(entorno, token):
    proxy, _, auditor, _ = entorno
    p = proxy(token)
    with pytest.raises(AccesoDenegadoError):
        p.reporte_financiero(RangoFechas())
    assert not p.servicio_real_cargado and ServicioReal.creados == 0
    assert auditor.registros[-1][2] is False


def test_credencial_invalida(entorno):
    proxy, _, auditor, _ = entorno
    with pytest.raises(AutenticacionError):
        proxy("token-falso").resumen_ventas(RangoFechas())
    with pytest.raises(AutenticacionError):
        proxy(None).reporte_financiero(RangoFechas())
    assert len(auditor.registros) == 2


def test_resumen_permitido_para_cualquier_usuario_autenticado(entorno):
    proxy, *_ = entorno
    assert proxy("tok-vendedor").resumen_ventas(RangoFechas())["tipo"] == "RESUMEN"


def test_carga_perezosa(entorno):
    proxy, *_ = entorno
    p = proxy("tok-gerente")
    assert not p.servicio_real_cargado
    p.reporte_financiero(RangoFechas())
    assert p.servicio_real_cargado and ServicioReal.creados == 1


def test_cache_evita_recalcular_y_expira(entorno):
    proxy, cache, auditor, reloj = entorno
    r1 = proxy("tok-gerente").reporte_financiero(RangoFechas())
    r2 = proxy("tok-contador").reporte_financiero(RangoFechas())
    assert r1["desde_cache"] is False and r2["desde_cache"] is True
    assert ServicioReal.creados == 1                # el segundo proxy ni siquiera creó el real
    reloj.t = 61
    assert proxy("tok-gerente").reporte_financiero(RangoFechas())["desde_cache"] is False
    cache.invalidar()
    assert len(cache) == 0
    assert [r[3] for r in auditor.registros] == [False, True, False]
