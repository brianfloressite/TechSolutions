"""Observadores concretos que persisten notificaciones para un rol."""
from app.models import Notificacion, Rol, Usuario
from app.patterns.observer import EventoStock, ObservadorStock


class NotificadorPorRol(ObservadorStock):
    """Crea una notificación para cada usuario activo del rol indicado (RF5)."""

    def __init__(self, rol: str, session_provider):
        self.rol = rol
        self._session = session_provider

    def actualizar(self, evento: EventoStock) -> None:
        session = self._session()
        usuarios = (session.query(Usuario).join(Rol)
                    .filter(Rol.nombre == self.rol, Usuario.activo.is_(True)).all())
        for u in usuarios:
            session.add(Notificacion(usuario_id=u.id, producto_id=evento.producto_id,
                                     tipo=evento.tipo, mensaje=evento.mensaje))

    def __repr__(self):
        return f"NotificadorPorRol({self.rol})"
