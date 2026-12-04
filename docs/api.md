# Referencia de la API REST

Base: `http://localhost:5000/api` · Formato: JSON · Autenticación: `Authorization: Bearer <token>`

Los errores tienen siempre la forma `{"error": "CODIGO", "mensaje": "texto"}`.

| Código HTTP | `error` | Cuándo |
|---|---|---|
| 400 | `VALIDACION` | Datos inválidos |
| 401 | `NO_AUTENTICADO` | Sin token, token inválido o expirado |
| 402 | `PAGO_RECHAZADO` | La pasarela rechazó el cobro |
| 403 | `ACCESO_DENEGADO` | El rol no tiene permiso |
| 404 | `NO_ENCONTRADO` | Recurso inexistente |
| 409 | `TRANSICION_INVALIDA` · `STOCK_INSUFICIENTE` · `PASARELA_DESHABILITADA` | Regla de negocio |

## Autenticación
| Método | Ruta | Roles | Descripción |
|---|---|---|---|
| POST | `/auth/login` | público | `{username, password}` → `{token, usuario}` |
| GET | `/auth/perfil` | autenticado | Datos del usuario actual |

## Sistema y panel de inicio
| Método | Ruta | Roles | Descripción |
|---|---|---|---|
| GET | `/salud` | público | Conexión a la BD: `{estado, base_datos:{motor, version, nombre}, registros:{usuarios, productos, pedidos}}` |
| GET | `/dashboard` | autenticado | Panel por rol: `ventas` (resumen vía Proxy), `inventario` (`stock_bajo`, `criticos[]`), `pasarelas_activas`, `estrategia_precios`, `notificaciones_no_leidas` y `financiero` (solo Gerente/Contador, vía Proxy; `null` para otros roles) con `ventas_por_dia` de los últimos 14 días |

## Catálogo (Iterator)
| Método | Ruta | Roles | Parámetros |
|---|---|---|---|
| GET | `/catalogo` | autenticado | `pagina`, `tamano`, `q`, `categoria`, `precio_min`, `precio_max`, `disponibles`, `orden` (`nombre`,`-nombre`,`precio`,`-precio`,`stock`,`-stock`,`categoria`) |
| GET | `/catalogo/categorias` | autenticado | — |

Respuesta: `{items[], pagina, tamano, total, total_paginas, tiene_siguiente, tiene_anterior, estrategia}`; cada ítem incluye `precio_final` calculado con la estrategia activa.

## Pedidos (Command · Memento · State)
Roles: ADMIN, GERENTE, VENDEDOR.

| Método | Ruta | Cuerpo | Comando |
|---|---|---|---|
| GET | `/pedidos?estado=` | — | — |
| POST | `/pedidos` | `{cliente, cliente_contacto?, items:[{producto_id, cantidad}]}` | `CREAR` |
| GET | `/pedidos/{id}` | — | detalle + `historial` + `puntos_restauracion` + `pagos` |
| POST | `/pedidos/{id}/descuento` | `{porcentaje}` | `DESCUENTO` |
| POST | `/pedidos/{id}/procesar` | `{pasarela: "YAPE"\|"PLIN"\|"PAYPAL", datos_pago:{...}}` | `PROCESAR` |
| POST | `/pedidos/{id}/cancelar` | — | `CANCELAR` |
| POST | `/pedidos/{id}/deshacer` | — | deshace el último comando |
| POST | `/pedidos/{id}/restaurar/{memento_id}` | — | `RESTAURAR` |
| GET | `/pedidos/historial` | — | historial global |
| GET | `/pedidos/cola` | — | comandos encolados |
| POST | `/pedidos/cola` | `{accion, ...parámetros del comando}` | encola |
| POST | `/pedidos/cola/ejecutar` | — | ejecuta en orden; devuelve resultado por comando |
| DELETE | `/pedidos/cola` | — | vacía la cola |

Datos de pago por pasarela: PayPal `{email}` · Yape `{celular, codigo_aprobacion}` (9 dígitos que empiezan en 9 y 6 dígitos) · Plin `{celular}`.

## Inventario (Observer)
| Método | Ruta | Roles | Cuerpo |
|---|---|---|---|
| GET | `/inventario?bajo=1` | ADMIN, GERENTE, COMPRAS | — |
| POST | `/inventario` | ADMIN, GERENTE | `{sku, nombre, categoria, precio_base, stock, stock_minimo, demanda}` |
| PUT | `/inventario/{id}` | ADMIN, GERENTE | campos a modificar |
| POST | `/inventario/{id}/ajuste` | ADMIN, GERENTE, COMPRAS | `{cantidad (+/-), motivo}` |
| PUT | `/inventario/{id}/minimo` | ADMIN, GERENTE, COMPRAS | `{stock_minimo}` |
| GET | `/notificaciones?no_leidas=1` | autenticado | — |
| POST | `/notificaciones/leidas` | autenticado | `{ids?}` (vacío = todas) |

## Reportes (Proxy)
| Método | Ruta | Acceso | Parámetros |
|---|---|---|---|
| GET | `/reportes/resumen` | cualquier usuario autenticado (validado por el Proxy) | `desde`, `hasta` (AAAA-MM-DD) |
| GET | `/reportes/financiero` | solo GERENTE y CONTADOR (validado por el Proxy) | `desde`, `hasta` |
| GET | `/reportes/auditoria` | ADMIN, GERENTE | — |

Las respuestas incluyen `desde_cache: true|false`.

## Configuración (Adapter · Strategy)
| Método | Ruta | Roles | Cuerpo |
|---|---|---|---|
| GET | `/pagos/pasarelas` | autenticado | pasarelas habilitadas con sus campos |
| GET | `/config/pasarelas` | ADMIN | todas |
| PUT | `/config/pasarelas/{codigo}` | ADMIN | `{habilitada: bool}` |
| GET | `/config/estrategia-precios` | autenticado | — |
| PUT | `/config/estrategia-precios` | ADMIN | `{codigo: "ESTANDAR"\|"DESCUENTO"\|"DINAMICO", parametros:{descuento_porcentaje?, factor_temporada?, sensibilidad_demanda?}}` |
| GET | `/config/parametros` | ADMIN | — |

## Ejemplo con curl

```bash
TOKEN=$(curl -s -X POST localhost:5000/api/auth/login -H "Content-Type: application/json" \
  -d '{"username":"vendedor","password":"vendedor123"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")

curl -s -X POST localhost:5000/api/pedidos -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"cliente":"Bodega Sol","items":[{"producto_id":6,"cantidad":2}]}'
```
