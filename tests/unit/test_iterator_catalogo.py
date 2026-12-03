"""Patrón Iterator: recorrido con filtros y paginación sin exponer la colección."""
import pytest

from app.patterns.iterator import CatalogoMemoria, FiltroCatalogo


@pytest.fixture()
def catalogo(producto_falso):
    productos = [producto_falso(nombre=f"Producto {i:02d}", precio_base=10 * i,
                                categoria="A" if i % 2 else "B", stock=i % 4)
                 for i in range(1, 24)]
    productos.append(producto_falso(nombre="Inactivo", activo=False))
    return CatalogoMemoria(productos)


def test_iterador_recorre_todos_los_activos_en_orden(catalogo):
    nombres = [p.nombre for p in catalogo]
    assert len(nombres) == 23 and nombres == sorted(nombres)


def test_iterador_carga_por_lotes_y_es_perezoso(catalogo):
    it = catalogo.crear_iterador(lote=5)
    primero = next(it)
    assert primero.nombre == "Producto 01" and it.tiene_siguiente()
    assert len(list(it)) == 22


def test_paginacion(catalogo):
    it = catalogo.crear_iterador_paginado(tamano=10)
    p1 = it.primera()
    assert (p1.numero, len(p1.items), p1.total, p1.total_paginas) == (1, 10, 23, 3)
    assert p1.tiene_siguiente and not p1.tiene_anterior
    p3 = it.siguiente() and it.siguiente()
    assert p3.numero == 3 and len(p3.items) == 3 and not p3.tiene_siguiente
    with pytest.raises(StopIteration):
        it.siguiente()
    assert it.anterior().numero == 2


def test_iterar_paginas_con_for(catalogo):
    paginas = list(catalogo.crear_iterador_paginado(tamano=7))
    assert [len(p.items) for p in paginas] == [7, 7, 7, 2]


def test_ir_a_pagina_fuera_de_rango_se_ajusta(catalogo):
    it = catalogo.crear_iterador_paginado(tamano=10)
    assert it.ir_a(99).numero == 3 and it.ir_a(-1).numero == 1


@pytest.mark.parametrize("filtro,esperados", [
    (FiltroCatalogo(categoria="A"), 12),
    (FiltroCatalogo(texto="producto 1"), 10),
    (FiltroCatalogo(precio_min=100, precio_max=150), 6),
    (FiltroCatalogo(solo_disponibles=True), 18),
])
def test_filtros(catalogo, filtro, esperados):
    assert catalogo.crear_iterador_paginado(filtro, tamano=50).total == esperados


def test_orden_descendente_por_precio(catalogo):
    pagina = catalogo.crear_iterador_paginado(FiltroCatalogo(orden="-precio"), 3).primera()
    assert [p.precio_base for p in pagina.items] == [230, 220, 210]


def test_la_coleccion_no_expone_su_estructura(catalogo):
    assert not hasattr(catalogo, "productos")
    assert not any(isinstance(v, list) for k, v in vars(catalogo).items() if not k.startswith("_"))
