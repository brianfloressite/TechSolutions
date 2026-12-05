from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.exceptions import AutenticacionError
from app.models import Usuario


class TokenService:
    """Emite y valida tokens firmados (GRASP: Fabricación Pura)."""

    def __init__(self, secret: str, max_age: int):
        self._serializer = URLSafeTimedSerializer(secret, salt="techsolutions-auth")
        self._max_age = max_age

    def emitir(self, usuario: Usuario) -> str:
        return self._serializer.dumps({"uid": usuario.id, "rol": usuario.rol_nombre})

    def leer(self, token: str) -> dict:
        try:
            return self._serializer.loads(token, max_age=self._max_age)
        except SignatureExpired:
            raise AutenticacionError("La sesión expiró. Inicie sesión nuevamente.")
        except BadSignature:
            raise AutenticacionError("Credencial inválida.")


class AuthService:
    def __init__(self, session, tokens: TokenService):
        self._session = session
        self._tokens = tokens

    def login(self, username: str, password: str) -> tuple[str, Usuario]:
        usuario = self._session.query(Usuario).filter_by(username=(username or "").strip()).first()
        if usuario is None or not usuario.check_password(password or ""):
            raise AutenticacionError("Usuario o contraseña incorrectos.")
        if not usuario.activo:
            raise AutenticacionError("El usuario está inactivo.")
        return self._tokens.emitir(usuario), usuario

    def autenticar(self, token: str | None) -> Usuario:
        if not token:
            raise AutenticacionError("Debe iniciar sesión.")
        datos = self._tokens.leer(token)
        usuario = self._session.get(Usuario, datos.get("uid"))
        if usuario is None or not usuario.activo:
            raise AutenticacionError("Usuario no válido o inactivo.")
        return usuario
