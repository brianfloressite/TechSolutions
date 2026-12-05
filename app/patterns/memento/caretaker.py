"""Cuidador (Caretaker) de mementos de pedido.

Guarda y recupera ``PedidoMemento`` en la tabla ``mementos_pedido``. No inspecciona
ni modifica su contenido: solo lo serializa (GRASP: Fabricación Pura).
"""
from app.core.exceptions import NoEncontradoError
from app.models import MementoPedido

from .pedido_memento import PedidoMemento


class PedidoCaretaker:
    def __init__(self, session):
        self._session = session

    def guardar(self, pedido, etiqueta: str) -> MementoPedido:
        registro = MementoPedido(pedido_id=pedido.id, etiqueta=etiqueta,
                                 snapshot=pedido.crear_memento().to_json())
        self._session.add(registro)
        self._session.flush()
        return registro

    def obtener(self, memento_id: int, pedido_id: int | None = None) -> PedidoMemento:
        registro = self._session.get(MementoPedido, memento_id)
        if registro is None or (pedido_id is not None and registro.pedido_id != pedido_id):
            raise NoEncontradoError(f"No existe el punto de restauración #{memento_id} para este pedido.")
        return PedidoMemento.from_json(registro.snapshot)

    def listar(self, pedido_id: int) -> list[dict]:
        registros = (self._session.query(MementoPedido)
                     .filter_by(pedido_id=pedido_id).order_by(MementoPedido.id.desc()).all())
        return [{"id": r.id, "etiqueta": r.etiqueta,
                 "creado_en": r.creado_en.isoformat(timespec="seconds"),
                 **PedidoMemento.from_json(r.snapshot).resumen()} for r in registros]
