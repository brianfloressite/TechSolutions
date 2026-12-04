/* TechSolutions - interfaz de usuario (SPA sin dependencias).
 * La UI solo presenta datos y envía eventos al backend; toda regla de negocio
 * vive en el servidor (GRASP: separación UI / dominio). */
(() => {
  "use strict";

  // ------------------------------------------------------------------ utilidades
  const $ = (sel, el = document) => el.querySelector(sel);
  const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const soles = (n) => "S/ " + Number(n || 0).toLocaleString("es-PE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const fecha = (iso) => iso ? new Date(iso).toLocaleString("es-PE", { dateStyle: "short", timeStyle: "short" }) : "";
  const estadoChip = (e) => `<span class="estado estado-${esc(e)}">${esc(e)}</span>`;

  const ROLES_VENTAS = ["ADMIN", "GERENTE", "VENDEDOR"];
  const ROLES_INVENTARIO = ["ADMIN", "GERENTE", "COMPRAS"];
  const NOMBRE_ROL = { ADMIN: "Administrador", GERENTE: "Gerente", CONTADOR: "Contador", COMPRAS: "Compras", VENDEDOR: "Vendedor" };

  const Estado = {
    usuario: null,
    carrito: JSON.parse(sessionStorage.getItem("ts_carrito") || "[]"),
    filtros: { pagina: 1, tamano: 8, orden: "nombre", q: "", categoria: "", precio_min: "", precio_max: "", disponibles: false },
    categorias: null,
  };
  const tieneRol = (...roles) => Estado.usuario && roles.includes(Estado.usuario.rol);
  const guardarCarrito = () => { sessionStorage.setItem("ts_carrito", JSON.stringify(Estado.carrito)); pintarCarrito(); };

  function toast(msg, tipo = "") {
    const t = document.createElement("div");
    t.className = `toast ${tipo}`;
    t.textContent = msg;
    $("#toasts").appendChild(t);
    setTimeout(() => t.remove(), 4200);
  }
  const error = (e) => toast(e.message || String(e), "error");

  function abrirModal(titulo, html, alAbrir) {
    $("#modal-titulo").textContent = titulo;
    $("#modal-cuerpo").innerHTML = html;
    $("#modal").classList.remove("oculto");
    alAbrir && alAbrir($("#modal-cuerpo"));
    const primero = $("#modal-cuerpo input, #modal-cuerpo select, #modal-cuerpo button");
    primero && primero.focus();
  }
  const cerrarModal = () => $("#modal").classList.add("oculto");

  function confirmar(titulo, texto, etiqueta = "Confirmar", peligro = false) {
    return new Promise((ok) => {
      abrirModal(titulo, `<p>${texto}</p><div class="grupo-btn" style="justify-content:flex-end">
        <button class="btn" data-no>Volver</button>
        <button class="btn ${peligro ? "btn-peligro" : "btn-primario"}" data-si>${esc(etiqueta)}</button></div>`, (m) => {
        $("[data-no]", m).onclick = () => { cerrarModal(); ok(false); };
        $("[data-si]", m).onclick = () => { cerrarModal(); ok(true); };
      });
    });
  }

  // ------------------------------------------------------------------ rutas
  const RUTAS = {
    inicio:         { titulo: "Panel de inicio", menu: "Inicio", seccion: "General", roles: null, render: vistaInicio },
    catalogo:       { titulo: "Catálogo de productos", menu: "Catálogo", seccion: "Ventas", roles: null, render: vistaCatalogo },
    carrito:        { titulo: "Pedido en curso", menu: "Nuevo pedido", seccion: "Ventas", roles: ROLES_VENTAS, render: vistaCarrito },
    pedidos:        { titulo: "Pedidos", menu: "Pedidos", seccion: "Ventas", roles: ROLES_VENTAS, render: vistaPedidos },
    cola:           { titulo: "Cola e historial de comandos", menu: "Cola de comandos", seccion: "Ventas", roles: ROLES_VENTAS, render: vistaCola },
    inventario:     { titulo: "Inventario", menu: "Inventario", seccion: "Operaciones", roles: ROLES_INVENTARIO, render: vistaInventario },
    notificaciones: { titulo: "Notificaciones", menu: "Notificaciones", seccion: "Operaciones", roles: null, render: vistaNotificaciones },
    reportes:       { titulo: "Reportes financieros", menu: "Reportes", seccion: "Finanzas", roles: null, render: vistaReportes },
    configuracion:  { titulo: "Configuración del sistema", menu: "Configuración", seccion: "Administración", roles: ["ADMIN"], render: vistaConfiguracion },
  };
  const permitida = (r) => RUTAS[r] && (!RUTAS[r].roles || tieneRol(...RUTAS[r].roles));

  function pintarMenu() {
    let seccion = "", html = "";
    for (const [clave, r] of Object.entries(RUTAS)) {
      if (!permitida(clave)) continue;
      if (r.seccion !== seccion) { seccion = r.seccion; html += `<div class="seccion">${esc(seccion)}</div>`; }
      html += `<a href="#/${clave}" data-ruta="${clave}">${esc(r.menu)}</a>`;
    }
    $("#menu").innerHTML = html;
  }

  async function navegar() {
    if (!Estado.usuario) return;
    const [ruta, param] = location.hash.replace(/^#\/?/, "").split("/");
    if (!permitida(ruta)) { location.hash = "#/inicio"; return; }
    $$("#menu a").forEach((a) => a.classList.toggle("activo", a.dataset.ruta === ruta));
    $("#titulo-vista").textContent = RUTAS[ruta].titulo;
    document.title = `${RUTAS[ruta].titulo} · TechSolutions`;
    const vista = $("#vista");
    vista.innerHTML = `<div class="vacio">Cargando…</div>`;
    try { await RUTAS[ruta].render(vista, param); } catch (e) { vista.innerHTML = `<p class="alerta alerta-error">${esc(e.message)}</p>`; }
  }

  // ------------------------------------------------------------------ sesión
  async function iniciar() {
    if (API.token) {
      try { Estado.usuario = await API.perfil(); } catch { API.setToken(null); }
    }
    Estado.usuario ? mostrarApp() : mostrarLogin();
  }

  function mostrarLogin() {
    $("#pantalla-app").classList.add("oculto");
    $("#pantalla-login").classList.remove("oculto");
    $("#form-login input[name=username]").focus();
  }

  function mostrarApp() {
    $("#pantalla-login").classList.add("oculto");
    $("#pantalla-app").classList.remove("oculto");
    $("#usuario-nombre").textContent = Estado.usuario.nombre;
    $("#usuario-rol").textContent = NOMBRE_ROL[Estado.usuario.rol] || Estado.usuario.rol;
    pintarMenu();
    pintarCarrito();
    refrescarNotificaciones();
    if (!location.hash || location.hash === "#/") location.hash = "#/inicio"; else navegar();
  }

  $("#form-login").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const f = new FormData(ev.target);
    const err = $("#login-error");
    err.classList.add("oculto");
    try {
      const r = await API.login(f.get("username"), f.get("password"));
      API.setToken(r.token);
      Estado.usuario = r.usuario;
      ev.target.reset();
      mostrarApp();
    } catch (e) { err.textContent = e.message; err.classList.remove("oculto"); }
  });

  $("#btn-salir").onclick = () => {
    API.setToken(null); Estado.usuario = null; Estado.carrito = []; guardarCarrito();
    location.hash = ""; mostrarLogin();
  };
  window.addEventListener("sesion-expirada", () => { if (Estado.usuario) { toast("Su sesión expiró.", "error"); $("#btn-salir").click(); } });
  window.addEventListener("hashchange", navegar);
  document.addEventListener("click", (e) => { if (e.target.matches("[data-cerrar-modal]") || e.target.id === "modal") cerrarModal(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") cerrarModal(); });

  async function refrescarNotificaciones() {
    if (!Estado.usuario) return;
    try {
      const n = await API.notificaciones();
      const b = $("#notif-cant");
      b.textContent = n.no_leidas;
      b.classList.toggle("oculto", !n.no_leidas);
    } catch { /* silencioso */ }
  }
  setInterval(refrescarNotificaciones, 30000);

  function pintarCarrito() {
    const cant = Estado.carrito.reduce((a, i) => a + i.cantidad, 0);
    $("#carrito-cant").textContent = cant;
    $("#btn-carrito").classList.toggle("oculto", !cant || !tieneRol(...ROLES_VENTAS));
  }

  // ================================================================== INICIO (panel por rol)
  const DESCRIPCION_ROL = {
    ADMIN: "Configura pasarelas de pago y la estrategia de precios.",
    GERENTE: "Supervisa ventas, reportes financieros y alertas de stock.",
    CONTADOR: "Consulta los reportes financieros protegidos.",
    COMPRAS: "Mantiene el inventario y atiende las alertas de reposición.",
    VENDEDOR: "Registra pedidos, cobra y corrige operaciones.",
  };

  function graficoBarras(serie, etiqueta, valor, formatoValor) {
    // Gráfico de barras en SVG puro (sin librerías). Las etiquetas del eje X se espacian.
    if (!serie.length) return `<p class="suave">Sin datos.</p>`;
    const W = 640, H = 220, pad = { l: 8, r: 8, t: 18, b: 34 };
    const max = Math.max(...serie.map(valor), 1);
    const ancho = (W - pad.l - pad.r) / serie.length;
    const cada = Math.ceil(serie.length / 7);
    const barras = serie.map((d, i) => {
      const v = valor(d), h = (v / max) * (H - pad.t - pad.b);
      const x = pad.l + i * ancho + ancho * 0.18, y = H - pad.b - h;
      return `<g><title>${esc(etiqueta(d))}: ${esc(formatoValor(v))}</title>
        <rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${(ancho * 0.64).toFixed(1)}" height="${Math.max(h, v ? 2 : 0).toFixed(1)}" rx="3" class="${v ? "barra-svg" : "barra-svg vacia"}"></rect>
        ${i % cada === 0 || i === serie.length - 1 ? `<text x="${(x + ancho * 0.32).toFixed(1)}" y="${H - 12}" text-anchor="middle">${esc(etiqueta(d))}</text>` : ""}</g>`;
    }).join("");
    return `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="Gráfico de barras">
      <line x1="${pad.l}" x2="${W - pad.r}" y1="${H - pad.b}" y2="${H - pad.b}" class="eje"></line>${barras}</svg>`;
  }
  const diaCorto = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("es-PE", { day: "2-digit", month: "short" });

  async function vistaInicio(vista) {
    const d = await API.dashboard();
    const u = Estado.usuario, f = d.financiero, v = d.ventas, inv = d.inventario;
    const est = v.pedidos_por_estado || {};
    const kpisVentas = f ? `
        <div class="kpi kpi-destacado"><small>Ingresos (últimos ${d.periodo.dias} días)</small><strong>${soles(f.ingresos_netos)}</strong></div>
        <div class="kpi"><small>Pedidos cobrados</small><strong>${f.pedidos_procesados}</strong></div>
        <div class="kpi"><small>Ticket promedio</small><strong>${soles(f.ticket_promedio)}</strong></div>
        <div class="kpi"><small>Pendiente de cobro</small><strong>${soles(f.monto_pendiente_cobro)}</strong></div>` : `
        <div class="kpi kpi-destacado"><small>Pedidos (últimos ${d.periodo.dias} días)</small><strong>${v.total_pedidos}</strong></div>
        <div class="kpi"><small>Procesados</small><strong>${est.PROCESADO || 0}</strong></div>
        <div class="kpi"><small>Pendientes de cobro</small><strong>${est.PENDIENTE || 0}</strong></div>
        <div class="kpi"><small>Unidades vendidas</small><strong>${v.unidades_vendidas}</strong></div>`;

    const acciones = [
      ["carrito", "Nuevo pedido", ROLES_VENTAS], ["catalogo", "Ver catálogo", null], ["pedidos", "Pedidos", ROLES_VENTAS],
      ["inventario", "Inventario", ROLES_INVENTARIO], ["reportes", "Reportes", null], ["configuracion", "Configuración", ["ADMIN"]],
    ].filter(([, , roles]) => !roles || tieneRol(...roles));

    const grafico = f
      ? `<header><h2>Ventas por día</h2>${f.desde_cache ? `<span class="estado estado-ok" title="Servido por el proxy desde caché">desde caché</span>` : ""}</header>
         ${graficoBarras(f.ventas_por_dia, (x) => diaCorto(x.fecha), (x) => x.monto, soles)}
         <p class="suave">Datos entregados por el <strong>Proxy de reportes</strong> (rol ${esc(NOMBRE_ROL[u.rol])}).</p>`
      : `<header><h2>Pedidos por estado</h2></header>
         ${graficoBarras(["PENDIENTE", "PROCESADO", "CANCELADO"].map((e) => ({ e, n: est[e] || 0 })), (x) => x.e.toLowerCase(), (x) => x.n, String)}
         <p class="alerta alerta-info">🔒 Los montos de venta solo los ven Gerente y Contador: el Proxy de reportes entrega a su rol el resumen sin importes.</p>`;

    vista.innerHTML = `
      <div class="bienvenida tarjeta">
        <div><h2>Hola, ${esc(u.nombre.split(" ")[0])}</h2><p class="suave">${esc(NOMBRE_ROL[u.rol])} · ${esc(DESCRIPCION_ROL[u.rol] || "")}</p></div>
        <div class="grupo-btn">${acciones.map(([r, t], i) => `<a class="btn ${i === 0 ? "btn-primario" : ""}" href="#/${r}">${esc(t)}</a>`).join("")}</div>
      </div>
      <div class="kpis">${kpisVentas}
        <a class="kpi kpi-enlace ${inv.stock_bajo ? "kpi-alerta" : ""}" href="#/${tieneRol(...ROLES_INVENTARIO) ? "inventario" : "notificaciones"}">
          <small>Productos con stock bajo</small><strong>${inv.stock_bajo} <span class="suave">de ${inv.productos}</span></strong></a>
      </div>
      <div class="rejilla-2">
        <div class="tarjeta">${grafico}</div>
        <div class="columna">
          <div class="tarjeta"><header><h2>Reposición urgente</h2><span class="suave">Observer</span></header>
            ${inv.criticos.length ? `<div class="tabla-wrap"><table><thead><tr><th>Producto</th><th class="num">Stock</th><th class="num">Mínimo</th></tr></thead><tbody>
              ${inv.criticos.map((p) => `<tr><td>${esc(p.nombre)}<br><span class="suave">${esc(p.sku)}</span></td><td class="num"><span class="estado estado-bajo">${p.stock}</span></td><td class="num">${p.stock_minimo}</td></tr>`).join("")}
              </tbody></table></div>` : `<p class="suave">Todo el inventario está sobre su stock mínimo.</p>`}
          </div>
          <div class="tarjeta"><header><h2>Configuración activa</h2></header>
            <div class="punto"><span>Pasarelas de pago (Adapter)</span><span>${d.pasarelas_activas.map((p) => `<span class="estado estado-ok">${esc(p)}</span>`).join(" ") || `<span class="estado estado-bajo">ninguna</span>`}</span></div>
            <div class="punto"><span>Estrategia de precios (Strategy)</span><strong>${esc(d.estrategia_precios.nombre)}</strong></div>
            <div class="punto"><span>Notificaciones sin leer</span><a href="#/notificaciones">${d.notificaciones_no_leidas}</a></div>
          </div>
        </div>
      </div>`;
  }

  // ================================================================== CATÁLOGO (Iterator)
  async function vistaCatalogo(vista) {
    if (!Estado.categorias) Estado.categorias = await API.categorias();
    const f = Estado.filtros;
    vista.innerHTML = `
      <div class="tarjeta">
        <form id="filtros" class="formulario en-linea">
          <label>Buscar<input name="q" value="${esc(f.q)}" placeholder="Nombre, SKU o descripción"></label>
          <label>Categoría<select name="categoria"><option value="">Todas</option>
            ${Estado.categorias.map((c) => `<option ${c === f.categoria ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></label>
          <label>Precio mín.<input name="precio_min" type="number" min="0" step="0.01" value="${esc(f.precio_min)}"></label>
          <label>Precio máx.<input name="precio_max" type="number" min="0" step="0.01" value="${esc(f.precio_max)}"></label>
          <label>Ordenar por<select name="orden">
            ${[["nombre", "Nombre A-Z"], ["-nombre", "Nombre Z-A"], ["precio", "Precio menor"], ["-precio", "Precio mayor"], ["-stock", "Mayor stock"], ["categoria", "Categoría"]]
              .map(([v, t]) => `<option value="${v}" ${v === f.orden ? "selected" : ""}>${t}</option>`).join("")}</select></label>
          <label>Por página<select name="tamano">${[8, 12, 24].map((n) => `<option ${n == f.tamano ? "selected" : ""}>${n}</option>`).join("")}</select></label>
          <label class="check"><input type="checkbox" name="disponibles" ${f.disponibles ? "checked" : ""}> Solo con stock</label>
          <div class="grupo-btn"><button class="btn btn-primario">Filtrar</button><button type="button" class="btn" id="limpiar">Limpiar</button></div>
        </form>
      </div>
      <div class="tarjeta"><header><div><h2 id="cat-titulo">Productos</h2><span class="suave" id="cat-estrategia"></span></div></header>
        <div id="productos" class="productos"></div><div id="paginacion" class="paginacion"></div></div>`;

    const form = $("#filtros", vista);
    form.onsubmit = (e) => {
      e.preventDefault();
      const d = new FormData(form);
      Object.assign(f, Object.fromEntries(d.entries()), { disponibles: d.has("disponibles"), pagina: 1 });
      cargar();
    };
    $("#limpiar", vista).onclick = () => {
      Object.assign(f, { pagina: 1, q: "", categoria: "", precio_min: "", precio_max: "", disponibles: false, orden: "nombre" });
      vistaCatalogo(vista);
    };

    async function cargar() {
      const r = await API.catalogo(f);
      $("#cat-titulo").textContent = `${r.total} producto${r.total === 1 ? "" : "s"}`;
      $("#cat-estrategia").textContent = `Precios según estrategia: ${r.estrategia.nombre}`;
      const vender = tieneRol(...ROLES_VENTAS);
      $("#productos").innerHTML = r.items.length ? r.items.map((p) => `
        <article class="producto">
          <span class="cat">${esc(p.categoria)} · ${esc(p.sku)}</span>
          <span class="nombre">${esc(p.nombre)}</span>
          <span class="precio">${soles(p.precio_final)}${p.precio_final !== p.precio_base ? `<del>${soles(p.precio_base)}</del>` : ""}</span>
          <div class="pie">
            <span class="estado ${p.stock_bajo ? "estado-bajo" : "estado-ok"}">${p.stock} en stock</span>
            ${vender ? `<button class="btn btn-chico btn-primario" data-agregar="${p.id}" ${p.stock ? "" : "disabled"}>Agregar</button>` : ""}
          </div>
        </article>`).join("") : `<div class="vacio">No hay productos que coincidan con los filtros.</div>`;

      $$("[data-agregar]").forEach((b) => b.onclick = () => {
        const p = r.items.find((x) => x.id == b.dataset.agregar);
        const linea = Estado.carrito.find((i) => i.producto_id === p.id);
        if (linea && linea.cantidad >= p.stock) return toast("No hay más stock disponible de este producto.", "error");
        linea ? linea.cantidad++ : Estado.carrito.push({ producto_id: p.id, nombre: p.nombre, sku: p.sku, precio: p.precio_final, stock: p.stock, cantidad: 1 });
        guardarCarrito();
        toast(`${p.nombre} agregado al pedido.`, "exito");
      });

      const paginas = [];
      for (let i = 1; i <= r.total_paginas; i++) paginas.push(`<button class="btn btn-chico ${i === r.pagina ? "actual" : ""}" data-pag="${i}" aria-label="Página ${i}">${i}</button>`);
      $("#paginacion").innerHTML = `
        <span class="suave">Página ${r.pagina} de ${r.total_paginas}</span>
        <div class="paginas">
          <button class="btn btn-chico" data-pag="${r.pagina - 1}" ${r.tiene_anterior ? "" : "disabled"}>‹ Anterior</button>
          ${paginas.join("")}
          <button class="btn btn-chico" data-pag="${r.pagina + 1}" ${r.tiene_siguiente ? "" : "disabled"}>Siguiente ›</button>
        </div>`;
      $$("[data-pag]").forEach((b) => b.onclick = () => { f.pagina = +b.dataset.pag; cargar(); });
    }
    await cargar();
  }

  // ================================================================== CARRITO -> Crear pedido (Command)
  async function vistaCarrito(vista) {
    const c = Estado.carrito;
    if (!c.length) {
      vista.innerHTML = `<div class="tarjeta vacio">No hay productos en el pedido.<br><br><a class="btn btn-primario" href="#/catalogo">Ir al catálogo</a></div>`;
      return;
    }
    const total = c.reduce((a, i) => a + i.precio * i.cantidad, 0);
    vista.innerHTML = `
      <div class="rejilla-2">
        <div class="tarjeta"><header><h2>Productos</h2><a href="#/catalogo" class="btn btn-chico">+ Agregar más</a></header>
          <div class="tabla-wrap"><table><thead><tr><th>Producto</th><th class="num">Precio</th><th class="num">Cantidad</th><th class="num">Importe</th><th></th></tr></thead><tbody>
          ${c.map((i, idx) => `<tr><td>${esc(i.nombre)}<br><span class="suave">${esc(i.sku)}</span></td><td class="num">${soles(i.precio)}</td>
            <td class="num"><input class="mini" type="number" min="1" max="${i.stock}" value="${i.cantidad}" data-cant="${idx}" aria-label="Cantidad"></td>
            <td class="num">${soles(i.precio * i.cantidad)}</td><td><button class="btn btn-chico btn-peligro" data-quitar="${idx}">Quitar</button></td></tr>`).join("")}
          </tbody></table></div>
          <div class="totales"><span>Total estimado</span><span class="total">${soles(total)}</span></div>
          <p class="suave">El precio final lo calcula el servidor con la estrategia de precios vigente al registrar.</p>
        </div>
        <div class="tarjeta"><h2 style="margin-bottom:1rem">Datos del cliente</h2>
          <form id="form-pedido" class="formulario">
            <label>Cliente / razón social<input name="cliente" required placeholder="Ej. Bodega San Martín"></label>
            <label>Contacto (celular o correo)<input name="cliente_contacto" placeholder="987654321"></label>
            <button class="btn btn-primario btn-bloque">Registrar pedido</button>
            <button type="button" id="encolar-crear" class="btn btn-bloque">Encolar creación (ejecutar después)</button>
          </form>
        </div>
      </div>`;
    $$("[data-cant]", vista).forEach((inp) => inp.onchange = () => {
      const i = c[inp.dataset.cant];
      i.cantidad = Math.max(1, Math.min(i.stock, parseInt(inp.value, 10) || 1));
      guardarCarrito(); vistaCarrito(vista);
    });
    $$("[data-quitar]", vista).forEach((b) => b.onclick = () => { c.splice(b.dataset.quitar, 1); guardarCarrito(); vistaCarrito(vista); });
    const datos = () => {
      const f = new FormData($("#form-pedido"));
      return { cliente: f.get("cliente"), cliente_contacto: f.get("cliente_contacto"),
               items: c.map((i) => ({ producto_id: i.producto_id, cantidad: i.cantidad })) };
    };
    $("#form-pedido").onsubmit = async (e) => {
      e.preventDefault();
      try {
        const p = await API.crearPedido(datos());
        Estado.carrito = []; guardarCarrito();
        toast(`Pedido #${p.id} registrado.`, "exito");
        refrescarNotificaciones();
        location.hash = `#/pedidos/${p.id}`;
      } catch (err) { error(err); }
    };
    $("#encolar-crear").onclick = async () => {
      if (!$("#form-pedido").reportValidity()) return;
      try {
        await API.encolar({ accion: "CREAR", ...datos() });
        Estado.carrito = []; guardarCarrito();
        toast("Creación de pedido agregada a la cola.", "exito");
        location.hash = "#/cola";
      } catch (err) { error(err); }
    };
  }

  // ================================================================== PEDIDOS (Command + Memento + State)
  async function vistaPedidos(vista, idSel) {
    const filtro = sessionStorage.getItem("ts_filtro_pedidos") || "";
    const pedidos = await API.pedidos(filtro);
    vista.innerHTML = `
      <div class="rejilla-2">
        <div class="tarjeta"><header><h2>Pedidos registrados</h2>
          <select id="filtro-estado" aria-label="Filtrar por estado">
            ${["", "PENDIENTE", "PROCESADO", "CANCELADO"].map((e) => `<option value="${e}" ${e === filtro ? "selected" : ""}>${e || "Todos los estados"}</option>`).join("")}
          </select></header>
          <div class="tabla-wrap"><table><thead><tr><th>#</th><th>Cliente</th><th>Estado</th><th class="num">Total</th><th>Fecha</th></tr></thead><tbody>
          ${pedidos.map((p) => `<tr class="clic ${p.id == idSel ? "seleccionada" : ""}" data-id="${p.id}"><td>${p.id}</td><td>${esc(p.cliente)}</td><td>${estadoChip(p.estado)}</td><td class="num">${soles(p.total)}</td><td class="suave">${fecha(p.creado_en)}</td></tr>`).join("")
            || `<tr><td colspan="5" class="vacio">No hay pedidos.</td></tr>`}
          </tbody></table></div></div>
        <div id="detalle">${idSel ? "" : `<div class="tarjeta vacio">Seleccione un pedido para ver su detalle, ejecutar acciones o restaurarlo.</div>`}</div>
      </div>`;
    $("#filtro-estado").onchange = (e) => { sessionStorage.setItem("ts_filtro_pedidos", e.target.value); vistaPedidos(vista, idSel); };
    $$("tr[data-id]", vista).forEach((tr) => tr.onclick = () => { location.hash = `#/pedidos/${tr.dataset.id}`; });
    if (idSel) await pintarDetalle(+idSel, vista);
  }

  async function pintarDetalle(id, vista) {
    const p = await API.pedido(id);
    const a = new Set(p.acciones_permitidas);
    const deshacible = p.historial.some((h) => !h.deshecho && h.comando !== "DESHACER");
    $("#detalle").innerHTML = `
      <div class="tarjeta">
        <header><div><h2>Pedido #${p.id} ${estadoChip(p.estado)}</h2><span class="suave">${esc(p.cliente)} ${p.cliente_contacto ? "· " + esc(p.cliente_contacto) : ""} · ${fecha(p.creado_en)}</span></div></header>
        <div class="tabla-wrap"><table><thead><tr><th>Producto</th><th class="num">Cant.</th><th class="num">P. unit.</th><th class="num">Importe</th></tr></thead><tbody>
          ${p.items.map((i) => `<tr><td>${esc(i.producto)}</td><td class="num">${i.cantidad}</td><td class="num">${soles(i.precio_unitario)}</td><td class="num">${soles(i.importe)}</td></tr>`).join("")}
        </tbody></table></div>
        <div class="totales">
          <span>Subtotal</span><span>${soles(p.subtotal)}</span>
          <span>Descuento (${p.descuento_pct}%)</span><span>- ${soles(p.monto_descuento)}</span>
          <span class="total">Total</span><span class="total">${soles(p.total)}</span>
        </div>
        <p class="suave">Estrategia de precio: ${esc(p.estrategia_precio)}${p.metodo_pago ? ` · Pagado con ${esc(p.metodo_pago)}` : ""}</p>
        <div class="grupo-btn" style="margin-top:.8rem">
          ${a.has("procesar") ? `<button class="btn btn-primario" data-acc="procesar">Procesar pago</button>` : ""}
          ${a.has("aplicar_descuento") ? `<button class="btn" data-acc="descuento">Aplicar descuento</button>` : ""}
          ${a.has("cancelar") ? `<button class="btn btn-peligro" data-acc="cancelar">Cancelar pedido</button>` : ""}
          <button class="btn" data-acc="deshacer" ${deshacible ? "" : "disabled"}>↶ Deshacer última acción</button>
        </div>
        ${!a.size ? `<p class="alerta alerta-info" style="margin-top:.8rem">Pedido cancelado: no admite más acciones, pero puede restaurarlo a un punto anterior.</p>` : ""}
      </div>
      <div class="tarjeta"><h3 style="margin-bottom:.7rem">Puntos de restauración</h3>
        ${p.puntos_restauracion.map((m) => `<div class="punto"><div><strong>${esc(m.etiqueta)}</strong><br>
          <span class="suave">${fecha(m.creado_en)} · ${esc(m.estado)} · desc. ${m.descuento_pct}% · ${soles(m.total)}</span></div>
          <button class="btn btn-chico" data-restaurar="${m.id}">Restaurar</button></div>`).join("") || `<p class="suave">Sin puntos.</p>`}
      </div>
      <div class="tarjeta"><h3 style="margin-bottom:.7rem">Historial de comandos</h3>
        <ol class="linea-tiempo">${p.historial.map((h) => `<li class="${h.deshecho ? "deshecho" : ""} ${esc(h.comando)}">${esc(h.descripcion)}<small>${esc(h.comando)} · ${esc(h.usuario || "")} · ${fecha(h.creado_en)}${h.deshecho ? " · deshecho" : ""}</small></li>`).join("")}</ol>
        ${p.pagos.length ? `<h3 style="margin:1rem 0 .5rem">Pagos</h3>${p.pagos.map((g) => `<div class="punto"><span>${esc(g.pasarela)} · ${esc(g.referencia)}</span><span>${soles(g.monto)} <span class="estado ${g.estado === "APROBADO" ? "estado-ok" : "estado-CANCELADO"}">${esc(g.estado)}</span></span></div>`).join("")}` : ""}
      </div>`;

    const recargar = async (msg) => { toast(msg, "exito"); refrescarNotificaciones(); await vistaPedidos(vista, id); };
    const acciones = {
      procesar: () => modalPago(p, () => recargar(`Pedido #${id} procesado.`)),
      descuento: () => abrirModal("Aplicar descuento", `
        <form class="formulario" id="f-desc"><label>Porcentaje de descuento<input name="pct" type="number" min="0.5" max="90" step="0.5" required value="5"></label>
        <button class="btn btn-primario">Aplicar</button></form>`, (m) => {
          $("#f-desc", m).onsubmit = async (e) => {
            e.preventDefault();
            try { await API.descuento(id, +new FormData(e.target).get("pct")); cerrarModal(); recargar("Descuento aplicado."); } catch (err) { error(err); }
          };
        }),
      cancelar: async () => {
        if (!await confirmar("Cancelar pedido", `Se devolverá el stock${p.estado === "PROCESADO" ? " y se reembolsará el pago" : ""}. Podrá deshacerlo después.`, "Cancelar pedido", true)) return;
        try { await API.cancelar(id); recargar("Pedido cancelado."); } catch (err) { error(err); }
      },
      deshacer: async () => { try { await API.deshacer(id); recargar("Se deshizo la última acción."); } catch (err) { error(err); } },
    };
    $$("[data-acc]").forEach((b) => b.onclick = acciones[b.dataset.acc]);
    $$("[data-restaurar]").forEach((b) => b.onclick = async () => {
      if (!await confirmar("Restaurar pedido", "El pedido volverá exactamente a ese estado (stock y pagos se ajustan). Esta restauración también se puede deshacer.", "Restaurar")) return;
      try { await API.restaurar(id, b.dataset.restaurar); recargar("Pedido restaurado."); } catch (err) { error(err); }
    });
  }

  async function modalPago(pedido, alTerminar, soloDatos) {
    const pasarelas = await API.pasarelasHabilitadas();
    if (!pasarelas.length) return toast("No hay pasarelas de pago habilitadas. Pida al administrador que active una.", "error");
    abrirModal(soloDatos ? "Datos de pago" : `Procesar pago · ${soles(pedido.total)}`, `
      <form class="formulario" id="f-pago">
        <label>Pasarela<select name="pasarela">${pasarelas.map((g) => `<option value="${g.codigo}">${esc(g.nombre)}</option>`).join("")}</select></label>
        <div id="campos-pago" class="formulario"></div>
        <p class="suave">Entorno de demostración: los cobros se simulan con los SDK de prueba.</p>
        <button class="btn btn-primario">${soloDatos ? "Agregar a la cola" : "Cobrar"}</button>
      </form>`, (m) => {
      const sel = $("select", m);
      const pintar = () => {
        const g = pasarelas.find((x) => x.codigo === sel.value);
        $("#campos-pago", m).innerHTML = g.campos.map((c) => `<label>${esc(c.etiqueta)}<input name="${esc(c.nombre)}" type="${esc(c.tipo)}" placeholder="${esc(c.ejemplo)}" required></label>`).join("");
      };
      sel.onchange = pintar; pintar();
      $("#f-pago", m).onsubmit = async (e) => {
        e.preventDefault();
        const d = Object.fromEntries(new FormData(e.target).entries());
        const pasarela = d.pasarela; delete d.pasarela;
        if (soloDatos) { cerrarModal(); return alTerminar(pasarela, d); }
        try { await API.procesar(pedido.id, pasarela, d); cerrarModal(); alTerminar(); } catch (err) { error(err); }
      };
    });
  }

  // ================================================================== COLA DE COMANDOS
  async function vistaCola(vista) {
    const [cola, historial, pedidos] = await Promise.all([API.cola(), API.historial(), API.pedidos()]);
    const activos = pedidos.filter((p) => p.estado !== "CANCELADO");
    vista.innerHTML = `
      <div class="rejilla-2">
        <div class="tarjeta"><header><h2>Encolar acción</h2></header>
          <p class="suave">Cada acción es un objeto Comando: puede guardarse en la cola y ejecutarse más tarde en lote.</p>
          <form id="f-cola" class="formulario en-linea">
            <label>Acción<select name="accion"><option value="DESCUENTO">Aplicar descuento</option><option value="PROCESAR">Procesar pago</option><option value="CANCELAR">Cancelar</option></select></label>
            <label>Pedido<select name="pedido_id">${activos.map((p) => `<option value="${p.id}">#${p.id} · ${esc(p.cliente)} (${p.estado})</option>`).join("")}</select></label>
            <label id="lbl-pct">Descuento %<input name="porcentaje" type="number" min="0.5" max="90" step="0.5" value="5"></label>
            <button class="btn btn-primario">Encolar</button>
          </form>
        </div>
        <div class="tarjeta"><header><h2>Cola pendiente (${cola.length})</h2>
          <div class="grupo-btn"><button class="btn btn-primario" id="ejecutar" ${cola.length ? "" : "disabled"}>Ejecutar cola</button><button class="btn" id="vaciar" ${cola.length ? "" : "disabled"}>Vaciar</button></div></header>
          <ol class="linea-tiempo">${cola.map((c) => `<li>${esc(c.descripcion)}<small>${esc(c.comando)}</small></li>`).join("") || `<p class="suave">La cola está vacía.</p>`}</ol>
          <div id="resultados"></div>
        </div>
      </div>
      <div class="tarjeta"><header><h2>Historial global de comandos</h2></header>
        <div class="tabla-wrap"><table><thead><tr><th>#</th><th>Pedido</th><th>Comando</th><th>Descripción</th><th>Usuario</th><th>Fecha</th></tr></thead><tbody>
        ${historial.map((h) => `<tr><td>${h.id}</td><td><a href="#/pedidos/${h.pedido_id}">#${h.pedido_id}</a></td><td><span class="estado ${h.deshecho ? "estado-CANCELADO" : "estado-ok"}">${esc(h.comando)}</span></td><td>${esc(h.descripcion)}${h.deshecho ? " <span class='suave'>(deshecho)</span>" : ""}</td><td>${esc(h.usuario || "")}</td><td class="suave">${fecha(h.creado_en)}</td></tr>`).join("")}
        </tbody></table></div></div>`;
    const form = $("#f-cola");
    form.accion.onchange = () => $("#lbl-pct").classList.toggle("oculto", form.accion.value !== "DESCUENTO");
    form.onsubmit = async (e) => {
      e.preventDefault();
      const base = { accion: form.accion.value, pedido_id: +form.pedido_id.value };
      if (!base.pedido_id) return toast("No hay pedidos activos.", "error");
      const enviar = async (extra) => { try { await API.encolar({ ...base, ...extra }); toast("Acción encolada.", "exito"); vistaCola(vista); } catch (err) { error(err); } };
      if (base.accion === "PROCESAR") return modalPago({ id: base.pedido_id }, (pasarela, datos_pago) => enviar({ pasarela, datos_pago }), true);
      enviar(base.accion === "DESCUENTO" ? { porcentaje: +form.porcentaje.value } : {});
    };
    $("#ejecutar").onclick = async () => {
      try {
        const res = await API.ejecutarCola();
        await vistaCola(vista);
        $("#resultados").innerHTML = `<h3 style="margin:1rem 0 .5rem">Resultado de la ejecución</h3>` + res.map((r) =>
          `<div class="punto"><span>${esc(r.descripcion)}</span><span class="estado ${r.ok ? "estado-ok" : "estado-bajo"}">${r.ok ? "OK" : esc(r.error)}</span></div>`).join("");
        refrescarNotificaciones();
      } catch (err) { error(err); }
    };
    $("#vaciar").onclick = async () => { await API.limpiarCola(); vistaCola(vista); };
  }

  // ================================================================== INVENTARIO (Observer)
  async function vistaInventario(vista) {
    const soloBajo = sessionStorage.getItem("ts_solo_bajo") === "1";
    const productos = await API.inventario(soloBajo);
    const bajos = productos.filter((p) => p.stock_bajo).length;
    vista.innerHTML = `
      ${bajos ? `<p class="alerta alerta-aviso">${bajos} producto(s) por debajo del stock mínimo. Gerencia y Compras ya fueron notificados.</p>` : ""}
      <div class="tarjeta"><header><h2>Stock por producto</h2>
        <div class="grupo-btn"><label class="check"><input type="checkbox" id="solo-bajo" ${soloBajo ? "checked" : ""}> Solo stock bajo</label>
        ${tieneRol("ADMIN", "GERENTE") ? `<button class="btn btn-primario" id="nuevo">+ Nuevo producto</button>` : ""}</div></header>
        <div class="tabla-wrap"><table><thead><tr><th>SKU</th><th>Producto</th><th>Categoría</th><th class="num">Stock</th><th>Estado</th><th>Stock mínimo</th><th>Ajustar stock (+ / −)</th></tr></thead><tbody>
        ${productos.map((p) => `<tr><td>${esc(p.sku)}</td><td>${esc(p.nombre)}</td><td>${esc(p.categoria)}</td><td class="num"><strong>${p.stock}</strong></td>
          <td><span class="estado ${p.stock_bajo ? "estado-bajo" : "estado-ok"}">${p.stock_bajo ? "Stock bajo" : "OK"}</span></td>
          <td><div class="grupo-btn"><input class="mini" type="number" min="0" value="${p.stock_minimo}" data-min="${p.id}" aria-label="Stock mínimo de ${esc(p.nombre)}"><button class="btn btn-chico" data-guardar-min="${p.id}">Guardar</button></div></td>
          <td><div class="grupo-btn"><input class="mini" type="number" step="1" placeholder="+10" data-aj="${p.id}" aria-label="Ajuste de ${esc(p.nombre)}"><button class="btn btn-chico" data-aplicar="${p.id}">Aplicar</button></div></td></tr>`).join("")
          || `<tr><td colspan="7" class="vacio">Sin productos.</td></tr>`}
        </tbody></table></div></div>`;
    $("#solo-bajo").onchange = (e) => { sessionStorage.setItem("ts_solo_bajo", e.target.checked ? "1" : "0"); vistaInventario(vista); };
    $$("[data-guardar-min]").forEach((b) => b.onclick = async () => {
      try { await API.stockMinimo(b.dataset.guardarMin, +$(`[data-min="${b.dataset.guardarMin}"]`).value); toast("Stock mínimo actualizado.", "exito"); refrescarNotificaciones(); vistaInventario(vista); } catch (err) { error(err); }
    });
    $$("[data-aplicar]").forEach((b) => b.onclick = async () => {
      const v = parseInt($(`[data-aj="${b.dataset.aplicar}"]`).value, 10);
      if (!v) return toast("Ingrese una cantidad distinta de 0 (negativa para retirar).", "error");
      try { await API.ajustarStock(b.dataset.aplicar, v, "Ajuste manual"); toast("Stock ajustado.", "exito"); refrescarNotificaciones(); vistaInventario(vista); } catch (err) { error(err); }
    });
    const nuevo = $("#nuevo");
    if (nuevo) nuevo.onclick = () => abrirModal("Nuevo producto", `
      <form class="formulario" id="f-prod">
        <label>SKU<input name="sku" required></label><label>Nombre<input name="nombre" required></label>
        <label>Categoría<input name="categoria" required list="cats"></label>
        <datalist id="cats">${(Estado.categorias || []).map((c) => `<option>${esc(c)}</option>`).join("")}</datalist>
        <label>Precio base (S/)<input name="precio_base" type="number" min="0.01" step="0.01" required></label>
        <label>Stock inicial<input name="stock" type="number" min="0" value="0"></label>
        <label>Stock mínimo<input name="stock_minimo" type="number" min="0" value="5"></label>
        <label>Demanda (0-100)<input name="demanda" type="number" min="0" max="100" value="50"></label>
        <button class="btn btn-primario">Guardar</button></form>`, (m) => {
      $("#f-prod", m).onsubmit = async (e) => {
        e.preventDefault();
        try { await API.crearProducto(Object.fromEntries(new FormData(e.target).entries())); cerrarModal(); Estado.categorias = null; toast("Producto creado.", "exito"); vistaInventario(vista); } catch (err) { error(err); }
      };
    });
  }

  // ================================================================== NOTIFICACIONES
  async function vistaNotificaciones(vista) {
    const n = await API.notificaciones();
    vista.innerHTML = `<div class="tarjeta"><header><h2>${n.no_leidas} sin leer</h2>
      <button class="btn" id="leer" ${n.no_leidas ? "" : "disabled"}>Marcar todas como leídas</button></header>
      ${n.items.map((x) => `<div class="punto"><div>${x.leida ? "" : "<span class='badge badge-alerta'>!</span> "}${esc(x.mensaje)}<br><span class="suave">${fecha(x.creado_en)}</span></div></div>`).join("")
        || `<div class="vacio">No tiene notificaciones. Las alertas de stock bajo llegan a los roles Gerente y Compras.</div>`}</div>`;
    $("#leer").onclick = async () => { await API.marcarLeidas(); refrescarNotificaciones(); vistaNotificaciones(vista); };
  }

  // ================================================================== REPORTES (Proxy)
  function barras(obj, formato = soles) {
    const ent = Object.entries(obj || {});
    if (!ent.length) return `<p class="suave">Sin datos en el periodo.</p>`;
    const max = Math.max(...ent.map(([, v]) => v)) || 1;
    return `<div class="barras">${ent.map(([k, v]) => `<div class="barra-fila"><span>${esc(k)}</span><div class="pista"><div class="relleno" style="width:${(v / max) * 100}%"></div></div><span class="num">${formato(v)}</span></div>`).join("")}</div>`;
  }

  async function vistaReportes(vista) {
    const rango = JSON.parse(sessionStorage.getItem("ts_rango") || "{}");
    vista.innerHTML = `
      <div class="tarjeta"><form id="f-rango" class="formulario en-linea">
        <label>Desde<input type="date" name="desde" value="${esc(rango.desde || "")}"></label>
        <label>Hasta<input type="date" name="hasta" value="${esc(rango.hasta || "")}"></label>
        <div class="grupo-btn"><button class="btn btn-primario">Consultar</button><button class="btn" type="button" id="todo">Todo el periodo</button></div>
      </form></div>
      <div id="rep-resumen"></div><div id="rep-financiero"></div><div id="rep-auditoria"></div>`;
    $("#f-rango").onsubmit = (e) => { e.preventDefault(); sessionStorage.setItem("ts_rango", JSON.stringify(Object.fromEntries(new FormData(e.target).entries()))); vistaReportes(vista); };
    $("#todo").onclick = () => { sessionStorage.removeItem("ts_rango"); vistaReportes(vista); };

    try {
      const r = await API.reporteResumen(rango);
      $("#rep-resumen").innerHTML = `<div class="kpis">
        <div class="kpi"><small>Pedidos en el periodo</small><strong>${r.total_pedidos}</strong></div>
        ${["PENDIENTE", "PROCESADO", "CANCELADO"].map((e) => `<div class="kpi"><small>${e.toLowerCase()}s</small><strong>${r.pedidos_por_estado[e] || 0}</strong></div>`).join("")}
        <div class="kpi"><small>Unidades vendidas</small><strong>${r.unidades_vendidas}</strong></div></div>`;
    } catch (e) { $("#rep-resumen").innerHTML = `<p class="alerta alerta-error">${esc(e.message)}</p>`; }

    try {
      const f = await API.reporteFinanciero(rango);
      $("#rep-financiero").innerHTML = `
        <div class="kpis" style="margin-bottom:1.25rem">
          <div class="kpi"><small>Ingresos netos</small><strong>${soles(f.ingresos_netos)}</strong></div>
          <div class="kpi"><small>Ticket promedio</small><strong>${soles(f.ticket_promedio)}</strong></div>
          <div class="kpi"><small>Descuentos otorgados</small><strong>${soles(f.descuentos_otorgados)}</strong></div>
          <div class="kpi"><small>Pendiente de cobro</small><strong>${soles(f.monto_pendiente_cobro)}</strong></div>
          <div class="kpi"><small>Reembolsos</small><strong>${soles(f.reembolsos)}</strong></div>
          <div class="kpi"><small>Inventario valorizado</small><strong>${soles(f.inventario_valorizado)}</strong></div>
        </div>
        <div class="rejilla-2">
          <div class="tarjeta"><header><h2>Ventas por pasarela</h2>${f.desde_cache ? `<span class="estado estado-ok" title="Servido por el proxy desde caché">desde caché</span>` : ""}</header>${barras(f.ventas_por_pasarela)}
            <h2 style="margin:1.25rem 0 .8rem">Ventas por día</h2>${barras(f.ventas_por_dia)}</div>
          <div class="tarjeta"><h2 style="margin-bottom:.8rem">Productos más vendidos</h2>
            <div class="tabla-wrap"><table><thead><tr><th>Producto</th><th class="num">Unid.</th><th class="num">Importe</th></tr></thead><tbody>
            ${f.top_productos.map((t) => `<tr><td>${esc(t.producto)}</td><td class="num">${t.unidades}</td><td class="num">${soles(t.importe)}</td></tr>`).join("") || `<tr><td colspan="3" class="vacio">Sin ventas.</td></tr>`}
            </tbody></table></div></div>
        </div>`;
    } catch (e) {
      $("#rep-financiero").innerHTML = `<div class="tarjeta"><h2>Reporte financiero completo</h2>
        <p class="alerta alerta-aviso" style="margin-top:.8rem">🔒 ${esc(e.message)}</p>
        <p class="suave">El acceso está controlado por un proxy de seguridad que valida su credencial y rol; cada intento queda auditado.</p></div>`;
    }

    if (tieneRol("ADMIN", "GERENTE")) {
      const aud = await API.auditoria();
      $("#rep-auditoria").innerHTML = `<div class="tarjeta"><header><h2>Auditoría de accesos a reportes</h2></header>
        <div class="tabla-wrap"><table><thead><tr><th>Fecha</th><th>Usuario</th><th>Reporte</th><th>Resultado</th><th>Detalle</th></tr></thead><tbody>
        ${aud.map((a) => `<tr><td class="suave">${fecha(a.creado_en)}</td><td>${esc(a.username || "anónimo")}</td><td>${esc(a.reporte)}</td>
          <td><span class="estado ${a.permitido ? "estado-ok" : "estado-bajo"}">${a.permitido ? "Permitido" : "Denegado"}</span></td><td class="suave">${esc(a.motivo)}${a.desde_cache ? " (caché)" : ""}</td></tr>`).join("")}
        </tbody></table></div></div>`;
    }
  }

  // ================================================================== CONFIGURACIÓN (Adapter + Strategy)
  async function vistaConfiguracion(vista) {
    const [pasarelas, est, params] = await Promise.all([API.pasarelas(), API.estrategia(), API.parametros()]);
    const actual = est.actual.codigo;
    vista.innerHTML = `
      <div class="rejilla-2">
        <div class="tarjeta"><header><h2>Pasarelas de pago</h2></header>
          <p class="suave">Todas se integran mediante un adaptador común. Las deshabilitadas no aparecen al cobrar.</p>
          ${pasarelas.map((g) => `<div class="punto"><div><strong>${esc(g.nombre)}</strong><br><span class="suave">Código ${esc(g.codigo)} · requiere: ${g.campos.map((c) => esc(c.etiqueta)).join(", ")}</span></div>
            <label class="switch" title="${g.habilitada ? "Deshabilitar" : "Habilitar"}"><input type="checkbox" data-pasarela="${g.codigo}" ${g.habilitada ? "checked" : ""} aria-label="Habilitar ${esc(g.nombre)}"><span></span></label></div>`).join("")}
        </div>
        <div class="tarjeta"><header><h2>Estrategia de precios</h2><span class="estado estado-ok">Activa: ${esc(est.actual.nombre)}</span></header>
          <form id="f-est" class="formulario">
            ${est.disponibles.map((d) => `<label class="check"><input type="radio" name="codigo" value="${d.codigo}" ${d.codigo === actual ? "checked" : ""}> ${esc(d.nombre)}</label>`).join("")}
            <div class="formulario en-linea">
              <label data-param="DESCUENTO">Descuento %<input name="descuento_porcentaje" type="number" min="0" max="99" step="0.5" value="${esc(params.descuento_porcentaje)}"></label>
              <label data-param="DINAMICO">Factor temporada<input name="factor_temporada" type="number" min="0.1" max="3" step="0.05" value="${esc(params.factor_temporada)}"></label>
              <label data-param="DINAMICO">Sensibilidad demanda<input name="sensibilidad_demanda" type="number" min="0" max="1" step="0.05" value="${esc(params.sensibilidad_demanda)}"></label>
            </div>
            <p class="suave" id="ayuda-est"></p>
            <button class="btn btn-primario">Guardar estrategia</button>
          </form>
        </div>
      </div>`;
    $$("[data-pasarela]").forEach((chk) => chk.onchange = async () => {
      try { await API.cambiarPasarela(chk.dataset.pasarela, chk.checked); toast(`${chk.dataset.pasarela} ${chk.checked ? "habilitada" : "deshabilitada"}.`, "exito"); }
      catch (err) { chk.checked = !chk.checked; error(err); }
    });
    const form = $("#f-est");
    const ayudas = { ESTANDAR: "Se cobra el precio base de cada producto.", DESCUENTO: "Aplica el mismo % de descuento a todo el catálogo.",
                     DINAMICO: "Precio = base × (1 ± sensibilidad según demanda del producto) × factor de temporada." };
    const sync = () => {
      const c = form.codigo.value;
      $$("[data-param]", form).forEach((l) => l.classList.toggle("oculto", l.dataset.param !== c));
      $("#ayuda-est").textContent = ayudas[c] || "";
    };
    $$("input[name=codigo]", form).forEach((r) => r.onchange = sync); sync();
    form.onsubmit = async (e) => {
      e.preventDefault();
      const d = Object.fromEntries(new FormData(form).entries());
      const parametros = {};
      $$("[data-param]:not(.oculto) input", form).forEach((i) => parametros[i.name] = +i.value);
      try { await API.cambiarEstrategia(d.codigo, parametros); toast("Estrategia de precios actualizada.", "exito"); vistaConfiguracion(vista); } catch (err) { error(err); }
    };
  }

  iniciar();
})();
