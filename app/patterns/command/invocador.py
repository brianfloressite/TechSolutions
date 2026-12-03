"""Invocador de comandos de pedido.

Responsabilidades: ejecutar comandos de forma transaccional, tomar el memento de
respaldo, registrar el historial, mantener una **cola** de solicitudes y
deshacer la última acción de un pedido.
"""
from __future__ import annotations

from collections import deque
from typing import Callable

from app.core.exceptions import DomainError, NoEncontradoError
from app.models import HistorialComando

from .comandos import COMANDOS, ComandoPedido


class InvocadorPedidos:
    def __init__(self, session, caretaker_factory: Callable, al_cambiar: Callable[[], None] | None = None):
        self._session = session
        self._caretaker_factory = caretaker_factory
        self._al_cambiar = al_cambiar or (lambda: None)
        self._cola: deque[ComandoPedido] = deque()

    # ------------------------------------------------------------ ejecución
    def ejecutar(self, cmd: ComandoPedido):
        caretaker = self._caretaker_factory()
        try:
            respaldo = None
            if cmd.requiere_respaldo:
                pedido_previo = cmd.receptor.obtener(cmd.pedido_id)
                respaldo = caretaker.guardar(pedido_previo, f"Antes de {cmd.codigo.lower()}")
            pedido = cmd.ejecutar()
            if not cmd.requiere_respaldo:
                caretaker.guardar(pedido, "Pedido creado (estado inicial)")
            self._session.add(HistorialComando(
                pedido_id=pedido.id, comando=cmd.codigo, descripcion=cmd.descripcion(),
                usuario_id=cmd.usuario_id, memento_id=respaldo.id if respaldo else None))
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        self._al_cambiar()
        return pedido

    # ------------------------------------------------------------ cola
    def encolar(self, cmd: ComandoPedido) -> int:
        self._cola.append(cmd)
        return len(self._cola)

    def pendientes(self) -> list[dict]:
        return [c.to_dict() for c in self._cola]

    def limpiar_cola(self) -> None:
        self._cola.clear()

    def ejecutar_cola(self) -> list[dict]:
        resultados = []
        while self._cola:
            cmd = self._cola.popleft()
            try:
                pedido = self.ejecutar(cmd)
                resultados.append({**cmd.to_dict(), "pedido_id": pedido.id, "ok": True,
                                   "estado": pedido.estado})
            except DomainError as exc:
                resultados.append({**cmd.to_dict(), "ok": False, "error": exc.mensaje})
        return resultados

    # ------------------------------------------------------------ deshacer
    def deshacer_ultimo(self, pedido_id: int, receptor, usuario_id: int | None = None):
        ultimo = (self._session.query(HistorialComando)
                  .filter(HistorialComando.pedido_id == pedido_id,
                          HistorialComando.deshecho.is_(False),
                          HistorialComando.comando.in_(list(COMANDOS)))
                  .order_by(HistorialComando.id.desc()).first())
        if ultimo is None:
            raise NoEncontradoError("No hay acciones para deshacer en este pedido.")
        caretaker = self._caretaker_factory()
        try:
            pedido = COMANDOS[ultimo.comando].deshacer(receptor, ultimo, caretaker)
            ultimo.deshecho = True
            self._session.add(HistorialComando(
                pedido_id=pedido_id, comando="DESHACER", usuario_id=usuario_id,
                descripcion=f"Deshacer: {ultimo.descripcion}"))
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        self._al_cambiar()
        return pedido

    def historial(self, pedido_id: int | None = None, limite: int = 100) -> list[dict]:
        q = self._session.query(HistorialComando)
        if pedido_id is not None:
            q = q.filter(HistorialComando.pedido_id == pedido_id)
        return [h.to_dict() for h in q.order_by(HistorialComando.id.desc()).limit(limite)]
