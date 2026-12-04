# TechSolutions · Plataforma de Gestión Empresarial

[![Pruebas](https://github.com/brianfloressite/techsolutions/actions/workflows/pruebas.yml/badge.svg)](https://github.com/brianfloressite/techsolutions/actions/workflows/pruebas.yml)

Aplicación web para pymes peruanas que integra **ventas, inventario, pagos y reportes financieros**.
Proyecto final del curso **Patrones de Diseño de Software** (Zegel): aplica patrones estructurales
(Adapter, Proxy), de comportamiento (Command, Memento, Observer, Strategy, Iterator, State) y GRASP.

| | |
|---|---|
| **Frontend** | HTML5 + CSS + JavaScript (SPA sin dependencias) · carpeta [`frontend/`](frontend) |
| **Backend** | Python 3.12 · Flask 3 · SQLAlchemy 2 (API REST) · carpeta [`backend/`](backend) |
| **Base de datos** | **MySQL 8** · carpeta [`database/`](database) (también SQLite, PostgreSQL o SQL Server con `DATABASE_URL`) |
| **Pruebas** | 82 pruebas pytest (93 % de cobertura, en SQLite y en MySQL) + recorrido de tareas en el navegador (Playwright) |
| **Figma** | Diseño: https://www.figma.com/design/2Mv3nqkR12qZH6MO3Lnwgi · Prototipo: https://www.figma.com/proto/2Mv3nqkR12qZH6MO3Lnwgi |
| **Diagramas UML (Lucidchart)** | https://lucid.app/lucidchart/6e024925-6aa7-498a-8240-52c818344651/edit?invitationId=inv_c6dec9fa-b219-4f04-995e-fe4ca1f14a0d |
| **Sustentación técnica** | [`docs/Sustentacion_Tecnica.pdf`](docs/Sustentacion_Tecnica.pdf) · [`.docx`](docs/Sustentacion_Tecnica.docx) |
| **Integrante** | Brayan Flores Badillo |

---

## 1. Arquitectura

```
 Navegador ──► frontend/ (puerto 5500 u 8080) ──HTTP/JSON──► backend/ API REST (puerto 5000) ──► MySQL 8 (base techsolutions)
               index.html · js/app.js                       rutas → controladores GRASP → patrones/servicios → SQLAlchemy
               js/api.js · js/config.js (API_BASE)
```

Frontend y backend son proyectos separados: el frontend solo conoce la dirección de la API
(`frontend/js/config.js`) y el backend acepta su origen por CORS (`CORS_ORIGINS`). Por comodidad,
el backend también puede servir el frontend en `http://localhost:5000`.

## 2. Requisitos

- **Python 3.12** (sirven 3.10 a 3.13) — en Windows marque *"Add python.exe to PATH"*
- **MySQL 8** (o MariaDB 10.6+). Sin MySQL, el proyecto funciona con SQLite.
- Navegador moderno (Chrome, Edge o Firefox)
- Opcional: Docker Desktop · Node.js 18+ (solo para el recorrido e2e)

## 3. Ejecutar

### Opción A — Windows con doble clic (sin conocimientos técnicos)

Siga la [**GUIA_RAPIDA.md**](GUIA_RAPIDA.md): `INSTALAR.bat` (una sola vez) → `INICIAR.bat` (cada vez) → `DETENER.bat`.

### Opción B — Manual (paso a paso)

**1. Base de datos MySQL** (crea la base `techsolutions` y el usuario `techsolutions` / `techsolutions123`):

```bash
mysql -u root -p < database/crear_bd.sql
# PowerShell: Get-Content database\crear_bd.sql | mysql -u root -p
```

Las tablas y los datos de demostración los crea la API al iniciar. Si prefiere crearlos a mano:
`mysql -u root -p < database/schema_mysql.sql`.

**2. Backend (terminal 1)**

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate              # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env              # Linux/macOS: cp .env.example .env
python run.py
```

Compruebe la conexión con la base: http://localhost:5000/api/salud debe responder
`"motor": "mysql"` y `"productos": 32`.

**3. Frontend (terminal 2)**

```bash
cd frontend
python -m http.server 5500
```

Abra **http://localhost:5500**.

### Opción C — Docker

```bash
docker compose up --build
```

Frontend: http://localhost:8080 · API: http://localhost:5000/api/salud · MySQL en el puerto 3307.

### Variables de entorno (`backend/.env`)

| Variable | Por defecto | Uso |
|---|---|---|
| `DATABASE_URL` | `mysql+pymysql://techsolutions:techsolutions123@localhost:3306/techsolutions` | Motor y conexión. SQLite: `sqlite:///techsolutions.db` |
| `CORS_ORIGINS` | `http://localhost:5500,...` | Orígenes permitidos para el frontend |
| `SEED_ON_START` | `1` | Carga datos de demostración si la base está vacía |
| `REPORT_CACHE_TTL` | `60` | Segundos que el Proxy guarda un reporte en caché |
| `SECRET_KEY` | — | Clave para firmar los tokens de sesión |

Reiniciar los datos de demostración: `python -m app.seed --reset` (desde `backend/`).

## 4. Usuarios de demostración

| Usuario | Contraseña | Rol | Puede |
|---|---|---|---|
| `admin` | `admin123` | Administrador | Configurar pasarelas y estrategia de precios, ventas, inventario |
| `gerente` | `gerente123` | Gerente | Reporte financiero completo, ventas, inventario, recibe alertas de stock |
| `contador` | `contador123` | Contador | Reporte financiero completo |
| `compras` | `compras123` | Compras | Inventario y stock mínimo, recibe alertas de stock |
| `vendedor` | `vendedor123` | Vendedor | Catálogo, pedidos, pagos, deshacer/restaurar |

### Recorrido sugerido (demuestra todos los patrones)

1. **gerente** → *Inicio*: ingresos y ventas por día (vía **Proxy**), 2 productos en stock crítico (**Observer**).
2. **vendedor** → *Inicio*: el mismo panel sin montos. *Catálogo*: filtre, ordene y pagine (**Iterator**).
3. *Nuevo pedido* → registre el pedido (**Command** `CREAR`, stock reservado).
4. En el detalle: *Aplicar descuento* y *Procesar pago* con Yape/Plin/PayPal (**Adapter**, **State**).
5. *Deshacer última acción* o *Restaurar* un punto anterior (**Memento**).
6. *Cola de comandos*: encole acciones y ejecútelas en lote (**Command** en cola).
7. *Reportes*: el vendedor ve el resumen pero el reporte completo es **denegado** (**Proxy**).
8. **gerente** → *Reportes*: acceso completo; la segunda consulta llega **desde caché**; tabla de auditoría.
9. **compras** → *Inventario*: suba el stock mínimo de un producto → aparece la alerta (**Observer**).
10. **admin** → *Configuración*: deshabilite PayPal y cambie a *Precio dinámico* (**Strategy**); vuelva al catálogo.

## 5. Pruebas

```bash
cd backend
pytest                                            # 82 pruebas (SQLite en memoria)
pytest --cov=app --cov-report=term-missing        # con cobertura (93 %)

# Toda la suite contra MySQL real (base creada por crear_bd.sql):
set TEST_DATABASE_URL=mysql+pymysql://techsolutions:techsolutions123@localhost:3306/techsolutions_test
pytest                                            # Linux/macOS: export TEST_DATABASE_URL=...
```

Recorrido de las 8 tareas de usabilidad en un navegador real (con backend y frontend en marcha):

```bash
cd e2e && npm install && npx playwright install chromium && npm run tareas
```

| Archivo | Qué verifica |
|---|---|
| `tests/unit/test_adapter_pagos.py` | Conversión PEN→USD/céntimos/JSON, rechazos uniformes, alta de pasarela sin tocar el cliente |
| `tests/unit/test_proxy_reportes.py` | Roles, credencial inválida, carga perezosa, caché con TTL, auditoría |
| `tests/unit/test_observer_inventario.py` | Notificación 1→N, stock mínimo configurable, suscripción/desuscripción |
| `tests/unit/test_strategy_precios.py` | Las 3 estrategias, cambio en tiempo de ejecución, fábrica |
| `tests/unit/test_iterator_catalogo.py` | Paginación, filtros, orden, carga por lotes, encapsulamiento |
| `tests/unit/test_state_memento.py` | Transiciones válidas/inválidas, inmutabilidad y restauración del memento |
| `tests/integration/test_comandos_pedidos.py` | Command + Memento + State + Observer + Adapter con base de datos |
| `tests/integration/test_api.py` | Endpoints REST, seguridad por rol, invalidación de caché |
| `tests/integration/test_dashboard_salud.py` | Salud de la BD, panel con montos solo vía Proxy, stock bajo |
| `e2e/recorrido_tareas.js` | Tareas T1–T8 del plan de usabilidad en el navegador |

Resultados guardados en [`docs/pruebas/`](docs/pruebas) (JUnit de SQLite y MySQL, recorrido e2e).
GitHub Actions ([`.github/workflows/pruebas.yml`](.github/workflows/pruebas.yml)) ejecuta las pruebas en
cada *push* con SQLite y contra MySQL 8.

## 6. Estructura del repositorio

```
techsolutions/
├── backend/                       # API REST (proyecto Python)
│   ├── app/
│   │   ├── __init__.py            # fábrica de la app Flask
│   │   ├── config.py              # configuración (DATABASE_URL, CORS, TTL…)
│   │   ├── container.py           # ensamblado de dependencias (Fabricación Pura)
│   │   ├── models/                # entidades SQLAlchemy (Pedido = State + originador del Memento)
│   │   ├── patterns/              # adapter · proxy · observer · command · memento · strategy · iterator · state
│   │   ├── services/              # lógica de negocio (receptores, servicio real de reportes…)
│   │   ├── controllers/           # Controladores GRASP (incluye DashboardController)
│   │   ├── api/                   # rutas REST, seguridad y manejo de errores
│   │   └── seed.py                # datos de demostración
│   ├── tests/  unit/ integration/
│   ├── scripts/exportar_sql.py    # genera database/schema_*.sql desde los modelos
│   ├── requirements.txt · .env.example · pytest.ini · run.py · Dockerfile
├── frontend/                      # interfaz web (proyecto estático)
│   ├── index.html · css/ · js/ (config.js, api.js, app.js)
│   └── Dockerfile · nginx.conf
├── database/                      # crear_bd.sql · schema_mysql.sql · schema_postgresql.sql
├── e2e/                           # recorrido de tareas con Playwright
├── docs/                          # sustentación (PDF, DOCX, MD), usabilidad, API, UML, capturas, pruebas
├── docker-compose.yml             # MySQL + backend + frontend
├── INSTALAR.bat · INICIAR.bat · DETENER.bat · GUIA_RAPIDA.md
└── .github/workflows/pruebas.yml  # integración continua
```

## 7. Patrones aplicados

| Requisito | Patrón | Dónde |
|---|---|---|
| RF1–RF2 Pasarelas de pago | **Adapter** | `patterns/adapter/` |
| RF3–RF4 Acceso a reportes | **Proxy** (protección + carga perezosa + caché + auditoría) | `patterns/proxy/` |
| RF5–RF6 Alertas de stock | **Observer** | `patterns/observer/`, `services/notificadores.py` |
| RF7 Acciones de pedido | **Command** (historial, cola, deshacer) | `patterns/command/` |
| RF8 Revertir pedido | **Memento** | `patterns/memento/`, `models/pedido.py` |
| RF9–RF10 Precios | **Strategy** | `patterns/strategy/` |
| RF11–RF12 Catálogo | **Iterator** | `patterns/iterator/` |
| Ciclo de vida del pedido | **State** (adicional) | `patterns/state/` |
| Distribución de responsabilidades | **GRASP**: Controlador, Experto, Creador, Bajo acoplamiento, Alta cohesión, Polimorfismo, Fabricación pura, Indirección, Variaciones protegidas | `controllers/`, `container.py` |

Todos los diagramas UML están en un solo documento de Lucidchart (https://lucid.app/lucidchart/6e024925-6aa7-498a-8240-52c818344651/edit?invitationId=inv_c6dec9fa-b219-4f04-995e-fe4ca1f14a0d) y como fuente
Mermaid en [`docs/uml/`](docs/uml), que GitHub muestra directamente.

## 8. API

Referencia completa en [`docs/api.md`](docs/api.md). Todas las rutas (salvo login, salud y reportes)
exigen `Authorization: Bearer <token>`. Los reportes validan la credencial dentro del Proxy.

## 9. Equipo

| Integrante | Rol en el proyecto |
|---|---|
| Brayan Flores Badillo | Análisis, diseño (Figma, UML), backend, frontend, base de datos, pruebas y documentación |
