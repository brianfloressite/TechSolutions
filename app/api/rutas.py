"""Capa de interfaz HTTP (REST). Solo traduce peticiones/respuestas y delega en
los controladores GRASP; no contiene reglas de negocio."""
from flask import Blueprint, g, jsonify, request

from app.controllers import (AuthController, CatalogoController, ConfiguracionController,
                             DashboardController,
                             InventarioController, NotificacionController, PedidoController,
                             ReporteController)
from app.models import ROL_ADMIN, ROL_COMPRAS, ROL_GERENTE, ROL_VENDEDOR

from .seguridad import cuerpo, requiere_login, requiere_roles, token_actual

api = Blueprint("api", __name__, url_prefix="/api")

auth_ctl = AuthController()
catalogo_ctl = CatalogoController()
pedido_ctl = PedidoController()
inventario_ctl = InventarioController()
notif_ctl = NotificacionController()
reporte_ctl = ReporteController()
config_ctl = ConfiguracionController()
dashboard_ctl = DashboardController()

ROLES_VENTAS = (ROL_ADMIN, ROL_GERENTE, ROL_VENDEDOR)
ROLES_INVENTARIO = (ROL_ADMIN, ROL_GERENTE, ROL_COMPRAS)


@api.get("/salud")
def salud():
    """Verifica la conexión con la base de datos (motor, versión y registros)."""
    return jsonify(dashboard_ctl.salud())


# ------------------------------------------------------------------ panel de inicio
@api.get("/dashboard")
@requiere_login
def dashboard():
    return jsonify(dashboard_ctl.resumen(g.usuario, token_actual()))


# ------------------------------------------------------------------ auth
@api.post("/auth/login")
def login():
    return jsonify(auth_ctl.login(cuerpo()))


@api.get("/auth/perfil")
@requiere_login
def perfil():
    return jsonify(g.usuario.to_dict())


# ------------------------------------------------------------------ catálogo (Iterator)
@api.get("/catalogo")
@requiere_login
def catalogo():
    return jsonify(catalogo_ctl.pagina(request.args))


@api.get("/catalogo/categorias")
@requiere_login
def categorias():
    return jsonify(catalogo_ctl.categorias())


# ------------------------------------------------------------------ pedidos (Command/Memento/State)
@api.get("/pedidos")
@requiere_roles(*ROLES_VENTAS)
def listar_pedidos():
    return jsonify(pedido_ctl.listar(request.args.get("estado")))


@api.post("/pedidos")
@requiere_roles(*ROLES_VENTAS)
def crear_pedido():
    return jsonify(pedido_ctl.crear(cuerpo(), g.usuario)), 201


@api.get("/pedidos/<int:pedido_id>")
@requiere_roles(*ROLES_VENTAS)
def detalle_pedido(pedido_id):
    return jsonify(pedido_ctl.detalle(pedido_id))


@api.post("/pedidos/<int:pedido_id>/procesar")
@requiere_roles(*ROLES_VENTAS)
def procesar_pedido(pedido_id):
    return jsonify(pedido_ctl.procesar(pedido_id, cuerpo(), g.usuario))


@api.post("/pedidos/<int:pedido_id>/descuento")
@requiere_roles(*ROLES_VENTAS)
def descuento_pedido(pedido_id):
    return jsonify(pedido_ctl.aplicar_descuento(pedido_id, cuerpo(), g.usuario))


@api.post("/pedidos/<int:pedido_id>/cancelar")
@requiere_roles(*ROLES_VENTAS)
def cancelar_pedido(pedido_id):
    return jsonify(pedido_ctl.cancelar(pedido_id, g.usuario))


@api.post("/pedidos/<int:pedido_id>/deshacer")
@requiere_roles(*ROLES_VENTAS)
def deshacer_pedido(pedido_id):
    return jsonify(pedido_ctl.deshacer(pedido_id, g.usuario))


@api.post("/pedidos/<int:pedido_id>/restaurar/<int:memento_id>")
@requiere_roles(*ROLES_VENTAS)
def restaurar_pedido(pedido_id, memento_id):
    return jsonify(pedido_ctl.restaurar(pedido_id, memento_id, g.usuario))


