---
title: "Plataforma de Gestión Empresarial TechSolutions"
subtitle: "Documento de sustentación técnica · Patrones de Diseño de Software · Evaluación final"
abstract: |
  | | |
  |---|---|
  | **Curso** | Patrones de Diseño de Software |
  | **Integrantes** | Brayan Flores Badillo |
  | **Repositorio** | https://github.com/brianfloressite/techsolutions |
  | **Prototipo Figma** | Diseño: https://www.figma.com/design/2Mv3nqkR12qZH6MO3Lnwgi · Prototipo: https://www.figma.com/proto/2Mv3nqkR12qZH6MO3Lnwgi |
  | **Diagramas UML (Lucidchart)** | https://lucid.app/lucidchart/6e024925-6aa7-498a-8240-52c818344651/edit?invitationId=inv_c6dec9fa-b219-4f04-995e-fe4ca1f14a0d |
  | **Tecnologías** | Backend: Python 3.12 · Flask 3 · SQLAlchemy 2 · Frontend: HTML/CSS/JavaScript · BD: MySQL 8 · Pruebas: pytest · Playwright |
  | **Fecha** | Diciembre 2026 |
---



# 1. Descripción del proyecto

TechSolutions S.A. necesita una plataforma web que integre en un solo sistema la gestión de
**ventas, inventario, pagos y reportes financieros** para pymes peruanas. El caso plantea siete
problemas: pasarelas de pago incompatibles, reportes financieros sin control de acceso, pérdida
de ventas por falta de alertas de stock, pedidos sin historial ni reversión, políticas de precios
rígidas, catálogos lentos de recorrer y ausencia de "deshacer" en operaciones críticas.

La solución es una **aplicación web funcional** compuesta por tres partes independientes: un
**backend** REST en Python (Flask + SQLAlchemy, carpeta `backend/`), un **frontend** web de una sola
página (carpeta `frontend/`, se ejecuta por separado y consume la API) y una **base de datos MySQL 8**
(carpeta `database/`). Cada problema se resolvió con el patrón de
diseño solicitado y la distribución de responsabilidades sigue los patrones **GRASP**.

## 1.1 Análisis de necesidades por tipo de usuario

| Rol | Necesidad principal | Funcionalidad que la atiende |
|---|---|---|
| Vendedor | Registrar y cobrar pedidos rápido, corregir errores | Catálogo paginado, carrito, cobro multipasarela, deshacer/restaurar, cola de comandos |
| Gerente | Ver resultados del negocio y reponer a tiempo | Reporte financiero completo, alertas de stock bajo, auditoría de accesos |
| Contador | Información financiera confiable y protegida | Reporte financiero completo (solo su rol y Gerente) |
| Compras | Saber qué reponer | Notificaciones de stock bajo, stock mínimo por producto, ajustes de stock |
| Administrador | Adaptar el sistema al negocio | Habilitar/deshabilitar pasarelas, elegir estrategia de precios |
| Todos | Saber qué atender al entrar | Panel de inicio por rol: indicadores, tendencia de ventas, stock crítico y configuración activa |

## 1.2 Requisitos funcionales y patrón aplicado

| RF | Descripción resumida | Patrón | Ubicación en el código |
|---|---|---|---|
| RF1 | Integrar PayPal, Yape y Plin con un adaptador común | Adapter | `app/patterns/adapter/` |
| RF2 | Habilitar/deshabilitar pasarelas | Adapter + configuración | `PagoService`, pantalla *Configuración* |
| RF3 | Proteger reportes validando credenciales y roles | Proxy | `app/patterns/proxy/reportes.py` |
| RF4 | Solo Gerente o Contador ven el reporte completo | Proxy | `ROLES_REPORTE_COMPLETO` |
| RF5 | Notificar a Gerente y Compras por stock bajo | Observer | `GestorInventario`, `NotificadorPorRol` |
| RF6 | Stock mínimo configurable por producto | Observer | `configurar_stock_minimo` |
| RF7 | Acciones de pedido como comandos con historial | Command | `app/patterns/command/` |
| RF8 | Revertir un pedido a un estado anterior | Memento | `PedidoMemento`, `PedidoCaretaker` |
| RF9 | Precio estándar, con descuento y dinámico | Strategy | `app/patterns/strategy/precios.py` |
| RF10 | Cambiar la estrategia desde la configuración | Strategy | `PrecioService.cambiar_estrategia` |
| RF11 | Recorrer el catálogo con paginación y filtros | Iterator | `app/patterns/iterator/catalogo.py` |
| RF12 | Mostrar productos sin exponer la colección | Iterator | `ColeccionProductos` |
| — | Ciclo de vida del pedido (adicional) | State | `app/patterns/state/estados_pedido.py` |

