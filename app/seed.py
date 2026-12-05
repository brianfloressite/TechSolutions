"""Datos iniciales de demostración.

Uso:  python -m app.seed            (crea tablas y carga datos si la BD está vacía)
      python -m app.seed --reset    (borra todo y vuelve a cargar)
"""
import sys

from app.extensions import db
from app.models import ROLES, Producto, Rol, Usuario

DESCRIPCION_ROLES = {
    "ADMIN": "Administra configuración: pasarelas y estrategia de precios",
    "GERENTE": "Accede a reportes completos y recibe alertas de stock",
    "CONTADOR": "Accede a reportes financieros completos",
    "COMPRAS": "Gestiona inventario y recibe alertas de stock",
    "VENDEDOR": "Registra y procesa pedidos",
}

USUARIOS = [
    ("admin", "Ana Administradora", "ADMIN"),
    ("gerente", "Gonzalo Gerente", "GERENTE"),
    ("contador", "Carla Contadora", "CONTADOR"),
    ("compras", "Carlos Compras", "COMPRAS"),
    ("vendedor", "Valeria Vendedora", "VENDEDOR"),
]

# sku, nombre, categoría, precio, stock, mínimo, demanda
PRODUCTOS = [
    ("LAP-001", "Laptop Lenovo ThinkPad E14", "Laptops", 3299.00, 12, 4, 70),
    ("LAP-002", "Laptop HP ProBook 440", "Laptops", 2899.00, 8, 3, 60),
    ("LAP-003", "Laptop ASUS VivoBook 15", "Laptops", 2199.00, 15, 5, 55),
    ("LAP-004", "Laptop Dell Latitude 3440", "Laptops", 3599.00, 5, 3, 65),
    ("LAP-005", "MacBook Air M2 13\"", "Laptops", 4999.00, 4, 2, 80),
    ("PER-001", "Mouse inalámbrico Logitech M185", "Periféricos", 49.90, 60, 15, 50),
    ("PER-002", "Teclado mecánico Redragon Kumara", "Periféricos", 189.00, 25, 8, 75),
    ("PER-003", "Monitor LG 24\" Full HD", "Periféricos", 599.00, 18, 5, 60),
    ("PER-004", "Monitor Samsung 27\" Curvo", "Periféricos", 899.00, 7, 4, 55),
    ("PER-005", "Webcam Logitech C920", "Periféricos", 349.00, 11, 5, 45),
    ("PER-006", "Audífonos HyperX Cloud II", "Periféricos", 399.00, 6, 5, 85),
    ("PER-007", "Impresora Epson EcoTank L3250", "Periféricos", 749.00, 9, 3, 50),
    ("RED-001", "Router TP-Link Archer C6", "Redes", 199.00, 20, 6, 40),
    ("RED-002", "Switch TP-Link 8 puertos Gigabit", "Redes", 129.00, 30, 8, 35),
    ("RED-003", "Access Point Ubiquiti U6 Lite", "Redes", 529.00, 6, 4, 50),
    ("RED-004", "Cable UTP Cat6 caja 305 m", "Redes", 459.00, 10, 3, 30),
    ("ALM-001", "SSD Kingston NV2 1TB", "Almacenamiento", 249.00, 40, 10, 70),
    ("ALM-002", "Disco externo Seagate 2TB", "Almacenamiento", 299.00, 22, 6, 45),
    ("ALM-003", "USB SanDisk Ultra 64GB", "Almacenamiento", 29.90, 120, 30, 40),
    ("ALM-004", "NAS Synology DS223j", "Almacenamiento", 1299.00, 3, 2, 35),
    ("SOF-001", "Microsoft 365 Empresa Básico (1 año)", "Software", 289.00, 100, 20, 60),
    ("SOF-002", "Antivirus ESET Endpoint (5 PC)", "Software", 459.00, 35, 10, 40),
    ("SOF-003", "Windows 11 Pro OEM", "Software", 799.00, 25, 5, 50),
    ("ACC-001", "Mochila para laptop Targus 15.6\"", "Accesorios", 159.00, 28, 8, 45),
    ("ACC-002", "Base refrigerante Cooler Master", "Accesorios", 119.00, 14, 5, 35),
    ("ACC-003", "Hub USB-C 7 en 1 Ugreen", "Accesorios", 179.00, 19, 6, 65),
    ("ACC-004", "Supresor de picos Forza 8 tomas", "Accesorios", 69.00, 45, 10, 30),
    ("ACC-005", "UPS Forza 1000VA", "Accesorios", 399.00, 6, 4, 55),
    ("POS-001", "Lector de código de barras Honeywell", "Punto de venta", 389.00, 9, 4, 50),
    ("POS-002", "Impresora térmica de tickets Epson", "Punto de venta", 899.00, 5, 3, 55),
    ("POS-003", "Gaveta de dinero metálica", "Punto de venta", 289.00, 7, 3, 30),
    ("POS-004", "Terminal POS táctil 15\"", "Punto de venta", 2499.00, 2, 2, 45),
]


