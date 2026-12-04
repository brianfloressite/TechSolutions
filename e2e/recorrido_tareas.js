/* Recorrido end-to-end de las tareas del plan de usabilidad (T1-T8).
 * Ejecuta cada tarea en un navegador real, igual que lo haría un usuario, y registra si se
 * completó, el tiempo y el número de acciones (clics + campos llenados).
 *
 * Requisitos: backend en http://localhost:5000 con datos de demostración recién cargados
 * (python -m app.seed --reset) y frontend en BASE (por defecto http://localhost:5500).
 *   cd e2e && npm install && npx playwright install chromium && npm run tareas
 * Resultado: ../docs/pruebas/recorrido_tareas.json
 */
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = process.env.BASE || "http://localhost:5500";
const resultados = [];

async function tarea(id, descripcion, usuario, patron, pasos) {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1366, height: 820 } });
  let acciones = 0;
  const clic = async (sel) => { acciones++; await page.click(sel); await page.waitForTimeout(250); };
  const llenar = async (sel, v) => { acciones++; await page.fill(sel, String(v)); };
  const elegir = async (sel, v) => { acciones++; await page.selectOption(sel, v); };
  const inicio = Date.now();
  let ok = false, detalle = "";
  try {
    await page.goto(BASE);
    await llenar("input[name=username]", usuario);
    await llenar("input[name=password]", usuario + "123");
    await clic("button[type=submit]");
    await page.waitForSelector("#vista .bienvenida");
    detalle = await pasos({ page, clic, llenar, elegir });
    ok = true;
  } catch (e) { detalle = "FALLÓ: " + e.message.split("\n")[0]; }
  resultados.push({ id, descripcion, usuario, patron, completada: ok,
                    segundos: +((Date.now() - inicio) / 1000).toFixed(1), acciones, detalle });
  console.log(`${ok ? "✔" : "✘"} ${id} ${descripcion} (${acciones} acciones) ${detalle}`);
  await browser.close();
}

const texto = (page, sel) => page.textContent(sel);

(async () => {
  await tarea("T1", "Catálogo con stock, del más barato al más caro, 12 por página, ir a la página 2", "vendedor", "Iterator", async ({ page, clic, elegir }) => {
    await clic('nav a[data-ruta="catalogo"]');
    await clic("input[name=disponibles]");
    await elegir("select[name=orden]", "precio");
    await elegir("select[name=tamano]", "12");
    await clic("#filtros button.btn-primario");
    await page.waitForSelector("text=Página 1 de 3");
    await clic('[data-pag="2"][aria-label="Página 2"]');
    await page.waitForSelector("text=Página 2 de");
    return (await texto(page, "#paginacion .suave")).trim();
  });

  await tarea("T2", "Registrar un pedido de 2 productos para un cliente", "vendedor", "Command", async ({ page, clic, llenar }) => {
    await clic('nav a[data-ruta="catalogo"]');
    const b = await page.$$("[data-agregar]");
    await b[0].click(); await b[1].click();
    await clic("#btn-carrito");
    await llenar("#form-pedido input[name=cliente]", "Bodega San Martín");
    await clic("#form-pedido button.btn-primario");
    await page.waitForSelector(".estado-PENDIENTE");
    return "Pedido creado en estado PENDIENTE";
  });

  await tarea("T3", "Aplicar 10 % de descuento y cobrar con Yape", "vendedor", "Command · State · Adapter", async ({ page, clic, llenar }) => {
    await clic('nav a[data-ruta="pedidos"]');
    await clic("tr[data-id] >> nth=0");
    await clic('[data-acc="descuento"]');
    await llenar("#f-desc input[name=pct]", 10);
    await clic("#f-desc button.btn-primario");
    await page.waitForSelector("text=Descuento (10%)");
    await clic('[data-acc="procesar"]');
    await page.selectOption("#f-pago select[name=pasarela]", "YAPE");
    await llenar("#f-pago input[name=celular]", "987654321");
    await llenar("#f-pago input[name=codigo_aprobacion]", "123456");
    await clic("#f-pago button.btn-primario");
    await page.waitForSelector("#vista .estado-PROCESADO");
    return "Pedido PROCESADO con pago Yape";
  });

  await tarea("T4", "Revertir el último cambio de un pedido", "vendedor", "Memento", async ({ page, clic }) => {
    await clic('nav a[data-ruta="pedidos"]');
    await clic("tr[data-id] >> nth=0");
    await clic('[data-acc="deshacer"]');
    await page.waitForSelector("text=Se deshizo la última acción");
    await page.waitForSelector("#vista .estado-PENDIENTE");
    return "Pedido devuelto a su estado anterior (PENDIENTE)";
  });

  await tarea("T5", "Programar una acción en la cola y ejecutarla después", "vendedor", "Command (cola)", async ({ page, clic, elegir, llenar }) => {
    await clic('nav a[data-ruta="cola"]');
    await elegir("#f-cola select[name=accion]", "CANCELAR");
    await clic("#f-cola button.btn-primario");
    await page.waitForSelector("text=Cola pendiente (1)");
    await clic("#ejecutar");
    await page.waitForSelector("text=Cola pendiente (0)");
    return "Comando encolado y ejecutado en lote";
  });

  await tarea("T6", "Consultar los ingresos del periodo", "contador", "Proxy", async ({ page, clic }) => {
    await clic('nav a[data-ruta="reportes"]');
    await page.waitForSelector("text=Ingresos netos");
    return (await texto(page, ".kpi:has-text('Ingresos netos') strong")).trim();
  });

  await tarea("T7", "Avisar cuando un producto baje de 20 unidades y ver la alerta", "compras", "Observer", async ({ page, clic, llenar }) => {
    await clic('nav a[data-ruta="inventario"]');
    const id = await page.getAttribute("[data-min] >> nth=0", "data-min");
    await llenar(`[data-min="${id}"]`, 20);
    await clic(`[data-guardar-min="${id}"]`);
    await clic('a.campana');
    await page.waitForSelector("text=stock");
    return "Alerta visible en Notificaciones";
  });

  await tarea("T8", "Desactivar PayPal y activar precios con descuento del 10 %", "admin", "Adapter · Strategy", async ({ page, clic, llenar }) => {
    await clic('nav a[data-ruta="configuracion"]');
    await page.click('label.switch:has([data-pasarela="PAYPAL"])'); // interruptor
    await clic('input[name=codigo][value="DESCUENTO"]');
    await llenar("input[name=descuento_porcentaje]", 10);
    await clic("#f-est button.btn-primario");
    await page.waitForSelector("text=Activa: Precio con descuento");
    await clic('nav a[data-ruta="catalogo"]');
    await page.waitForSelector(".producto del");
    return "Catálogo muestra precio tachado y nuevo precio";
  });

  const salida = path.join(__dirname, "..", "docs", "pruebas", "recorrido_tareas.json");
  fs.mkdirSync(path.dirname(salida), { recursive: true });
  fs.writeFileSync(salida, JSON.stringify({ fecha: new Date().toISOString(), base: BASE, resultados }, null, 2));
  const ok = resultados.filter((r) => r.completada).length;
  console.log(`\n${ok}/${resultados.length} tareas completadas · resultado en docs/pruebas/recorrido_tareas.json`);
  process.exit(ok === resultados.length ? 0 : 1);
})();