# 2. Arquitectura y configuración del entorno

![Arquitectura en capas](img/01_arquitectura.png){width=33%}

La aplicación se organiza en capas con dependencias en un solo sentido:

1. **Frontend** (`frontend/`): HTML, CSS y JavaScript sin frameworks. `api.js` es la única puerta
   hacia el servidor; `app.js` solo presenta datos y envía eventos; `config.js` define la dirección
   de la API, de modo que el frontend se ejecuta como proyecto aparte (puerto 5500 o nginx).
2. **API REST** (`app/api/`): traduce HTTP ↔ Python, valida token y rol con decoradores y convierte
   excepciones de dominio en códigos HTTP.
3. **Controladores GRASP** (`app/controllers/`): reciben cada evento del sistema y lo delegan.
4. **Patrones y servicios** (`app/patterns/`, `app/services/`): toda la lógica de negocio.
5. **Persistencia** (`app/models/`): SQLAlchemy sobre **MySQL 8**; el motor se elige con
   `DATABASE_URL` (también funciona con SQLite, PostgreSQL o SQL Server sin cambiar código).
   `GET /api/salud` informa el motor, la versión y el número de registros, y sirve para verificar
   la conexión.

Un **contenedor de dependencias** (`app/container.py`) es el único lugar donde se ensamblan los
objetos: qué observadores escuchan al inventario, qué caché usa el proxy y qué acción ejecuta el
invocador cuando cambian los pedidos.

## 2.1 Entorno de desarrollo

| Elemento | Elección | Motivo |
|---|---|---|
| Lenguaje | Python 3.12 (compatible 3.10–3.13) | Sintaxis clara para expresar los patrones; `abc` y `dataclasses` para interfaces y objetos inmutables |
| Framework web | Flask 3 | Ligero, permite estructurar capas sin imponer una arquitectura |
| ORM | SQLAlchemy 2 + Flask-SQLAlchemy | Independencia del motor (SQLite, MySQL, PostgreSQL, SQL Server) |
| Base de datos | MySQL 8 (InnoDB, utf8mb4) | Motor relacional libre y transaccional (InnoDB); el script `database/crear_bd.sql` crea base y usuario |
| Pruebas | pytest + pytest-cov · Playwright | Unitarias e integración (en SQLite y en MySQL) y recorrido de tareas en el navegador |
| Despliegue | Docker Compose (MySQL + backend + nginx) | Levanta los tres componentes con un comando |
| Integración continua | GitHub Actions | Ejecuta las pruebas en cada *push*, también contra un MySQL real |
| Control de versiones | Git + GitHub | Historial de commits por etapa |
| Diagramas | Mermaid (fuentes en `docs/uml/`) + Lucidchart | Versionables junto al código y editables en un solo documento de Lucid |

El proyecto se puede ejecutar de tres formas (detalle en el `README.md` y en `GUIA_RAPIDA.md`):

| Forma | Para quién | Pasos |
|---|---|---|
| Doble clic (Windows) | Usuario sin conocimientos técnicos | `INSTALAR.bat` (una vez) → `INICIAR.bat` → se abre http://localhost:5500 |
| Manual | Desarrollador | MySQL + `backend` (`python run.py`, puerto 5000) + `frontend` (`python -m http.server 5500`) |
| Docker | Despliegue | `docker compose up --build` → frontend http://localhost:8080 |

```bash
# 1) Base de datos MySQL
mysql -u root -p < database/crear_bd.sql          # PowerShell: Get-Content database\crear_bd.sql | mysql -u root -p
# 2) Backend (API REST)
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                               # Windows: copy .env.example .env
python run.py                                      # http://localhost:5000/api/salud
# 3) Frontend (otra terminal)
cd frontend && python -m http.server 5500          # http://localhost:5500
# Pruebas
cd backend && pytest --cov=app
```