def poblar(app=None) -> bool:
    """Carga datos si no existen usuarios. Devuelve True si cargó algo."""
    from flask import current_app
    app = app or current_app
    contenedor = app.extensions["contenedor"]
    if db.session.query(Usuario).first() is not None:
        contenedor.pago_service().sincronizar_pasarelas()
        contenedor.config_service().asegurar_valores_por_defecto()
        db.session.commit()
        return False

    roles = {}
    for nombre in ROLES:
        roles[nombre] = Rol(nombre=nombre, descripcion=DESCRIPCION_ROLES[nombre])
        db.session.add(roles[nombre])
    for username, nombre, rol in USUARIOS:
        u = Usuario(username=username, nombre=nombre, rol=roles[rol],
                    email=f"{username}@techsolutions.pe")
        u.set_password(f"{username}123")
        db.session.add(u)
    for sku, nombre, cat, precio, stock, minimo, demanda in PRODUCTOS:
        db.session.add(Producto(sku=sku, nombre=nombre, categoria=cat, precio_base=precio,
                                stock=stock, stock_minimo=minimo, demanda=demanda,
                                descripcion=f"{nombre} - categoría {cat}"))
    contenedor.config_service().asegurar_valores_por_defecto()
    contenedor.pago_service().sincronizar_pasarelas()
    db.session.commit()
    _pedidos_demo(contenedor)
    return True


def _pedidos_demo(contenedor):
    """Crea algunos pedidos usando los mismos comandos que la aplicación."""
    from app.patterns.command import (AplicarDescuentoComando, CrearPedidoComando,
                                      ProcesarPedidoComando)
    vendedor = db.session.query(Usuario).filter_by(username="vendedor").one()
    inv = contenedor.invocador
    srv = contenedor.pedido_service

    def pid(sku):
        return db.session.query(Producto).filter_by(sku=sku).one().id

    p1 = inv.ejecutar(CrearPedidoComando(srv(), vendedor.id, "Bodega Don Lucho",
                                         [{"producto_id": pid("POS-001"), "cantidad": 2},
                                          {"producto_id": pid("POS-002"), "cantidad": 1}],
                                         "987654321"))
    inv.ejecutar(ProcesarPedidoComando(srv(), vendedor.id, p1.id, "YAPE",
                                       {"celular": "987654321", "codigo_aprobacion": "123456"}))
    p2 = inv.ejecutar(CrearPedidoComando(srv(), vendedor.id, "Estudio Contable Ríos SAC",
                                         [{"producto_id": pid("LAP-001"), "cantidad": 3},
                                          {"producto_id": pid("SOF-001"), "cantidad": 3}],
                                         "contabilidad@rios.pe"))
    inv.ejecutar(AplicarDescuentoComando(srv(), vendedor.id, p2.id, 5))
    inv.ejecutar(ProcesarPedidoComando(srv(), vendedor.id, p2.id, "PAYPAL",
                                       {"email": "contabilidad@rios.pe"}))
    _historial_ventas(inv, srv, vendedor, pid)
    inv.ejecutar(CrearPedidoComando(srv(), vendedor.id, "Minimarket La Esquina",
                                    [{"producto_id": pid("PER-001"), "cantidad": 4},
                                     {"producto_id": pid("ACC-004"), "cantidad": 2}],
                                    "912345678"))


# cliente, días atrás, [(sku, cantidad)], pasarela, datos de pago
HISTORIAL = [
    ("Librería San Marcos", 12, [("ALM-003", 5), ("PER-001", 2)], "PLIN", {"celular": "912345678"}),
    ("Clínica Dental Sonríe", 10, [("SOF-001", 4), ("ACC-001", 2)], "PAYPAL", {"email": "admin@sonrie.pe"}),
    ("Taller Mecánico Ruiz", 8, [("RED-002", 2), ("ALM-001", 3)], "YAPE",
     {"celular": "998877665", "codigo_aprobacion": "654321"}),
    ("Ferretería El Tornillo", 6, [("PER-002", 2), ("PER-003", 1)], "PLIN", {"celular": "955443322"}),
    ("Colegio Los Andes", 4, [("PER-004", 1), ("SOF-003", 2)], "PAYPAL", {"email": "compras@losandes.edu.pe"}),
    ("Botica Salud Total", 2, [("POS-003", 1), ("ALM-003", 10), ("ALM-004", 2)], "YAPE",
     {"celular": "944556677", "codigo_aprobacion": "112233"}),
    ("Agencia Viajes Inka", 1, [("ACC-003", 2), ("PER-005", 1), ("PER-006", 2)], "PLIN", {"celular": "933221100"}),
]


def _historial_ventas(inv, srv, vendedor, pid):
    """Ventas procesadas en días anteriores para que el panel y los reportes muestren tendencia."""
    from datetime import datetime, timedelta

    from app.models import Pedido
    from app.patterns.command import CrearPedidoComando, ProcesarPedidoComando
    for cliente, dias, items, pasarela, datos in HISTORIAL:
        pedido = inv.ejecutar(CrearPedidoComando(
            srv(), vendedor.id, cliente,
            [{"producto_id": pid(sku), "cantidad": c} for sku, c in items], None))
        inv.ejecutar(ProcesarPedidoComando(srv(), vendedor.id, pedido.id, pasarela, datos))
        fecha = datetime.now().replace(hour=11, minute=0, second=0, microsecond=0) - timedelta(days=dias)
        db.session.get(Pedido, pedido.id).creado_en = fecha
    db.session.commit()


if __name__ == "__main__":  # pragma: no cover
    from app import create_app
    aplicacion = create_app(seed=False)
    with aplicacion.app_context():
        if "--reset" in sys.argv:
            db.drop_all()
            db.create_all()
        print("Datos cargados." if poblar(aplicacion) else "La base ya tenía datos; no se cargó nada.")
