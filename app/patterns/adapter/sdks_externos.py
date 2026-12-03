"""SDKs de terceros SIMULADOS (Adaptees).

Representan las librerías reales de cada pasarela y, a propósito, tienen
interfaces INCOMPATIBLES entre sí: distinta moneda, unidades, tipos de
parámetros y formatos de respuesta. El resto del sistema nunca las usa
directamente; solo lo hacen los adaptadores.

En producción estas clases se reemplazarían por los SDK/HTTP clients oficiales
sin tocar ninguna otra parte del código.
"""
import json
import re
import uuid


class PayPalSDK:
    """Trabaja en USD, montos como texto con 2 decimales y respuestas tipo dict."""

    def create_payment(self, total: str, currency: str, payer_email: str,
                       description: str) -> dict:
        if currency != "USD":
            return {"state": "failed", "reason": "CURRENCY_NOT_SUPPORTED"}
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", payer_email or ""):
            return {"state": "failed", "reason": "INVALID_PAYER_EMAIL"}
        if float(total) <= 0:
            return {"state": "failed", "reason": "INVALID_AMOUNT"}
        return {
            "id": f"PAYID-{uuid.uuid4().hex[:16].upper()}",
            "state": "approved",
            "transactions": [{"amount": {"total": total, "currency": currency},
                              "description": description}],
        }

    def refund_sale(self, sale_id: str, amount: str) -> dict:
        return {"id": f"REF-{uuid.uuid4().hex[:10].upper()}", "sale_id": sale_id,
                "state": "completed", "amount": amount}


class YapeAPI:
    """Cobra en céntimos (int), exige celular peruano y un código de aprobación de 6 dígitos.
    Devuelve una tupla (aprobado, id_operacion_o_error)."""

    def solicitar_cobro(self, numero_celular: str, monto_centimos: int,
                        codigo_aprobacion: str) -> tuple[bool, str]:
        if not re.fullmatch(r"9\d{8}", numero_celular or ""):
            return False, "CELULAR_INVALIDO"
        if not re.fullmatch(r"\d{6}", codigo_aprobacion or ""):
            return False, "CODIGO_APROBACION_INVALIDO"
        if monto_centimos <= 0 or monto_centimos > 50_000 * 100:
            return False, "MONTO_FUERA_DE_LIMITE"
        return True, f"YP{uuid.uuid4().int % 10**10:010d}"

    def anular_cobro(self, id_operacion: str) -> bool:
        return id_operacion.startswith("YP")


class PlinClient:
    """Recibe y responde cadenas JSON (estilo API REST de bancos)."""

    def execute_transfer(self, json_payload: str) -> str:
        data = json.loads(json_payload)
        if not re.fullmatch(r"9\d{8}", str(data.get("phone", ""))):
            return json.dumps({"code": "E01", "message": "Teléfono no afiliado a Plin"})
        if float(data.get("amount", 0)) <= 0:
            return json.dumps({"code": "E02", "message": "Monto inválido"})
        return json.dumps({"code": "00", "message": "OK",
                           "transactionId": f"PLIN-{uuid.uuid4().hex[:12].upper()}"})

    def reverse(self, json_payload: str) -> str:
        data = json.loads(json_payload)
        return json.dumps({"code": "00", "reversed": data.get("transactionId")})