Validación realizada: con la base `techsolutions` en MySQL (MariaDB 10.11 compatible) la API crea
las 12 tablas y los datos de demostración, `/api/salud` responde
`{"motor": "mysql", "registros": {"usuarios": 5, "productos": 32, "pedidos": 10}}` y el frontend,
servido en el puerto 5500, inicia sesión y opera contra la API (CORS configurado con `CORS_ORIGINS`).

## 2.2 Modelo de datos

![Modelo entidad–relación](img/10_modelo_datos.png){width=92%}

Doce tablas. Destacan `mementos_pedido` (instantáneas JSON de pedidos), `historial_comandos`
(bitácora de comandos con referencia al memento de respaldo), `notificaciones` (resultado del
Observer) y `auditoria_reportes` (bitácora del Proxy). El script `database/schema_mysql.sql` se
genera desde los modelos con `scripts/exportar_sql.py`, por lo que siempre coincide con el código.

# 3. Patrones de diseño estructurales

## 3.1 Adapter — integración de pasarelas de pago (RF1, RF2)

**Problema.** Cada pasarela tiene una interfaz distinta: PayPal trabaja en **dólares** con montos
como **texto** y responde un diccionario; Yape cobra en **céntimos enteros**, exige celular y código
de aprobación y responde una **tupla**; Plin recibe y devuelve **cadenas JSON**. Si el código de
pedidos usara estas librerías directamente, tendría que conocer las tres formas y cambiar con cada
pasarela nueva.

**Solución.** Se define la interfaz objetivo `ProcesadorPago` (`cobrar(monto_soles, concepto, datos)`
→ `ResultadoPago`, `reembolsar(referencia, monto)`). Tres adaptadores traducen esa interfaz a cada
SDK (*adaptee*). El cliente, `PagoService`, solo conoce la interfaz.

![Diagrama de clases – Adapter](img/02_adapter.png){width=92%}

```python
@registrar_pasarela("YAPE")
class YapeAdapter(ProcesadorPago):
    def cobrar(self, monto_soles, concepto, datos):
        centimos = int(round(monto_soles * 100))                 # PEN -> céntimos
        ok, valor = self._api.solicitar_cobro(datos["celular"], centimos,
                                              datos["codigo_aprobacion"])
        if not ok:
            return ResultadoPago(False, self.codigo, monto_soles, mensaje=f"Yape rechazó ({valor})")
        return ResultadoPago(True, self.codigo, monto_soles, valor, "Cobro Yape aprobado")
```

**Nivel estratégico.** Los adaptadores se registran solos con el decorador `@registrar_pasarela`
en un `RegistroPasarelas`. Agregar *Mercado Pago* consiste en crear un archivo con su adaptador:
`PagoService`, los controladores y el frontend **no se modifican** (el formulario de pago se arma
con los `campos` que declara cada adaptador, y la pasarela nueva aparece sola en el panel de
configuración gracias a `sincronizar_pasarelas`). Hay una prueba que lo demuestra:
`test_nueva_pasarela_se_integra_sin_modificar_codigo_cliente`.

**RF2.** La tabla `pasarelas_pago` guarda el estado habilitado; `PagoService.cobrar` rechaza con
`PasarelaDeshabilitadaError` una pasarela apagada y `/api/pagos/pasarelas` solo devuelve las activas.

## 3.2 Proxy — acceso protegido a reportes financieros (RF3, RF4)

**Problema.** Los reportes contienen información sensible y su cálculo recorre todos los pedidos
(consultas costosas). Se necesita controlar quién accede sin ensuciar el servicio de reportes con
lógica de seguridad.

**Solución.** `ProxyReportes` implementa la misma interfaz `ServicioReportes` que el servicio real y
es lo único que recibe el controlador. Es un **proxy inteligente** con cuatro responsabilidades:

