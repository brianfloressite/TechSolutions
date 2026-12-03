"""Contenedor de dependencias (GRASP: Fabricación Pura / Indirección).

Es el único lugar donde se ensamblan los objetos: qué observadores escuchan al
inventario, qué caché usa el proxy, qué callback invalida reportes cuando el
invocador cambia pedidos, etc. El resto de clases reciben sus colaboradores por
constructor y no los crean (bajo acoplamiento, fácil de probar).
"""
from app.extensions import db
from app.models import Producto
from app.patterns.command import InvocadorPedidos
from app.patterns.iterator import CatalogoBD
from app.patterns.memento.caretaker import PedidoCaretaker
from app.patterns.observer import GestorInventario, ObservadorLog
from app.patterns.proxy import CacheReportes, ProxyReportes
from app.services import (AuditorReportesBD, AuthService, ConfigService, InventarioService,
                          NotificacionService, NotificadorPorRol, PagoService, PedidoService,
                          PrecioService, ServicioReportesReal, TokenService)

ROLES_NOTIFICADOS = ("GERENTE", "COMPRAS")


class Contenedor:
    def __init__(self, config):
        self.tokens = TokenService(config["SECRET_KEY"], config["TOKEN_MAX_AGE"])
        self.cache_reportes = CacheReportes(config["REPORT_CACHE_TTL"])

        # Observer: el sujeto y sus suscriptores se ensamblan aquí
        self.gestor_inventario = GestorInventario()
        for rol in ROLES_NOTIFICADOS:
            self.gestor_inventario.suscribir(NotificadorPorRol(rol, lambda: db.session))
        self.observador_log = ObservadorLog()
        self.gestor_inventario.suscribir(self.observador_log)

        # Command: invocador único (mantiene la cola de solicitudes)
        self.invocador = InvocadorPedidos(db.session, self.caretaker,
                                          al_cambiar=self.cache_reportes.invalidar)

    # ---- fábricas de servicios (usan la sesión del request actual) ----
    @property
    def session(self):
        return db.session

    def caretaker(self) -> PedidoCaretaker:
        return PedidoCaretaker(db.session)

    def config_service(self) -> ConfigService:
        return ConfigService(db.session)

    def precio_service(self) -> PrecioService:
        return PrecioService(self.config_service())

    def pago_service(self) -> PagoService:
        return PagoService(db.session, self.config_service())

    def pedido_service(self) -> PedidoService:
        return PedidoService(db.session, self.gestor_inventario, self.pago_service(),
                             self.precio_service())

    def inventario_service(self) -> InventarioService:
        return InventarioService(db.session, self.gestor_inventario)

    def notificacion_service(self) -> NotificacionService:
        return NotificacionService(db.session)

    def auth_service(self) -> AuthService:
        return AuthService(db.session, self.tokens)

    def catalogo(self) -> CatalogoBD:
        return CatalogoBD(db.session, Producto)

    def auditor_reportes(self) -> AuditorReportesBD:
        return AuditorReportesBD(db.session)

    def proxy_reportes(self, credencial: str | None) -> ProxyReportes:
        return ProxyReportes(credencial, self.auth_service(),
                             lambda: ServicioReportesReal(db.session),
                             self.cache_reportes, self.auditor_reportes())
