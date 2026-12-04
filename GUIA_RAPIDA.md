# Guía rápida para ejecutar TechSolutions (sin conocimientos de sistemas)

Esta guía es para **Windows**. Los pasos 1 a 4 se hacen **una sola vez**. Después, para usar el
sistema, basta con el paso 5.

---

## Paso 1. Instalar Python 3.12 (una sola vez)

1. Entre a **https://www.python.org/downloads/release/python-31210/**
2. Baje hasta el final y haga clic en **"Windows installer (64-bit)"**.
3. Abra el archivo descargado.
4. **Importante:** marque la casilla **"Add python.exe to PATH"** (abajo de la ventana).
5. Haga clic en **"Install Now"** y espere a que diga *Setup was successful*.

> Use la versión **3.12**. Las versiones más nuevas (3.14, 3.15) todavía no son compatibles con
> todas las librerías.

## Paso 2. Instalar MySQL (una sola vez, recomendado)

1. Entre a **https://dev.mysql.com/downloads/mysql/**
2. Elija la versión **8.4 LTS**, sistema **Microsoft Windows**, y descargue el **MSI Installer**.
   Si le pide iniciar sesión, haga clic en **"No thanks, just start my download"**.
3. Abra el archivo, acepte con **Next** y elija **Typical**.
4. En el **MySQL Configurator** pulse **Next** en todas las pantallas, excepto en:
   * **Accounts and Roles:** escriba una contraseña para *root* y **anótela**.
   * **Sample Databases:** deje las casillas sin marcar.
5. En **Apply Configuration** pulse **Execute** y luego **Finish**.
6. Agregue MySQL al PATH: tecla Windows → escriba **variables de entorno** → *Editar las variables
   de entorno del sistema* → **Variables de entorno** → en *Variables del sistema* seleccione
   **Path** → **Editar** → **Nuevo** → pegue `C:\Program Files\MySQL\MySQL Server 8.4\bin` →
   **Aceptar** tres veces.

> Si no instala MySQL, el sistema igual funciona: `INSTALAR.bat` detecta que falta y usa una base
> de datos en un archivo (SQLite).

## Paso 3. Copiar el proyecto (una sola vez)

Descomprima **techsolutions.zip** (clic derecho → *Extraer todo*) y abra la carpeta
**techsolutions**. Debe ver **INSTALAR.bat**, **INICIAR.bat** y **DETENER.bat**.

## Paso 4. Instalar el sistema (una sola vez)

1. Haga **doble clic en INSTALAR.bat**.
   *Si Windows muestra "Windows protegió su PC": **Más información** → **Ejecutar de todas formas**.*
2. Cuando lo pida, escriba la **contraseña de root** de MySQL y pulse **Enter**
   (mientras escribe no se ve nada; es normal).
3. Espere hasta que aparezca **LISTO** y pulse cualquier tecla.

## Paso 5. Usar el sistema (cada vez)

1. Haga **doble clic en INICIAR.bat**.
2. Se abren **dos ventanas negras** (Backend y Frontend): **no las cierre** mientras use el sistema.
3. A los pocos segundos se abre el navegador en **http://localhost:5500**.
4. Ingrese con un usuario de demostración, por ejemplo **gerente / gerente123**.

**Para terminar:** doble clic en **DETENER.bat**.

---

## Usuarios de demostración

| Usuario | Contraseña | Qué puede hacer |
|---|---|---|
| admin | admin123 | Activar/desactivar pasarelas de pago y elegir la política de precios |
| gerente | gerente123 | Ver el panel con ingresos, reportes financieros y alertas de stock |
| contador | contador123 | Ver los reportes financieros |
| compras | compras123 | Ajustar el inventario y el stock mínimo |
| vendedor | vendedor123 | Registrar pedidos, cobrar con Yape/Plin/PayPal y deshacer cambios |

## Si algo sale mal

| Lo que ve | Qué hacer |
|---|---|
| "Falta Python 3.12" | Repita el paso 1 y marque **"Add python.exe to PATH"**. |
| "No se encontró MySQL" | Repita el punto 6 del paso 2 y reinicie la PC (o continúe con SQLite). |
| "No se pudo crear la base de datos" | La contraseña de root no es correcta. Vuelva a ejecutar INSTALAR.bat. |
| La página dice "Failed to fetch" o no inicia sesión | Una ventana negra se cerró: DETENER.bat y luego INICIAR.bat. |
| La ventana *Backend* muestra "Can't connect to MySQL" | MySQL está apagado: tecla Windows → **Servicios** → **MySQL84** → **Iniciar**. |
| Quiero comprobar la base de datos | Abra http://localhost:5000/api/salud : debe decir `"motor": "mysql"`. |