| Responsabilidad | Implementación |
|---|---|
| **Protección** | Valida la credencial (token firmado) con `AuthService` y el rol: reporte completo solo para `GERENTE` y `CONTADOR`; el resumen sin montos, para cualquier usuario autenticado |
| **Carga perezosa** | `ServicioReportesReal` se instancia solo ante la primera petición autorizada (`_servicio_real()`); una petición denegada nunca crea el objeto real |
| **Caché** | `CacheReportes` con expiración (TTL configurable, 60 s por defecto); el `InvocadorPedidos` la invalida cada vez que cambia un pedido |
| **Auditoría** | Cada intento (permitido o denegado, desde caché o no) se guarda en `auditoria_reportes` |

![Diagrama de clases – Proxy](img/03_proxy.png){width=92%}

```python
def reporte_financiero(self, rango):
    usuario = self._usuario_autorizado("FINANCIERO", ("GERENTE", "CONTADOR"))  # protección
    return self._con_cache(usuario, "FINANCIERO", rango,
                           lambda real: real.reporte_financiero(rango))      # caché + lazy
```

La ruta `/api/reportes/financiero` **no** tiene decorador de seguridad a propósito: es el Proxy quien
valida credenciales (RF3). Las pruebas `test_otros_roles_son_rechazados_sin_crear_el_servicio_real`,
`test_carga_perezosa` y `test_cache_evita_recalcular_y_expira` verifican cada capacidad.

# 4. Patrones de diseño de comportamiento

## 4.1 Command — acciones de pedido encapsuladas (RF7)

Cada acción (`CREAR`, `DESCUENTO`, `PROCESAR`, `CANCELAR`, `RESTAURAR`) es un objeto
`ComandoPedido` que contiene el receptor (`PedidoService`) y todos sus parámetros. El
`InvocadorPedidos`:

* ejecuta el comando dentro de una transacción (si falla, `rollback` y no queda rastro);
* antes de ejecutar toma un **memento de respaldo** del pedido;
* registra la ejecución en `historial_comandos` (quién, qué, cuándo y con qué respaldo);
* mantiene una **cola** de solicitudes: los comandos pueden encolarse y ejecutarse luego en lote
  (`/api/pedidos/cola`), con resultado individual por comando;
* deshace la última acción de un pedido de forma **polimórfica**: cada clase de comando define su
  `deshacer` (por defecto restaurar el memento; `CrearPedidoComando` lo redefine como anulación).

![Diagrama de clases – Command y Memento](img/05_command_memento.png){width=95%}

## 4.2 Memento — reversión de pedidos (RF8)

* **Originador:** `Pedido` (`crear_memento()` / `restaurar(m)`).
* **Memento:** `PedidoMemento`, `dataclass(frozen=True)`: inmutable, nadie puede alterarlo.
* **Cuidador:** `PedidoCaretaker` lo serializa en `mementos_pedido` sin inspeccionarlo.

La restauración no solo copia campos: `PedidoService.restaurar` **reconcilia el inventario**
(si el pedido vuelve de CANCELADO a PENDIENTE, vuelve a reservar stock, y viceversa) y los **pagos**
(revierte o reactiva el cobro). La restauración también es un comando, por lo que **se puede deshacer**.

## 4.3 State — ciclo de vida del pedido (adicional)

La rúbrica pide que "el objeto altere su comportamiento cuando su estado interno cambia". El
pedido delega `procesar`, `cancelar` y `aplicar_descuento` en su objeto estado; no existe ningún
`if estado == ...`. Cada estado expone además sus `acciones` permitidas, que la interfaz usa para
mostrar solo los botones válidos.

![Diagrama de estados del pedido](img/08_estados_pedido.png){width=60%}

## 4.4 Observer — alertas de stock bajo (RF5, RF6)

`GestorInventario` (sujeto) es el **único** punto que modifica stock. Cuando un ajuste deja un
producto por debajo de su `stock_minimo`, emite un `EventoStock` a todos sus observadores. El
contenedor suscribe `NotificadorPorRol("GERENTE")`, `NotificadorPorRol("COMPRAS")` y un
`ObservadorLog`. El sujeto solo conoce la interfaz `ObservadorStock` (dependencia uno a muchos con
bajo acoplamiento): agregar un aviso por correo es suscribir una clase nueva. El stock mínimo es un
campo por producto editable desde *Inventario* (RF6); si al subirlo el producto queda en falta,
también se notifica.

