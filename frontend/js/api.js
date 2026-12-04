/* Cliente HTTP de la API REST. Única puerta de acceso al backend desde la UI. */
const API = (() => {
  const BASE = (window.API_BASE || "") + "/api";
  let token = sessionStorage.getItem("ts_token");

  async function solicitar(metodo, ruta, cuerpo) {
    const opciones = { method: metodo, headers: { "Content-Type": "application/json" } };
    if (token) opciones.headers.Authorization = `Bearer ${token}`;
    if (cuerpo !== undefined) opciones.body = JSON.stringify(cuerpo);
    const resp = await fetch(BASE + ruta, opciones);
    const datos = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      const err = new Error(datos.mensaje || `Error ${resp.status}`);
      err.status = resp.status;
      err.codigo = datos.error;
      if (resp.status === 401 && ruta !== "/auth/login") window.dispatchEvent(new Event("sesion-expirada"));
      throw err;
    }
    return datos;
  }

  const qs = (params) => {
    const p = Object.entries(params || {}).filter(([, v]) => v !== "" && v !== null && v !== undefined && v !== false);
    return p.length ? "?" + new URLSearchParams(p).toString() : "";
  };

  return {
    setToken(t) { token = t; t ? sessionStorage.setItem("ts_token", t) : sessionStorage.removeItem("ts_token"); },
    get token() { return token; },
    login: (username, password) => solicitar("POST", "/auth/login", { username, password }),
    perfil: () => solicitar("GET", "/auth/perfil"),
    dashboard: () => solicitar("GET", "/dashboard"),
    salud: () => solicitar("GET", "/salud"),
    catalogo: (params) => solicitar("GET", "/catalogo" + qs(params)),
    categorias: () => solicitar("GET", "/catalogo/categorias"),
    pedidos: (estado) => solicitar("GET", "/pedidos" + qs({ estado })),
    pedido: (id) => solicitar("GET", `/pedidos/${id}`),
    crearPedido: (datos) => solicitar("POST", "/pedidos", datos),
    procesar: (id, pasarela, datos_pago) => solicitar("POST", `/pedidos/${id}/procesar`, { pasarela, datos_pago }),
    descuento: (id, porcentaje) => solicitar("POST", `/pedidos/${id}/descuento`, { porcentaje }),
    cancelar: (id) => solicitar("POST", `/pedidos/${id}/cancelar`),
    deshacer: (id) => solicitar("POST", `/pedidos/${id}/deshacer`),
    restaurar: (id, mementoId) => solicitar("POST", `/pedidos/${id}/restaurar/${mementoId}`),
    historial: () => solicitar("GET", "/pedidos/historial"),
    cola: () => solicitar("GET", "/pedidos/cola"),
    encolar: (datos) => solicitar("POST", "/pedidos/cola", datos),
    ejecutarCola: () => solicitar("POST", "/pedidos/cola/ejecutar"),
    limpiarCola: () => solicitar("DELETE", "/pedidos/cola"),
    inventario: (bajo) => solicitar("GET", "/inventario" + qs({ bajo: bajo ? 1 : "" })),
    ajustarStock: (id, cantidad, motivo) => solicitar("POST", `/inventario/${id}/ajuste`, { cantidad, motivo }),
    stockMinimo: (id, stock_minimo) => solicitar("PUT", `/inventario/${id}/minimo`, { stock_minimo }),
    crearProducto: (datos) => solicitar("POST", "/inventario", datos),
    notificaciones: () => solicitar("GET", "/notificaciones"),
    marcarLeidas: (ids) => solicitar("POST", "/notificaciones/leidas", { ids }),
    reporteResumen: (p) => solicitar("GET", "/reportes/resumen" + qs(p)),
    reporteFinanciero: (p) => solicitar("GET", "/reportes/financiero" + qs(p)),
    auditoria: () => solicitar("GET", "/reportes/auditoria"),
    pasarelasHabilitadas: () => solicitar("GET", "/pagos/pasarelas"),
    pasarelas: () => solicitar("GET", "/config/pasarelas"),
    cambiarPasarela: (codigo, habilitada) => solicitar("PUT", `/config/pasarelas/${codigo}`, { habilitada }),
    estrategia: () => solicitar("GET", "/config/estrategia-precios"),
    cambiarEstrategia: (codigo, parametros) => solicitar("PUT", "/config/estrategia-precios", { codigo, parametros }),
    parametros: () => solicitar("GET", "/config/parametros"),
  };
})();
