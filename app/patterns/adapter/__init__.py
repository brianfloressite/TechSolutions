from .procesador_pago import CampoPago, ProcesadorPago, ResultadoPago
from .registro import RegistroPasarelas, registrar_pasarela
from . import adaptadores  # noqa: F401  (registra PayPal, Yape y Plin)
from .adaptadores import PayPalAdapter, PlinAdapter, YapeAdapter

__all__ = ["ProcesadorPago", "ResultadoPago", "CampoPago", "RegistroPasarelas",
           "registrar_pasarela", "PayPalAdapter", "YapeAdapter", "PlinAdapter"]
