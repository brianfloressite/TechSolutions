from app.models import Configuracion

VALORES_POR_DEFECTO = {
    "estrategia_precio": ("ESTANDAR", "Estrategia de precios activa (ESTANDAR, DESCUENTO, DINAMICO)"),
    "descuento_porcentaje": ("10", "Porcentaje usado por la estrategia DESCUENTO"),
    "factor_temporada": ("1.0", "Multiplicador de temporada para la estrategia DINAMICO"),
    "sensibilidad_demanda": ("0.20", "Ajuste máximo por demanda (0.20 = ±20%)"),
    "tipo_cambio_usd": ("3.75", "Tipo de cambio PEN/USD usado por el adaptador PayPal"),
}


class ConfigService:
    """Lectura/escritura de parámetros del sistema (Experto en información)."""

    def __init__(self, session):
        self._session = session

    def asegurar_valores_por_defecto(self) -> None:
        for clave, (valor, desc) in VALORES_POR_DEFECTO.items():
            if self._session.get(Configuracion, clave) is None:
                self._session.add(Configuracion(clave=clave, valor=valor, descripcion=desc))

    def obtener(self, clave: str, defecto: str | None = None) -> str | None:
        fila = self._session.get(Configuracion, clave)
        if fila is not None:
            return fila.valor
        return VALORES_POR_DEFECTO.get(clave, (defecto,))[0] if defecto is None else defecto

    def establecer(self, clave: str, valor) -> None:
        fila = self._session.get(Configuracion, clave)
        if fila is None:
            fila = Configuracion(clave=clave, valor=str(valor),
                                 descripcion=VALORES_POR_DEFECTO.get(clave, ("", ""))[1])
            self._session.add(fila)
        else:
            fila.valor = str(valor)

    def todas(self) -> dict[str, str]:
        datos = {k: v for k, (v, _) in VALORES_POR_DEFECTO.items()}
        datos.update({f.clave: f.valor for f in self._session.query(Configuracion).all()})
        return datos