![Diagrama de clases – Observer](img/04_observer.png){width=85%}

## 4.5 Strategy — políticas de precios (RF9, RF10)

| Estrategia | Fórmula |
|---|---|
| `PrecioEstandar` | precio base |
| `PrecioDescuentoPorcentual` | base × (1 − %/100) |
| `PrecioDinamico` | base × (1 + (demanda − 50)/50 × sensibilidad) × factor de temporada |

`FabricaEstrategias` construye la estrategia a partir de la configuración guardada. El catálogo y
la creación de pedidos llaman a `contexto.precio(producto)` sin saber qué estrategia está activa.
El administrador la cambia desde *Configuración* y el efecto es inmediato en el catálogo; cada
pedido guarda la estrategia con que fue tarifado.

![Diagrama de clases – Strategy](img/06_strategy.png){width=85%}

## 4.6 Iterator — catálogo de productos (RF11, RF12)

`ColeccionProductos` es el agregado; ofrece `crear_iterador()` (recorrido elemento a elemento,
cargando por **lotes**) y `crear_iterador_paginado()` (navegación `primera / siguiente / anterior /
ir_a`). Hay dos agregados concretos intercambiables: `CatalogoBD` (cada página es una consulta
`LIMIT/OFFSET` con filtros en SQL, eficiente con catálogos grandes) y `CatalogoMemoria`. La
colección interna es privada (`self.__productos`, `self.__session`); el controlador solo recibe
objetos `Pagina`.

![Diagrama de clases – Iterator](img/07_iterator.png){width=85%}

## 4.7 Integración de los patrones en un caso de uso

El flujo *procesar pago* muestra la colaboración de Command, Memento, State, Adapter y Proxy
(invalidación de caché):

![Secuencia – procesar pedido](img/09_secuencia_procesar.png){width=95%}

# 5. Patrones GRASP

| Patrón GRASP | Aplicación concreta |
|---|---|
| **Controlador** | `PedidoController`, `CatalogoController`, `InventarioController`, `ReporteController`, `ConfiguracionController` reciben todos los eventos del sistema desde la API y los delegan. Las rutas no tienen lógica de negocio y los controladores no tienen reglas: solo coordinan. |
| **Experto en información** | `Pedido` calcula `subtotal`, `total` y `unidades_reservadas`; `Producto` sabe si tiene `stock_bajo()`; `Usuario` valida su clave y su rol; cada excepción conoce su código HTTP. |
| **Creador** | `Pedido.agregar_item()` crea sus `DetallePedido` (los contiene y tiene los datos para inicializarlos); `ColeccionProductos` crea sus iteradores; `Pedido` crea sus mementos. |
| **Alta cohesión** | Cada clase tiene un propósito único: `PedidoCaretaker` solo guarda mementos, `CacheReportes` solo cachea, `TokenService` solo firma tokens, `GestorInventario` solo modifica stock y avisa. |
| **Bajo acoplamiento** | Las clases reciben sus colaboradores por constructor (inyección de dependencias desde `Contenedor`); el sujeto Observer no conoce a los notificadores; los servicios no conocen Flask. Por eso los patrones se prueban con dobles sin base de datos. |
| **Polimorfismo** | Estados, estrategias, adaptadores, comandos (`deshacer` propio) y la tabla de fábricas de `PedidoController._fabricas()` reemplazan cadenas `if/elif`. |
| **Fabricación pura** | `Contenedor`, `RegistroPasarelas`, `FabricaEstrategias`, `PedidoCaretaker`, `AuditorReportesBD`, `TokenService`: clases que no existen en el dominio pero mantienen la cohesión. |
| **Indirección** | `GestorInventario` entre producto y notificadores; `InvocadorPedidos` entre controlador y receptor; `ProxyReportes` entre controlador y servicio real. |
| **Variaciones protegidas** | Interfaces estables (`ProcesadorPago`, `EstrategiaPrecio`, `ObservadorStock`, `ServicioReportes`, `EstadoPedido`) protegen al resto del sistema de nuevas pasarelas, precios, canales de aviso o estados. El motor de base de datos varía solo con `DATABASE_URL`. |

