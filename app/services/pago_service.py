from app.core.exceptions import NoEncontradoError, PagoError, PasarelaDeshabilitadaError
from app.models import PasarelaPago
from app.patterns.adapter import RegistroPasarelas, ResultadoPago

from .config_service import ConfigService


class PagoService:
    """Cliente del patrón Adapter: trabaja solo con la interfaz ProcesadorPago."""

    def __init__(self, session, config: ConfigService):
        self._session = session
        self._config = config

    def _registro(self) -> RegistroPasarelas:
        return RegistroPasarelas(self._config.todas())

    # ---------------------------------------------------- configuración (RF2)
    def sincronizar_pasarelas(self) -> None:
        """Crea en BD las pasarelas registradas que aún no existan."""
        existentes = {p.codigo for p in self._session.query(PasarelaPago).all()}
        for procesador in self._registro().todas():
            if procesador.codigo not in existentes:
                self._session.add(PasarelaPago(codigo=procesador.codigo,
                                               nombre=procesador.nombre, habilitada=True))

    def listar(self, solo_habilitadas: bool = False) -> list[dict]:
        registro = self._registro()
        q = self._session.query(PasarelaPago).order_by(PasarelaPago.id)
        if solo_habilitadas:
            q = q.filter(PasarelaPago.habilitada.is_(True))
        salida = []
        for fila in q.all():
            if registro.existe(fila.codigo):
                salida.append({**fila.to_dict(), **registro.crear(fila.codigo).descripcion()})
        return salida

    def cambiar_estado(self, codigo: str, habilitada: bool) -> dict:
        fila = self._session.query(PasarelaPago).filter_by(codigo=codigo).first()
        if fila is None:
            raise NoEncontradoError(f"Pasarela {codigo} no existe.")
        fila.habilitada = bool(habilitada)
        return fila.to_dict()

    # ---------------------------------------------------- operaciones (RF1)
    def cobrar(self, codigo: str, monto: float, concepto: str, datos: dict) -> ResultadoPago:
        fila = self._session.query(PasarelaPago).filter_by(codigo=codigo).first()
        if fila is None or not self._registro().existe(codigo):
            raise NoEncontradoError(f"Pasarela {codigo} no existe.")
        if not fila.habilitada:
            raise PasarelaDeshabilitadaError(f"La pasarela {fila.nombre} está deshabilitada.")
        resultado = self._registro().crear(codigo).cobrar(monto, concepto, datos or {})
        if not resultado.exitoso:
            raise PagoError(resultado.mensaje)
        return resultado

    def revertir_pagos(self, pedido) -> None:
        registro = self._registro()
        for pago in pedido.pagos:
            if pago.estado == "APROBADO":
                registro.crear(pago.pasarela).reembolsar(pago.referencia, pago.monto)
                pago.estado = "REVERTIDO"
                pago.mensaje = "Reembolsado"

    def reactivar_ultimo_pago(self, pedido) -> None:
        revertidos = [p for p in pedido.pagos if p.estado == "REVERTIDO"]
        if revertidos:
            ultimo = max(revertidos, key=lambda p: p.id)
            ultimo.estado = "APROBADO"
            ultimo.mensaje = "Reactivado por restauración del pedido"
