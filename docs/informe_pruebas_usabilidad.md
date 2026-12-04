# Informe de pruebas de usabilidad

> **Contenido.** Sección 1: plan. Sección 2: recorrido automatizado de las tareas en el navegador
> (ejecutado). Sección 3: sesiones con usuarios (registrar aquí los datos reales de cada sesión).
> Secciones 4 y 5: problemas detectados y soluciones implementadas.

## 1. Plan de pruebas

**Objetivo:** verificar que usuarios de pymes puedan completar las tareas clave sin ayuda y
detectar puntos de fricción.

**Participantes sugeridos:** 5 personas (2 con perfil vendedor, 1 gerente/dueño de negocio,
1 contador, 1 encargado de compras/almacén). Con 5 usuarios se detecta la mayoría de problemas
de usabilidad graves.

**Método:** prueba moderada, protocolo de "pensar en voz alta", 20–30 min por persona.
Se registra si completa la tarea, el tiempo, los errores y comentarios. Al final se aplica el
cuestionario SUS (System Usability Scale, 10 preguntas, escala 1–5).

| # | Tarea | Usuario | Criterio de éxito | Patrón involucrado |
|---|---|---|---|---|
| T1 | Ver solo productos con stock, del más barato al más caro, 12 por página, y pasar a la página 2 | vendedor | Usa filtros, orden, tamaño de página y paginación sin ayuda | Iterator |
| T2 | Registrar un pedido de 2 productos para un cliente | vendedor | Pedido en estado PENDIENTE | Command |
| T3 | Aplicar 10 % de descuento y cobrar con Yape | vendedor | Pedido PROCESADO con pago aprobado | Command, State, Adapter |
| T4 | Se equivocó de descuento: volver el pedido a como estaba antes | vendedor | Usa *Deshacer* o *Restaurar* | Memento |
| T5 | Programar la cancelación de un pedido para ejecutarla después junto con otras acciones | vendedor | Usa la cola y la ejecuta | Command (cola) |
| T6 | Consultar los ingresos del mes | contador | Ve el reporte financiero | Proxy |
| T7 | Configurar que se avise cuando un producto baje de 20 unidades y revisar la alerta | compras | Cambia stock mínimo y ve la notificación | Observer |
| T8 | Desactivar PayPal y activar el precio con descuento del 10 % | admin | Cambios visibles en el catálogo | Adapter, Strategy |

## 2. Recorrido automatizado de las tareas (ejecutado)

Script: `e2e/recorrido_tareas.js` (Playwright, Chromium, 1366×820). Cada tarea parte del inicio de
sesión del rol indicado, con datos de demostración recién cargados sobre MySQL, y termina cuando
la pantalla muestra el resultado esperado. Mide la **ruta mínima** (número de acciones: clics y
campos llenados); no sustituye la observación de personas reales.

| Tarea | Completada | Acciones | Resultado observado en pantalla |
|---|---|---|---|
| T1 | Sí | 9 | Página 2 de 3 |
| T2 | Sí | 7 | Pedido creado en estado PENDIENTE |
| T3 | Sí | 12 | Pedido PROCESADO con pago Yape aprobado |
| T4 | Sí | 6 | Pedido devuelto a su estado anterior (PENDIENTE) |
| T5 | Sí | 7 | Comando encolado y ejecutado en lote |
| T6 | Sí | 4 | Ingresos netos visibles para el Contador |
| T7 | Sí | 7 | Alerta de stock bajo en Notificaciones |
| T8 | Sí | 8 | Configuración guardada y catálogo con precio tachado y nuevo precio |

**8/8 tareas completadas.** Datos en `docs/pruebas/recorrido_tareas.json`. Para repetirlo:

```bash
cd backend && python -m app.seed --reset && python run.py      # terminal 1
cd frontend && python -m http.server 5500                       # terminal 2
cd e2e && npm install && npx playwright install chromium && npm run tareas
```

## 3. Sesiones con usuarios

Registrar una fila por participante y tarea. Con los datos reales, calcular la tasa de éxito, el
tiempo promedio y el puntaje SUS (> 68 = sobre el promedio).

| Participante (perfil) | Tarea | ¿Completó? | Tiempo | Errores / dudas | Comentario |
|---|---|---|---|---|---|
| | | | | | |

## 4. Revisión interna de la primera versión (escritorio y móvil)

Antes de las sesiones con usuarios, el equipo recorrió todas las pantallas en escritorio
(1400 px) y móvil (420 px) con un navegador automatizado. Hallazgos y correcciones aplicadas:

| # | Hallazgo | Solución aplicada |
|---|---|---|
| 1 | Los montos en soles y las fechas se partían en dos líneas en las tablas de pedidos y en los indicadores del reporte | `white-space: nowrap` en celdas numéricas/fechas y tamaño de fuente adaptable en indicadores |
| 2 | Al cobrar, el usuario no sabía qué datos pide cada pasarela | El formulario de pago muestra dinámicamente los campos que declara cada adaptador (correo, celular, código) |
| 3 | Un usuario sin permiso veía un error genérico al abrir reportes | Se muestra el resumen permitido y un aviso claro de acceso restringido al reporte completo |
| 4 | Riesgo de agregar al pedido más unidades que el stock | El catálogo y el carrito limitan la cantidad al stock disponible |
| 5 | Los botones de acción podían mostrar operaciones no válidas para el estado del pedido | El backend envía `acciones_permitidas` (patrón State) y la UI solo muestra esas acciones |
| 6 | En pantallas pequeñas el menú lateral ocupaba toda la altura | Diseño adaptable: el menú pasa a la parte superior en pantallas < 960 px |
| 7 | Restaurar un pedido podía confundirse con una acción irreversible | Diálogo de confirmación que explica que la restauración también se puede deshacer |

## 5. Problemas detectados en la versión final y soluciones implementadas

| # | Problema | Cómo se detectó | Solución implementada |
|---|---|---|---|
| 8 | Al iniciar sesión no había una vista general: el usuario caía en el catálogo sin saber qué atender | Evaluación heurística (visibilidad del estado del sistema) | Panel de inicio por rol con indicadores, ventas por día, stock crítico y accesos directos |
| 9 | La tarea T1 original era imposible: solo 2 productos de Redes cuestan menos de S/ 300, no existe página 2 | Recorrido automatizado (la tarea falló) | Tarea rediseñada; se verificó que la paginación funcione con filtros y tamaño de página |
| 10 | Reportes y gráficos con un solo día de datos y sin productos en falta | Recorrido automatizado y revisión de capturas | Ventas históricas de 14 días creadas con los comandos de la aplicación; dos ventas disparan el Observer |
| 11 | El Vendedor no entendía por qué no ve montos | Evaluación heurística (ayuda y documentación) | Aviso en el panel que explica que el Proxy protege los importes |
| 12 | Instalar exigía conocer Python, MySQL y la terminal | Revisión de los pasos de instalación del README | `INSTALAR.bat`, `INICIAR.bat`, `DETENER.bat` y `GUIA_RAPIDA.md` |
