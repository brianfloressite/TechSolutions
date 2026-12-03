"""Patrón Strategy: políticas de precios intercambiables."""
import pytest

from app.patterns.strategy import (ContextoPrecios, FabricaEstrategias, PrecioDescuentoPorcentual,
                                   PrecioDinamico, PrecioEstandar)


def test_precio_estandar(producto_falso):
    assert PrecioEstandar().precio_unitario(producto_falso(precio_base=99.999)) == 100.0


def test_precio_con_descuento_porcentual(producto_falso):
    assert PrecioDescuentoPorcentual(15).precio_unitario(producto_falso(precio_base=200)) == 170.0


@pytest.mark.parametrize("demanda,temporada,esperado", [
    (50, 1.0, 100.0),    # demanda neutra
    (100, 1.0, 120.0),   # demanda máxima +20%
    (0, 1.0, 80.0),      # demanda mínima -20%
    (50, 1.10, 110.0),   # temporada alta
    (100, 1.10, 132.0),
])
def test_precio_dinamico(producto_falso, demanda, temporada, esperado):
    p = producto_falso(precio_base=100, demanda=demanda)
    assert PrecioDinamico(temporada).precio_unitario(p) == esperado


def test_contexto_cambia_estrategia_en_tiempo_de_ejecucion(producto_falso):
    p = producto_falso(precio_base=100)
    ctx = ContextoPrecios(PrecioEstandar())
    assert ctx.total_linea(p, 3) == 300.0
    ctx.cambiar_estrategia(PrecioDescuentoPorcentual(10))
    assert ctx.total_linea(p, 3) == 270.0


def test_fabrica_construye_desde_configuracion():
    e = FabricaEstrategias.crear("DINAMICO", {"factor_temporada": "1.2"})
    assert isinstance(e, PrecioDinamico) and e.factor_temporada == 1.2
    assert isinstance(FabricaEstrategias.crear("DESCUENTO", {"descuento_porcentaje": "5"}),
                      PrecioDescuentoPorcentual)
    with pytest.raises(ValueError):
        FabricaEstrategias.crear("NO_EXISTE")


def test_parametros_invalidos():
    with pytest.raises(ValueError):
        PrecioDescuentoPorcentual(150)
    with pytest.raises(ValueError):
        PrecioDinamico(0)
