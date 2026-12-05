from app.core.exceptions import ValidacionError
from app.patterns.command import (AplicarDescuentoComando, CancelarPedidoComando,
                                  CrearPedidoComando, ProcesarPedidoComando,
                                  RestaurarMementoComando)

from .base import ControladorBase


class PedidoController(ControladorBase):
    """Coordina los casos de uso de pedidos. Toda acción pasa por un Comando."""

    # Tabla de constructores: evita if/elif por tipo de acción (Polimorfismo)
    def _fabricas(self):
        return {
            "CREAR": lambda r, u, d: CrearPedidoComando(r, u, d.get("cliente", ""),
                                                        d.get("items", []),
                                                        d.get("cliente_contacto")),
            "PROCESAR": lambda r, u, d: ProcesarPedidoComando(r, u, self._id(d), d.get("pasarela", ""),
                                                              d.get("datos_pago", {})),
            "DESCUENTO": lambda r, u, d: AplicarDescuentoComando(r, u, self._id(d), d.get("porcentaje")),
            "CANCELAR": lambda r, u, d: CancelarPedidoComando(r, u, self._id(d)),
            "RESTAURAR": lambda r, u, d: RestaurarMementoComando(r, u, self._id(d),
                                                                 int(d.get("memento_id", 0)),
                                                                 self.c.caretaker()),
        }

    @staticmethod
    def _id(datos: dict) -> int:
        try:
            return int(datos["pedido_id"])
        except (KeyError, TypeError, ValueError):
            raise ValidacionError("Se requiere pedido_id.")

    def _comando(self, tipo: str, datos: dict, usuario):
        fabrica = self._fabricas().get((tipo or "").upper())
        if fabrica is None:
            raise ValidacionError(f"Acción desconocida: {tipo}")
        return fabrica(self.c.pedido_service(), usuario.id, datos)

    def _ejecutar(self, tipo, datos, usuario) -> dict:
        pedido = self.c.invocador.ejecutar(self._comando(tipo, datos, usuario))
        return pedido.to_dict()

    # ------------------------------------------------------------ casos de uso
    def crear(self, datos, usuario):
        return self._ejecutar("CREAR", datos, usuario)

    def procesar(self, pedido_id, datos, usuario):
        return self._ejecutar("PROCESAR", {**datos, "pedido_id": pedido_id}, usuario)

    def aplicar_descuento(self, pedido_id, datos, usuario):
        return self._ejecutar("DESCUENTO", {**datos, "pedido_id": pedido_id}, usuario)

    def cancelar(self, pedido_id, usuario):
        return self._ejecutar("CANCELAR", {"pedido_id": pedido_id}, usuario)

    def restaurar(self, pedido_id, memento_id, usuario):
        return self._ejecutar("RESTAURAR", {"pedido_id": pedido_id, "memento_id": memento_id}, usuario)

    def deshacer(self, pedido_id, usuario):
        pedido = self.c.invocador.deshacer_ultimo(pedido_id, self.c.pedido_service(), usuario.id)
        return pedido.to_dict()

    def listar(self, estado=None):
        return [p.to_dict(detalle=False) for p in self.c.pedido_service().listar(estado or None)]

    def detalle(self, pedido_id):
        pedido = self.c.pedido_service().obtener(pedido_id)
        return {**pedido.to_dict(),
                "pagos": [p.to_dict() for p in pedido.pagos],
                "historial": self.c.invocador.historial(pedido_id),
                "puntos_restauracion": self.c.caretaker().listar(pedido_id)}

    def historial(self):
        return self.c.invocador.historial()

    # ------------------------------------------------------------ cola
    def encolar(self, datos, usuario):
        cmd = self._comando(datos.get("accion"), datos, usuario)
        posicion = self.c.invocador.encolar(cmd)
        return {"posicion": posicion, "comando": cmd.to_dict(), "cola": self.c.invocador.pendientes()}

    def cola(self):
        return self.c.invocador.pendientes()

    def ejecutar_cola(self):
        return self.c.invocador.ejecutar_cola()

    def limpiar_cola(self):
        self.c.invocador.limpiar_cola()
        return []
