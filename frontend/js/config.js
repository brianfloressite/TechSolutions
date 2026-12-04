/* Configuración del frontend.
 * API_BASE = dirección del backend (API REST).
 *  - Vacío ("")  -> el frontend lo sirve el mismo backend Flask (http://localhost:5000)
 *                   o nginx con proxy /api (docker compose, http://localhost:8080).
 *  - "http://localhost:5000" -> el frontend se ejecuta aparte, por ejemplo con
 *                   `python -m http.server 5500` dentro de la carpeta frontend/.
 * Puede fijarlo manualmente aquí si despliega el backend en otro servidor. */
window.API_BASE = window.API_BASE ?? (
  location.protocol === "file:" || location.port === "5500" ? "http://localhost:5000" : ""
);
