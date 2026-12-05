from app.core.exceptions import ValidacionError
from app.patterns.strategy import ContextoPrecios, EstrategiaPrecio, FabricaEstrategias

from .config_service import ConfigService


class PrecioService:
    """Selecciona la estrategia activa desde la configuración (RF10)."""

    def __init__(self, config: ConfigService):
        self._config = config

    def estrategia_actual(self) -> EstrategiaPrecio:
        cfg = self._config.todas()
        return FabricaEstrategias.crear(cfg["estrategia_precio"], cfg)

    def contexto(self) -> ContextoPrecios:
        return ContextoPrecios(self.estrategia_actual())

    def cambiar_estrategia(self, codigo: str, parametros: dict | None = None) -> EstrategiaPrecio:
        if not FabricaEstrategias.existe(codigo):
            raise ValidacionError(f"Estrategia desconocida: {codigo}")
        parametros = parametros or {}
        cfg = {**self._config.todas(), **{k: str(v) for k, v in parametros.items()}}
        try:
            estrategia = FabricaEstrategias.crear(codigo, cfg)   # valida parámetros
        except (ValueError, TypeError) as exc:
            raise ValidacionError(str(exc)) from exc
        self._config.establecer("estrategia_precio", codigo)
        for clave in ("descuento_porcentaje", "factor_temporada", "sensibilidad_demanda"):
            if clave in parametros:
                self._config.establecer(clave, parametros[clave])
        return estrategia

    @staticmethod
    def disponibles() -> list[dict]:
        return FabricaEstrategias.disponibles()
