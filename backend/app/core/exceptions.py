"""Excepciones de dominio.

Cada excepción conoce su código HTTP, así la capa API las traduce sin condicionales
(GRASP: Polimorfismo / Experto en información).
"""


class DomainError(Exception):
    status_code = 400
    codigo = "ERROR_DOMINIO"

    def __init__(self, mensaje: str):
        super().__init__(mensaje)
        self.mensaje = mensaje

    def to_dict(self) -> dict:
        return {"error": self.codigo, "mensaje": self.mensaje}


class ValidacionError(DomainError):
    codigo = "VALIDACION"


class NoEncontradoError(DomainError):
    status_code = 404
    codigo = "NO_ENCONTRADO"


class AutenticacionError(DomainError):
    status_code = 401
    codigo = "NO_AUTENTICADO"


class AccesoDenegadoError(DomainError):
    status_code = 403
    codigo = "ACCESO_DENEGADO"


class TransicionInvalidaError(DomainError):
    status_code = 409
    codigo = "TRANSICION_INVALIDA"


class StockInsuficienteError(DomainError):
    status_code = 409
    codigo = "STOCK_INSUFICIENTE"


class PagoError(DomainError):
    status_code = 402
    codigo = "PAGO_RECHAZADO"


class PasarelaDeshabilitadaError(DomainError):
    status_code = 409
    codigo = "PASARELA_DESHABILITADA"
