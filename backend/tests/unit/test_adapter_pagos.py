"""Patrón Adapter: interfaces incompatibles detrás de ProcesadorPago."""
import json

import pytest

from app.patterns.adapter import (PayPalAdapter, PlinAdapter, ProcesadorPago, RegistroPasarelas,
                                  ResultadoPago, YapeAdapter, registrar_pasarela)
from app.patterns.adapter.sdks_externos import PayPalSDK, YapeAPI


class EspiaPayPal(PayPalSDK):
    def __init__(self):
        self.llamadas = []

    def create_payment(self, total, currency, payer_email, description):
        self.llamadas.append((total, currency))
        return super().create_payment(total, currency, payer_email, description)


class EspiaYape(YapeAPI):
    def __init__(self):
        self.montos = []

    def solicitar_cobro(self, numero_celular, monto_centimos, codigo_aprobacion):
        self.montos.append(monto_centimos)
        return super().solicitar_cobro(numero_celular, monto_centimos, codigo_aprobacion)


def test_todos_los_adaptadores_cumplen_la_interfaz_comun():
    for procesador in RegistroPasarelas().todas():
        assert isinstance(procesador, ProcesadorPago)
    assert {"PAYPAL", "YAPE", "PLIN"} <= set(RegistroPasarelas.codigos())


def test_paypal_convierte_soles_a_dolares_en_texto():
    sdk = EspiaPayPal()
    r = PayPalAdapter({"tipo_cambio_usd": 3.75}, sdk=sdk).cobrar(375.0, "x", {"email": "a@b.pe"})
    assert r.exitoso and r.referencia.startswith("PAYID-")
    assert sdk.llamadas == [("100.00", "USD")]


def test_yape_envia_centimos_enteros():
    api = EspiaYape()
    r = YapeAdapter(api=api).cobrar(12.35, "x", {"celular": "987654321", "codigo_aprobacion": "123456"})
    assert r.exitoso and api.montos == [1235]


def test_plin_traduce_json_y_devuelve_resultado_uniforme():
    r = PlinAdapter().cobrar(50, "x", {"celular": "912345678"})
    assert isinstance(r, ResultadoPago) and r.exitoso and r.referencia.startswith("PLIN-")


@pytest.mark.parametrize("adaptador,datos", [
    (PayPalAdapter(), {"email": "no-es-correo"}),
    (YapeAdapter(), {"celular": "123", "codigo_aprobacion": "123456"}),
    (YapeAdapter(), {"celular": "987654321", "codigo_aprobacion": "12"}),
    (PlinAdapter(), {"celular": "000"}),
])
def test_rechazos_se_reportan_igual_en_todas_las_pasarelas(adaptador, datos):
    r = adaptador.cobrar(100, "x", datos)
    assert r.exitoso is False and r.referencia is None and r.mensaje


def test_reembolso_por_interfaz_comun():
    for proc, datos in ((PayPalAdapter(), {"email": "a@b.pe"}),
                        (YapeAdapter(), {"celular": "987654321", "codigo_aprobacion": "111111"}),
                        (PlinAdapter(), {"celular": "912345678"})):
        r = proc.cobrar(10, "x", datos)
        assert proc.reembolsar(r.referencia, 10) is True


def test_nueva_pasarela_se_integra_sin_modificar_codigo_cliente():
    @registrar_pasarela("FAKEPAY")
    class FakePayAdapter(ProcesadorPago):
        nombre = "FakePay"

        def cobrar(self, monto_soles, concepto, datos):
            return ResultadoPago(True, self.codigo, monto_soles, "FK-1")

        def reembolsar(self, referencia, monto_soles):
            return True

    from app.patterns.adapter import registro
    try:
        assert RegistroPasarelas.existe("FAKEPAY")
        assert RegistroPasarelas().crear("FAKEPAY").cobrar(1, "x", {}).referencia == "FK-1"
    finally:
        registro._REGISTRO.pop("FAKEPAY", None)


def test_sdk_paypal_rechaza_moneda_distinta_a_usd():
    assert PayPalSDK().create_payment("10.00", "PEN", "a@b.pe", "x")["state"] == "failed"
    assert json.loads(PlinAdapter()._client.execute_transfer('{"phone": "1", "amount": 1}'))["code"] == "E01"