# 6. Diseño y funcionalidades principales

Las pantallas implementadas siguen los wireframes y el prototipo interactivo de Figma
(https://www.figma.com/design/2Mv3nqkR12qZH6MO3Lnwgi). El archivo tiene una página de wireframes de
baja fidelidad, una de pantallas de alta fidelidad y una de componentes reutilizables (ítems de menú y botones). El prototipo interactivo (https://www.figma.com/proto/2Mv3nqkR12qZH6MO3Lnwgi) sigue este
flujo:

| Desde | Interacción | Hacia |
|---|---|---|
| 01 Login | Clic en *Ingresar* | 02 Catálogo |
| Menú lateral (todas las pantallas) | Clic en cada opción | Catálogo, Nuevo pedido, Pedidos, Cola, Inventario, Notificaciones, Reportes, Configuración |
| 02 Catálogo | Clic en *Pedido en curso* | 03 Nuevo pedido |
| 03 Nuevo pedido | Clic en *Registrar pedido* | 04 Pedidos |
| 04 Pedidos | Clic en *Procesar pago* | Modal · Procesar pago (superpuesto) |
| Modal · Procesar pago | Clic en *Cobrar* | 04 Pedidos |
| Campana de notificaciones | Clic | 06 Notificaciones |
| 08 Reportes (Gerente) / 09 Reportes (Vendedor) | Cambio de rol | Muestra el acceso completo frente al acceso denegado del Proxy |
| *Cerrar sesión* | Clic | 01 Login |

Capturas del sistema funcionando sobre MySQL:

![Panel de inicio del Gerente: indicadores y ventas por día entregados por el Proxy de reportes, stock crítico (Observer) y configuración activa (Adapter, Strategy)](img/capturas/00_inicio_gerente.png){width=88%}

![Panel de inicio del Vendedor: el mismo panel sin montos, porque el Proxy solo le concede el resumen](img/capturas/00_inicio_vendedor.png){width=88%}

![Catálogo con filtros, orden y paginación (Iterator) y precios según la estrategia activa (Strategy)](img/capturas/02_catalogo.png){width=88%}

![Cobro: el formulario muestra los campos que declara el adaptador de cada pasarela (Adapter)](img/capturas/04_modal_pago.png){width=88%}

![Detalle del pedido: acciones según el estado (State), deshacer (Command), puntos de restauración (Memento) e historial](img/capturas/05_pedido_detalle.png){width=88%}

![Cola de comandos e historial global (Command)](img/capturas/06_cola.png){width=88%}

![Vendedor: el Proxy concede el resumen pero deniega el reporte completo](img/capturas/07_reporte_denegado.png){width=88%}

![Gerente: reporte financiero completo, indicador de caché y auditoría de accesos (Proxy)](img/capturas/08_reporte_gerente.png){width=88%}

![Inventario con stock mínimo configurable y alerta de stock bajo (Observer)](img/capturas/09_inventario.png){width=88%}

![Configuración: pasarelas habilitadas (Adapter) y estrategia de precios (Strategy)](img/capturas/11_config.png){width=88%}

![Vista móvil del panel de inicio (390 px)](img/capturas/12_movil_inicio.png){width=30%}

La interfaz es adaptable (menú superior en pantallas menores a 960 px) y usa navegación con
teclado, etiquetas en todos los campos y diálogos de confirmación en acciones críticas.

# 7. Pruebas realizadas

## 7.1 Pruebas unitarias y de integración

**82 pruebas automatizadas, 100 % aprobadas, cobertura del 93 %** del paquete `app`
(`pytest --cov=app`). Los patrones se prueban de forma aislada con dobles de prueba
(productos, usuarios, autenticadores y relojes falsos) y luego integrados con la base de datos.
La suite completa se ejecutó dos veces: con SQLite en memoria y **contra MySQL real**
(`TEST_DATABASE_URL`), ambas con 82/82 aprobadas; los reportes JUnit están en `docs/pruebas/`.
GitHub Actions repite ambas ejecuciones en cada *push*.

| Archivo | Pruebas | Casos destacados |
|---|---|---|
| `unit/test_adapter_pagos.py` | 11 | PEN→USD como texto, PEN→céntimos, JSON de Plin, rechazos uniformes, nueva pasarela sin cambiar el cliente |
| `unit/test_proxy_reportes.py` | 8 | Gerente/Contador permitidos, Vendedor/Admin denegados sin crear el servicio real, token inválido, carga perezosa, caché con expiración |
| `unit/test_observer_inventario.py` | 6 | Notificación a varios observadores, sin aviso al reponer, mínimo configurable, desuscripción |
| `unit/test_strategy_precios.py` | 10 | Tres estrategias, cinco escenarios de precio dinámico, cambio en tiempo de ejecución |
| `unit/test_iterator_catalogo.py` | 11 | Orden, lotes, paginación, límites de página, cuatro filtros, encapsulamiento |
| `unit/test_state_memento.py` | 11 | Transiciones válidas e inválidas, descuentos fuera de rango, inmutabilidad del memento |
| `integration/test_comandos_pedidos.py` | 11 | Flujo completo con deshacer, reembolso al cancelar, restauración con stock, rollback, cola |
| `integration/test_api.py` | 9 | Endpoints, roles, invalidación de caché, configuración |
| `integration/test_dashboard_salud.py` | 5 | Salud de la BD, panel con montos solo vía Proxy, serie diaria continua, stock bajo |

## 7.2 Pruebas de usabilidad

El plan, las tareas y los resultados están en `docs/informe_pruebas_usabilidad.md`. Antes de las
sesiones con usuarios, las ocho tareas del plan se ejecutaron en un navegador real con
`e2e/recorrido_tareas.js` (Playwright), que actúa como un usuario: llena formularios, hace clic y
espera el resultado en pantalla. Mide la ruta mínima de cada tarea (acciones necesarias), no la
experiencia de una persona.

| Tarea | Rol | Patrón | Resultado | Acciones |
|---|---|---|---|---|
| T1 Catálogo con stock, del más barato al más caro, 12 por página, página 2 | Vendedor | Iterator | Completada | 9 |
| T2 Registrar un pedido de 2 productos | Vendedor | Command | Completada | 7 |
| T3 Aplicar 10 % de descuento y cobrar con Yape | Vendedor | Command · State · Adapter | Completada | 12 |
| T4 Revertir el último cambio de un pedido | Vendedor | Memento | Completada | 6 |
| T5 Encolar una acción y ejecutarla después | Vendedor | Command (cola) | Completada | 7 |
| T6 Consultar los ingresos del periodo | Contador | Proxy | Completada | 4 |
| T7 Avisar cuando un producto baje de 20 unidades y ver la alerta | Compras | Observer | Completada | 7 |
| T8 Desactivar PayPal y activar precio con descuento | Administrador | Adapter · Strategy | Completada | 8 |

Las 8 tareas se completaron (resultado en `docs/pruebas/recorrido_tareas.json`). La tarea más
larga es T3 (12 acciones), porque cobrar exige llenar los datos de la pasarela elegida.

## 7.3 Problemas detectados y soluciones aplicadas

Revisión interna del equipo (escritorio y móvil, con navegador automatizado):

| Problema | Solución |
|---|---|
| Montos y fechas partidos en dos líneas en tablas e indicadores | `white-space: nowrap` y fuente adaptable en indicadores |
| El usuario no sabía qué datos pide cada pasarela | Formulario dinámico con los campos declarados por cada adaptador |
| Error genérico al abrir reportes sin permiso | Se muestra el resumen permitido y un aviso claro del Proxy |
| Posibilidad de pedir más unidades que el stock | Límite por stock en catálogo y carrito; validación final en el servidor |
| Botones de acciones no válidas para el estado del pedido | La UI muestra solo las `acciones_permitidas` que entrega el patrón State |
| Menú lateral ocupaba la pantalla en móviles | Diseño adaptable con menú superior |
| Restaurar parecía irreversible | Diálogo que explica que la restauración también se puede deshacer |

Mejoras de la versión final (evaluación de la versión anterior y recorrido de tareas):

| Problema detectado | Solución implementada |
|---|---|
| Al iniciar sesión el usuario caía en el catálogo sin una vista general de lo que debía atender | **Panel de inicio por rol** con indicadores, ventas por día, stock crítico, configuración activa y accesos directos |
| El Vendedor podía confundirse al no ver montos | El panel muestra el resumen permitido y explica que los importes los protege el Proxy |
| Con los datos de demostración los reportes tenían un solo día de ventas y ningún producto en falta | Ventas históricas de 14 días creadas con los mismos comandos de la aplicación; dos ventas dejan productos bajo el mínimo y disparan el Observer |
| La tarea T1 del plan original (Redes < S/ 300, página 2) era imposible con el catálogo: solo hay 2 productos que cumplen | Se rediseñó la tarea para que ejercite filtro, orden, tamaño de página y paginación |
| Instalar el proyecto exigía conocer Python, MySQL y la terminal | `INSTALAR.bat` / `INICIAR.bat` / `DETENER.bat` y `GUIA_RAPIDA.md`; si no hay MySQL, usa SQLite automáticamente |
| Frontend y backend se ejecutaban como un solo proceso | El frontend se ejecuta como proyecto aparte (`config.js`, CORS configurable) y también con Docker (nginx) |
| No había forma rápida de saber si la API estaba conectada a la base | `GET /api/salud` con motor, versión y conteo de registros |

# 8. Versionamiento del código fuente

El repositorio separa código (`backend/app`, `frontend`), pruebas (`backend/tests`), base de datos
(`database`) y documentación (`docs`). El historial refleja la evolución por etapas:

```
Estructura inicial: configuración, modelos de dominio, patrones State y Memento
Patrones de diseño: Adapter, Strategy, Iterator, Observer, Proxy y Command
Servicios, contenedor de dependencias, controladores GRASP, API REST y datos de demostración
Pruebas unitarias por patrón y pruebas de integración de la API (77 casos)
Frontend web: catálogo paginado, pedidos con deshacer/restaurar, cola, inventario, reportes y configuración
Documentación: README, scripts SQL, diagramas UML, API y sustentación técnica
Panel de inicio por rol, verificación de BD (/api/salud) y ventas históricas de demostración
Base de datos MySQL por defecto, Docker Compose, scripts de Windows e integración continua
Pruebas de aceptación: recorrido automatizado de las tareas T1-T8 y resultados
Documentación final: README, guía rápida, enlaces de Figma y Lucidchart, sustentación
```

Cada *push* ejecuta el flujo `.github/workflows/pruebas.yml` (pytest con SQLite y con MySQL 8).

Recomendación para el equipo: trabajar con ramas por funcionalidad (`feature/...`) y *pull requests*
para que el historial muestre la contribución de cada integrante.

Todos los diagramas UML del proyecto están en **un solo documento de Lucidchart**, una página por
diagrama (arquitectura, Adapter, Proxy, Observer, Command + Memento, Strategy, Iterator, State,
secuencia de procesar pago y modelo de datos MySQL): https://lucid.app/lucidchart/6e024925-6aa7-498a-8240-52c818344651/edit?invitationId=inv_c6dec9fa-b219-4f04-995e-fe4ca1f14a0d

# 9. Conclusiones

* El **Adapter** permite cobrar con tres pasarelas incompatibles mediante una sola interfaz, y
  agregar una nueva sin modificar el código cliente.
* El **Proxy** protege los reportes por credencial y rol, retrasa la creación del servicio costoso
  hasta que haya un acceso autorizado, cachea resultados y deja auditoría.
* **Command + Memento** dan historial, cola de solicitudes, deshacer y restauración exacta de pedidos,
  incluyendo la reconciliación de stock y pagos; **State** elimina condicionales del ciclo de vida.
* **Observer** automatiza el aviso de reposición; **Strategy** hace configurable la política de
  precios; **Iterator** permite navegar catálogos grandes sin cargar ni exponer la colección.
* Los patrones **GRASP** mantienen la interfaz separada del dominio, clases cohesivas y bajo
  acoplamiento, lo que se refleja en un 93 % de cobertura de pruebas con dobles simples.
* La aplicación funciona como tres piezas separadas (frontend, API y MySQL) verificadas de punta a
  punta: 82 pruebas en SQLite y en MySQL, y las 8 tareas de usuario completadas en el navegador.