@api.get("/pedidos/historial")
@requiere_roles(*ROLES_VENTAS)
def historial_comandos():
    return jsonify(pedido_ctl.historial())


@api.get("/pedidos/cola")
@requiere_roles(*ROLES_VENTAS)
def ver_cola():
    return jsonify(pedido_ctl.cola())


@api.post("/pedidos/cola")
@requiere_roles(*ROLES_VENTAS)
def encolar():
    return jsonify(pedido_ctl.encolar(cuerpo(), g.usuario)), 201


@api.post("/pedidos/cola/ejecutar")
@requiere_roles(*ROLES_VENTAS)
def ejecutar_cola():
    return jsonify(pedido_ctl.ejecutar_cola())


@api.delete("/pedidos/cola")
@requiere_roles(*ROLES_VENTAS)
def limpiar_cola():
    return jsonify(pedido_ctl.limpiar_cola())


# ------------------------------------------------------------------ inventario (Observer)
@api.get("/inventario")
@requiere_roles(*ROLES_INVENTARIO)
def inventario():
    return jsonify(inventario_ctl.listar(request.args.get("bajo") in ("1", "true")))


@api.post("/inventario")
@requiere_roles(ROL_ADMIN, ROL_GERENTE)
def crear_producto():
    return jsonify(inventario_ctl.crear(cuerpo())), 201


@api.put("/inventario/<int:producto_id>")
@requiere_roles(ROL_ADMIN, ROL_GERENTE)
def actualizar_producto(producto_id):
    return jsonify(inventario_ctl.actualizar(producto_id, cuerpo()))


@api.post("/inventario/<int:producto_id>/ajuste")
@requiere_roles(*ROLES_INVENTARIO)
def ajustar_stock(producto_id):
    return jsonify(inventario_ctl.ajustar(producto_id, cuerpo()))


@api.put("/inventario/<int:producto_id>/minimo")
@requiere_roles(*ROLES_INVENTARIO)
def stock_minimo(producto_id):
    return jsonify(inventario_ctl.configurar_minimo(producto_id, cuerpo()))


@api.get("/notificaciones")
@requiere_login
def notificaciones():
    return jsonify(notif_ctl.listar(g.usuario, request.args.get("no_leidas") in ("1", "true")))


@api.post("/notificaciones/leidas")
@requiere_login
def marcar_leidas():
    return jsonify(notif_ctl.marcar_leidas(g.usuario, cuerpo()))


# ------------------------------------------------------------------ reportes (Proxy)
# Sin decorador: el Proxy valida la credencial y el rol por sí mismo (RF3).
@api.get("/reportes/resumen")
def reporte_resumen():
    return jsonify(reporte_ctl.resumen(token_actual(), request.args))


@api.get("/reportes/financiero")
def reporte_financiero():
    return jsonify(reporte_ctl.financiero(token_actual(), request.args))


@api.get("/reportes/auditoria")
@requiere_roles(ROL_ADMIN, ROL_GERENTE)
def auditoria():
    return jsonify(reporte_ctl.auditoria())


# ------------------------------------------------------------------ configuración (Adapter/Strategy)
@api.get("/pagos/pasarelas")
@requiere_login
def pasarelas_habilitadas():
    return jsonify(config_ctl.pasarelas(solo_habilitadas=True))


@api.get("/config/pasarelas")
@requiere_roles(ROL_ADMIN)
def pasarelas():
    return jsonify(config_ctl.pasarelas())


@api.put("/config/pasarelas/<codigo>")
@requiere_roles(ROL_ADMIN)
def cambiar_pasarela(codigo):
    return jsonify(config_ctl.cambiar_pasarela(codigo, cuerpo()))


@api.get("/config/estrategia-precios")
@requiere_login
def estrategia():
    return jsonify(config_ctl.estrategia())


@api.put("/config/estrategia-precios")
@requiere_roles(ROL_ADMIN)
def cambiar_estrategia():
    return jsonify(config_ctl.cambiar_estrategia(cuerpo()))


@api.get("/config/parametros")
@requiere_roles(ROL_ADMIN)
def parametros():
    return jsonify(config_ctl.parametros())
