from .otros_controllers import (AuthController, CatalogoController, ConfiguracionController,
                                InventarioController, NotificacionController, ReporteController)
from .dashboard_controller import DashboardController
from .pedido_controller import PedidoController

__all__ = ["AuthController", "DashboardController", "CatalogoController", "ConfiguracionController",
           "InventarioController", "NotificacionController", "PedidoController",
           "ReporteController"]
