"""Patrón ITERATOR — recorrido del catálogo con filtros y paginación (RF11, RF12).

* Agregado abstracto:  ``ColeccionProductos``
* Agregados concretos: ``CatalogoBD`` (consulta SQL perezosa por lotes) y
  ``CatalogoMemoria`` (lista en memoria).
* Iteradores:          ``IteradorProductos`` (elemento a elemento, carga por lotes)
                       ``IteradorPaginado`` (página a página).

El cliente recorre productos sin saber si vienen de una lista, de SQLAlchemy o
de otra fuente: la estructura interna nunca se expone.
"""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Iterator

ORDENES = ("nombre", "-nombre", "precio", "-precio", "stock", "-stock", "categoria")


@dataclass(frozen=True)
class FiltroCatalogo:
    texto: str | None = None
    categoria: str | None = None
    precio_min: float | None = None
    precio_max: float | None = None
    solo_disponibles: bool = False
    orden: str = "nombre"

    def __post_init__(self):
        if self.orden not in ORDENES:
            object.__setattr__(self, "orden", "nombre")

    def acepta(self, p: Any) -> bool:
        if not getattr(p, "activo", True):
            return False
        if self.texto:
            t = self.texto.lower()
            if t not in p.nombre.lower() and t not in p.sku.lower() \
                    and t not in (p.descripcion or "").lower():
                return False
        if self.categoria and p.categoria != self.categoria:
            return False
        if self.precio_min is not None and p.precio_base < self.precio_min:
            return False
        if self.precio_max is not None and p.precio_base > self.precio_max:
            return False
        if self.solo_disponibles and p.stock <= 0:
            return False
        return True


@dataclass
class Pagina:
    items: list
    numero: int
    tamano: int
    total: int

    @property
    def total_paginas(self) -> int:
        return max(1, math.ceil(self.total / self.tamano)) if self.tamano else 1

    @property
    def tiene_siguiente(self) -> bool:
        return self.numero < self.total_paginas

    @property
    def tiene_anterior(self) -> bool:
        return self.numero > 1


class IteradorProductos(Iterator):
    """Recorre producto a producto, pidiendo al agregado lotes de ``lote`` elementos."""

    def __init__(self, obtener: Callable[[int, int], list], lote: int = 50):
        self._obtener = obtener
        self._lote = lote
        self._buffer: list = []
        self._offset = 0
        self._agotado = False

    def _cargar(self):
        if self._agotado:
            return
        self._buffer = self._obtener(self._offset, self._lote)
        self._offset += len(self._buffer)
        if len(self._buffer) < self._lote:
            self._agotado = True

    def tiene_siguiente(self) -> bool:
        if not self._buffer:
            self._cargar()
        return bool(self._buffer)

    def __next__(self):
        if not self.tiene_siguiente():
            raise StopIteration
        return self._buffer.pop(0)

    def __iter__(self):
        return self


class IteradorPaginado:
    """Navega por páginas: primera(), siguiente(), anterior(), ir_a(n)."""

    def __init__(self, obtener: Callable[[int, int], list], contar: Callable[[], int],
                 tamano: int = 10):
        self._obtener = obtener
        self._contar = contar
        self.tamano = max(1, min(int(tamano), 100))
        self._actual = 0
        self._total: int | None = None

    @property
    def total(self) -> int:
        if self._total is None:
            self._total = self._contar()
        return self._total

    @property
    def total_paginas(self) -> int:
        return max(1, math.ceil(self.total / self.tamano))

    def ir_a(self, numero: int) -> Pagina:
        numero = max(1, min(int(numero), self.total_paginas))
        self._actual = numero
        items = self._obtener((numero - 1) * self.tamano, self.tamano)
        return Pagina(items, numero, self.tamano, self.total)

    def primera(self) -> Pagina:
        return self.ir_a(1)

    def tiene_siguiente(self) -> bool:
        return self._actual < self.total_paginas

    def siguiente(self) -> Pagina:
        if not self.tiene_siguiente():
            raise StopIteration
        return self.ir_a(self._actual + 1)

    def anterior(self) -> Pagina:
        return self.ir_a(self._actual - 1)

    def __iter__(self):
        self._actual = 0
        while self.tiene_siguiente():
            yield self.siguiente()


class ColeccionProductos(ABC):
    """Agregado: sabe crear iteradores, pero no expone cómo guarda los productos."""

    @abstractmethod
    def _obtener(self, filtro: FiltroCatalogo, offset: int, limite: int) -> list: ...

    @abstractmethod
    def _contar(self, filtro: FiltroCatalogo) -> int: ...

    @abstractmethod
    def categorias(self) -> list[str]: ...

    def crear_iterador(self, filtro: FiltroCatalogo | None = None, lote: int = 50) -> IteradorProductos:
        filtro = filtro or FiltroCatalogo()
        return IteradorProductos(lambda o, l: self._obtener(filtro, o, l), lote)

    def crear_iterador_paginado(self, filtro: FiltroCatalogo | None = None,
                                tamano: int = 10) -> IteradorPaginado:
        filtro = filtro or FiltroCatalogo()
        return IteradorPaginado(lambda o, l: self._obtener(filtro, o, l),
                                lambda: self._contar(filtro), tamano)

    def __iter__(self):
        return self.crear_iterador()


def _clave_orden(orden: str):
    campo = orden.lstrip("-")
    mapa = {"precio": "precio_base"}
    return mapa.get(campo, campo), orden.startswith("-")


class CatalogoMemoria(ColeccionProductos):
    def __init__(self, productos: list):
        self.__productos = list(productos)   # privado: no se expone

    def _filtrados(self, filtro):
        campo, desc = _clave_orden(filtro.orden)
        datos = [p for p in self.__productos if filtro.acepta(p)]
        return sorted(datos, key=lambda p: getattr(p, campo), reverse=desc)

    def _obtener(self, filtro, offset, limite):
        return self._filtrados(filtro)[offset:offset + limite]

    def _contar(self, filtro):
        return len(self._filtrados(filtro))

    def categorias(self):
        return sorted({p.categoria for p in self.__productos})


class CatalogoBD(ColeccionProductos):
    """Agregado respaldado por la base de datos: cada página es una consulta LIMIT/OFFSET."""

    def __init__(self, session, modelo):
        self.__session = session
        self.__modelo = modelo

    def _query(self, filtro: FiltroCatalogo):
        from sqlalchemy import or_
        M = self.__modelo
        q = self.__session.query(M).filter(M.activo.is_(True))
        if filtro.texto:
            like = f"%{filtro.texto}%"
            q = q.filter(or_(M.nombre.ilike(like), M.sku.ilike(like), M.descripcion.ilike(like)))
        if filtro.categoria:
            q = q.filter(M.categoria == filtro.categoria)
        if filtro.precio_min is not None:
            q = q.filter(M.precio_base >= filtro.precio_min)
        if filtro.precio_max is not None:
            q = q.filter(M.precio_base <= filtro.precio_max)
        if filtro.solo_disponibles:
            q = q.filter(M.stock > 0)
        return q

    def _obtener(self, filtro, offset, limite):
        campo, desc = _clave_orden(filtro.orden)
        col = getattr(self.__modelo, campo)
        return (self._query(filtro).order_by(col.desc() if desc else col.asc(), self.__modelo.id)
                .offset(offset).limit(limite).all())

    def _contar(self, filtro):
        return self._query(filtro).count()

    def categorias(self):
        M = self.__modelo
        filas = self.__session.query(M.categoria).filter(M.activo.is_(True)).distinct().all()
        return sorted(f[0] for f in filas)
