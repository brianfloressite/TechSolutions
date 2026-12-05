"""Adaptadores concretos: traducen la interfaz común a la de cada SDK."""
import json

from .procesador_pago import CampoPago, ProcesadorPago, ResultadoPago
from .registro import registrar_pasarela
from .sdks_externos import PayPalSDK, PlinClient, YapeAPI


@registrar_pasarela("PAYPAL")
class PayPalAdapter(ProcesadorPago):
    nombre = "PayPal"
    campos = (CampoPago("email", "Correo PayPal", "email", "cliente@correo.com"),)

    def __init__(self, opciones: dict | None = None, sdk: PayPalSDK | None = None):
        opciones = opciones or {}
        self._sdk = sdk or PayPalSDK()
        self._tipo_cambio = float(opciones.get("tipo_cambio_usd", 3.75))

    def cobrar(self, monto_soles, concepto, datos):
        monto_usd = f"{monto_soles / self._tipo_cambio:.2f}"          # PEN -> USD como texto
        respuesta = self._sdk.create_payment(monto_usd, "USD", datos.get("email", ""), concepto)
        if respuesta.get("state") != "approved":
            return ResultadoPago(False, self.codigo, monto_soles,
                                 mensaje=f"PayPal rechazó el pago ({respuesta.get('reason')})")
        return ResultadoPago(True, self.codigo, monto_soles, respuesta["id"],
                             f"Pago aprobado por USD {monto_usd}",
                             {"monto_usd": monto_usd, "tipo_cambio": self._tipo_cambio})

    def reembolsar(self, referencia, monto_soles):
        r = self._sdk.refund_sale(referencia, f"{monto_soles / self._tipo_cambio:.2f}")
        return r.get("state") == "completed"


@registrar_pasarela("YAPE")
class YapeAdapter(ProcesadorPago):
    nombre = "Yape"
    campos = (CampoPago("celular", "Celular Yape", "tel", "987654321"),
              CampoPago("codigo_aprobacion", "Código de aprobación (6 dígitos)", "text", "123456"))

    def __init__(self, opciones: dict | None = None, api: YapeAPI | None = None):
        self._api = api or YapeAPI()

    def cobrar(self, monto_soles, concepto, datos):
        centimos = int(round(monto_soles * 100))                       # PEN -> céntimos
        ok, valor = self._api.solicitar_cobro(datos.get("celular", ""), centimos,
                                              datos.get("codigo_aprobacion", ""))
        if not ok:
            return ResultadoPago(False, self.codigo, monto_soles,
                                 mensaje=f"Yape rechazó el cobro ({valor})")
        return ResultadoPago(True, self.codigo, monto_soles, valor, "Cobro Yape aprobado")

    def reembolsar(self, referencia, monto_soles):
        return self._api.anular_cobro(referencia)


@registrar_pasarela("PLIN")
class PlinAdapter(ProcesadorPago):
    nombre = "Plin"
    campos = (CampoPago("celular", "Celular Plin", "tel", "912345678"),)

    def __init__(self, opciones: dict | None = None, client: PlinClient | None = None):
        self._client = client or PlinClient()

    def cobrar(self, monto_soles, concepto, datos):
        payload = json.dumps({"phone": datos.get("celular", ""), "amount": round(monto_soles, 2),
                              "currency": "PEN", "concept": concepto})
        respuesta = json.loads(self._client.execute_transfer(payload))  # str JSON -> dict
        if respuesta.get("code") != "00":
            return ResultadoPago(False, self.codigo, monto_soles,
                                 mensaje=f"Plin rechazó la transferencia ({respuesta.get('message')})")
        return ResultadoPago(True, self.codigo, monto_soles, respuesta["transactionId"],
                             "Transferencia Plin aprobada")

    def reembolsar(self, referencia, monto_soles):
        r = json.loads(self._client.reverse(json.dumps({"transactionId": referencia})))
        return r.get("code") == "00"
