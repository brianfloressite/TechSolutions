"""Pruebas de la API REST (controladores GRASP + seguridad)."""
from app.seed import HISTORIAL


def test_login_y_perfil(client, auth):
    h = auth("admin")
    assert client.get("/api/auth/perfil", headers=h).json["rol"] == "ADMIN"
    assert client.post("/api/auth/login", json={"username": "admin", "password": "x"}).status_code == 401
    assert client.get("/api/auth/perfil").status_code == 401


def test_catalogo_paginado_con_filtros(client, auth):
    h = auth("vendedor")
    r = client.get("/api/catalogo?tamano=5&pagina=1", headers=h).json
    assert r["total"] == 32 and r["total_paginas"] == 7 and len(r["items"]) == 5
    assert "precio_final" in r["items"][0]
    r = client.get("/api/catalogo?categoria=Laptops&orden=-precio", headers=h).json
    assert r["total"] == 5 and r["items"][0]["sku"] == "LAP-005"
    assert "Laptops" in client.get("/api/catalogo/categorias", headers=h).json


def test_flujo_pedido_por_api(client, auth):
    h = auth("vendedor")
    r = client.post("/api/pedidos", headers=h,
                    json={"cliente": "API SAC", "items": [{"producto_id": 1, "cantidad": 1}]})
    assert r.status_code == 201
    pid = r.json["id"]
    assert client.post(f"/api/pedidos/{pid}/descuento", headers=h,
                       json={"porcentaje": 10}).json["descuento_pct"] == 10
    r = client.post(f"/api/pedidos/{pid}/procesar", headers=h,
                    json={"pasarela": "PLIN", "datos_pago": {"celular": "912345678"}})
    assert r.json["estado"] == "PROCESADO" and r.json["acciones_permitidas"] == ["cancelar"]
    r = client.post(f"/api/pedidos/{pid}/descuento", headers=h, json={"porcentaje": 5})
    assert r.status_code == 409
    det = client.get(f"/api/pedidos/{pid}", headers=h).json
    assert [x["comando"] for x in det["historial"]] == ["PROCESAR", "DESCUENTO", "CREAR"]
    assert len(det["puntos_restauracion"]) == 3
    r = client.post(f"/api/pedidos/{pid}/deshacer", headers=h)
    assert r.json["estado"] == "PENDIENTE"
    primero = det["puntos_restauracion"][-1]["id"]
    r = client.post(f"/api/pedidos/{pid}/restaurar/{primero}", headers=h)
    assert r.json["descuento_pct"] == 0


def test_cola_por_api(client, auth):
    h = auth("vendedor")
    client.post("/api/pedidos/cola", headers=h,
                json={"accion": "CREAR", "cliente": "Q", "items": [{"producto_id": 2, "cantidad": 1}]})
    client.post("/api/pedidos/cola", headers=h, json={"accion": "CANCELAR", "pedido_id": 3})
    assert len(client.get("/api/pedidos/cola", headers=h).json) == 2
    res = client.post("/api/pedidos/cola/ejecutar", headers=h).json
    assert all(r["ok"] for r in res)


def test_roles_en_endpoints(client, auth):
    assert client.get("/api/pedidos", headers=auth("contador")).status_code == 403
    assert client.get("/api/config/pasarelas", headers=auth("gerente")).status_code == 403
    assert client.get("/api/inventario", headers=auth("compras")).status_code == 200


def test_reportes_protegidos_por_proxy(client, auth):
    assert client.get("/api/reportes/financiero").status_code == 401
    assert client.get("/api/reportes/financiero", headers=auth("vendedor")).status_code == 403
    assert client.get("/api/reportes/financiero", headers=auth("admin")).status_code == 403
    r = client.get("/api/reportes/financiero", headers=auth("contador"))
    assert r.status_code == 200 and r.json["pedidos_procesados"] == 2 + len(HISTORIAL)
    assert client.get("/api/reportes/financiero", headers=auth("gerente")).json["desde_cache"] is True
    assert client.get("/api/reportes/resumen", headers=auth("vendedor")).json["total_pedidos"] == 3 + len(HISTORIAL)
    aud = client.get("/api/reportes/auditoria", headers=auth("gerente")).json
    assert any(a["permitido"] is False for a in aud)


def test_cache_se_invalida_al_cambiar_pedidos(client, auth):
    g, v = auth("gerente"), auth("vendedor")
    antes = client.get("/api/reportes/financiero", headers=g).json["pedidos_pendientes"]
    client.post("/api/pedidos", headers=v, json={"cliente": "Nuevo",
                                                 "items": [{"producto_id": 3, "cantidad": 1}]})
    r = client.get("/api/reportes/financiero", headers=g).json
    assert r["desde_cache"] is False and r["pedidos_pendientes"] == antes + 1


def test_configuracion_pasarelas_y_estrategia(client, auth):
    a, v = auth("admin"), auth("vendedor")
    client.put("/api/config/pasarelas/PAYPAL", headers=a, json={"habilitada": False})
    codigos = [p["codigo"] for p in client.get("/api/pagos/pasarelas", headers=v).json]
    assert "PAYPAL" not in codigos and "YAPE" in codigos
    r = client.put("/api/config/estrategia-precios", headers=a,
                   json={"codigo": "DINAMICO", "parametros": {"factor_temporada": 1.1}})
    assert r.json["actual"]["codigo"] == "DINAMICO"
    item = client.get("/api/catalogo?q=LAP-001", headers=v).json["items"][0]
    assert item["precio_final"] == round(3299 * 1.08 * 1.1, 2)          # demanda 70 -> +8%
    assert client.put("/api/config/estrategia-precios", headers=a,
                      json={"codigo": "X"}).status_code == 400


def test_inventario_minimo_y_notificaciones(client, auth):
    c = auth("compras")
    r = client.put("/api/inventario/1/minimo", headers=c, json={"stock_minimo": 50})
    assert r.json["stock_bajo"] is True
    n = client.get("/api/notificaciones", headers=c).json
    assert n["no_leidas"] >= 1
    client.post("/api/notificaciones/leidas", headers=c, json={})
    assert client.get("/api/notificaciones", headers=c).json["no_leidas"] == 0
    assert client.post("/api/inventario/1/ajuste", headers=c, json={"cantidad": -9999}).status_code == 409
