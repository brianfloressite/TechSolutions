"""Patrón MEMENTO — instantánea inmutable del estado de un pedido.

* Originador: ``Pedido`` (crear_memento / restaurar).
* Memento:    ``PedidoMemento`` (dataclass congelada; nadie puede alterarla).
* Cuidador:   ``PedidoCaretaker`` (app/patterns/memento/caretaker.py), que la
  guarda en la tabla ``mementos_pedido`` sin conocer su contenido.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class ItemSnapshot:
    producto_id: int
    cantidad: int
    precio_unitario: float


@dataclass(frozen=True)
class PedidoMemento:
    pedido_id: int
    estado: str
    descuento_pct: float
    metodo_pago: str | None
    items: tuple[ItemSnapshot, ...]
    tomado_en: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, texto: str) -> "PedidoMemento":
        data = json.loads(texto)
        data["items"] = tuple(ItemSnapshot(**i) for i in data["items"])
        return cls(**data)

    def resumen(self) -> dict:
        subtotal = sum(i.cantidad * i.precio_unitario for i in self.items)
        total = subtotal * (1 - self.descuento_pct / 100)
        return {
            "estado": self.estado,
            "descuento_pct": self.descuento_pct,
            "metodo_pago": self.metodo_pago,
            "unidades": sum(i.cantidad for i in self.items),
            "total": round(total, 2),
        }
