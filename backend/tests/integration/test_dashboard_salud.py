"""Panel de inicio y verificación de la base de datos."""
from app.models import Pedido


def test_salud_informa_motor_y_registros(client):
    r = client.get("/api/salud")
    assert r.status_code == 200
    datos = r.json
    assert datos["estado"] == "ok"
    assert datos["base_datos"]["motor"] in {"sqlite", "mysql", "postgresql"}
    assert datos["registros"]["productos"] == 32 and datos["registros"]["usuarios"] == 5


def test_dashboard_requiere_sesion(client):
    assert client.get("/api/dashboard").status_code == 401


def test_dashboard_gerente_recibe_montos_por_el_proxy(client, auth):
    d = client.get("/api/dashboard", headers=auth("gerente")).json
    assert d["financiero"] is not None
    serie = d["financiero"]["ventas_por_dia"]
    assert len(serie) == d["periodo"]["dias"] == 14            # serie continua, días sin venta en 0
    assert round(sum(x["monto"] for x in serie), 2) == d["financiero"]["ingresos_netos"]
    assert d["inventario"]["productos"] == 32
    assert set(d["pasarelas_activas"]) == {"PayPal", "Yape", "Plin"}


def test_dashboard_vendedor_no_recibe_montos(client, auth, app):
    d = client.get("/api/dashboard", headers=auth("vendedor")).json
    assert d["financiero"] is None                              # Proxy: sin montos para Vendedor
    assert d["ventas"]["total_pedidos"] >= 1                    # resumen sí permitido


def test_dashboard_reporta_stock_bajo(client, auth, contenedor):
    h = auth("compras")
    antes = client.get("/api/dashboard", headers=h).json["inventario"]["stock_bajo"]
    prod = client.get("/api/inventario", headers=h).json[0]
    client.put(f"/api/inventario/{prod['id']}/minimo", json={"stock_minimo": prod["stock"] + 5}, headers=h)
    despues = client.get("/api/dashboard", headers=h).json["inventario"]
    assert despues["stock_bajo"] == antes + (0 if prod["stock_bajo"] else 1)
    assert any(c["id"] == prod["id"] for c in despues["criticos"]) or despues["stock_bajo"] > 5
