-- TechSolutions - esquema para mysql
-- Generado con backend/scripts/exportar_sql.py

CREATE DATABASE IF NOT EXISTS techsolutions CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE techsolutions;

CREATE TABLE configuracion (
	clave VARCHAR(60) NOT NULL, 
	valor VARCHAR(255) NOT NULL, 
	descripcion VARCHAR(255), 
	PRIMARY KEY (clave)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE pasarelas_pago (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	codigo VARCHAR(20) NOT NULL, 
	nombre VARCHAR(60) NOT NULL, 
	habilitada BOOL NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (codigo)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE productos (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	sku VARCHAR(30) NOT NULL, 
	nombre VARCHAR(150) NOT NULL, 
	descripcion VARCHAR(400), 
	categoria VARCHAR(60) NOT NULL, 
	precio_base FLOAT NOT NULL, 
	stock INTEGER NOT NULL, 
	stock_minimo INTEGER NOT NULL, 
	demanda INTEGER NOT NULL, 
	activo BOOL NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (sku)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_productos_categoria ON productos (categoria);
CREATE INDEX ix_productos_nombre ON productos (nombre);

CREATE TABLE roles (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nombre VARCHAR(30) NOT NULL, 
	descripcion VARCHAR(150), 
	PRIMARY KEY (id), 
	UNIQUE (nombre)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE usuarios (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	username VARCHAR(50) NOT NULL, 
	nombre VARCHAR(120) NOT NULL, 
	email VARCHAR(120), 
	password_hash VARCHAR(255) NOT NULL, 
	rol_id INTEGER NOT NULL, 
	activo BOOL NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(rol_id) REFERENCES roles (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE UNIQUE INDEX ix_usuarios_username ON usuarios (username);

CREATE TABLE auditoria_reportes (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	usuario_id INTEGER, 
	username VARCHAR(50), 
	reporte VARCHAR(40) NOT NULL, 
	permitido BOOL NOT NULL, 
	motivo VARCHAR(255), 
	desde_cache BOOL NOT NULL, 
	creado_en DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE notificaciones (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	usuario_id INTEGER NOT NULL, 
	producto_id INTEGER, 
	tipo VARCHAR(30) NOT NULL, 
	mensaje VARCHAR(255) NOT NULL, 
	leida BOOL NOT NULL, 
	creado_en DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id), 
	FOREIGN KEY(producto_id) REFERENCES productos (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_notificaciones_usuario_id ON notificaciones (usuario_id);

CREATE TABLE pedidos (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	cliente VARCHAR(120) NOT NULL, 
	cliente_contacto VARCHAR(120), 
	estado VARCHAR(20) NOT NULL, 
	descuento_pct FLOAT NOT NULL, 
	estrategia_precio VARCHAR(30) NOT NULL, 
	metodo_pago VARCHAR(20), 
	usuario_id INTEGER, 
	creado_en DATETIME NOT NULL, 
	actualizado_en DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_pedidos_creado_en ON pedidos (creado_en);
CREATE INDEX ix_pedidos_estado ON pedidos (estado);

CREATE TABLE detalle_pedido (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	pedido_id INTEGER NOT NULL, 
	producto_id INTEGER NOT NULL, 
	cantidad INTEGER NOT NULL, 
	precio_unitario FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(pedido_id) REFERENCES pedidos (id), 
	FOREIGN KEY(producto_id) REFERENCES productos (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE mementos_pedido (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	pedido_id INTEGER NOT NULL, 
	etiqueta VARCHAR(120) NOT NULL, 
	snapshot TEXT NOT NULL, 
	creado_en DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(pedido_id) REFERENCES pedidos (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_mementos_pedido_pedido_id ON mementos_pedido (pedido_id);

CREATE TABLE pagos (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	pedido_id INTEGER NOT NULL, 
	pasarela VARCHAR(20) NOT NULL, 
	monto FLOAT NOT NULL, 
	referencia VARCHAR(80) NOT NULL, 
	estado VARCHAR(20) NOT NULL, 
	mensaje VARCHAR(255), 
	creado_en DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(pedido_id) REFERENCES pedidos (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE historial_comandos (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	pedido_id INTEGER, 
	comando VARCHAR(40) NOT NULL, 
	descripcion VARCHAR(255) NOT NULL, 
	usuario_id INTEGER, 
	memento_id INTEGER, 
	deshecho BOOL NOT NULL, 
	creado_en DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(pedido_id) REFERENCES pedidos (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id), 
	FOREIGN KEY(memento_id) REFERENCES mementos_pedido (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_historial_comandos_pedido_id ON historial_comandos (pedido_id);

-- ---------------- Datos iniciales ----------------
INSERT INTO roles (id, nombre, descripcion) VALUES (1, 'ADMIN', 'Administra configuración: pasarelas y estrategia de precios');
INSERT INTO roles (id, nombre, descripcion) VALUES (2, 'GERENTE', 'Accede a reportes completos y recibe alertas de stock');
INSERT INTO roles (id, nombre, descripcion) VALUES (3, 'CONTADOR', 'Accede a reportes financieros completos');
INSERT INTO roles (id, nombre, descripcion) VALUES (4, 'COMPRAS', 'Gestiona inventario y recibe alertas de stock');
INSERT INTO roles (id, nombre, descripcion) VALUES (5, 'VENDEDOR', 'Registra y procesa pedidos');
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (1, 'admin', 'Ana Administradora', 'admin@techsolutions.pe', 'scrypt:32768:8:1$juIcOhrFHGJFnu8D$5849dae465c9b5b70db146c94e26bc8840f6da5e29539ce368ffc6763c60fcfa79984b81cda7b9c487f83992d2edb42b699a4af3534f48cc8047b915fc32a19e', 1, 1);
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (2, 'gerente', 'Gonzalo Gerente', 'gerente@techsolutions.pe', 'scrypt:32768:8:1$DBOecq0JGuv6cqDO$81bd86a2d7dd8ddbc50f58ee22ae78ef7374d7b6ec45899185245db1d1e8af02b0c6d6c14b95f28a1a62e11ff25a3fa2648f6797858d91af87609cb71a3f54f6', 2, 1);
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (3, 'contador', 'Carla Contadora', 'contador@techsolutions.pe', 'scrypt:32768:8:1$4YSHxsXIWy56UKXe$0cd26e927711e9b152c195f7046da1bc8f4b738b314f866ad5d19a883322ba9c319a185f91bc077cfb970535625e7dad1132f49929548a408e0b0f362a4de421', 3, 1);
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (4, 'compras', 'Carlos Compras', 'compras@techsolutions.pe', 'scrypt:32768:8:1$xyAPBsSIfAp77qaS$c1979db69385d7ca08148102788db803e809a4de75ba60a9d40280308d7f0ba15bdf6e2af47bbf60a36893a76ca3af048411b55a05797bea0ebc9aa5d0702023', 4, 1);
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (5, 'vendedor', 'Valeria Vendedora', 'vendedor@techsolutions.pe', 'scrypt:32768:8:1$CCvMKp8iY3xOro1C$dfd71313003d395cbda4e446db8ac6c6f6f323cd127d8a7f4050505500506048b27433fad83089cc64431aeaf4dd2edd3403756ab26e158fc1651fff4c863913', 5, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (1, 'LAP-001', 'Laptop Lenovo ThinkPad E14', 'Laptop Lenovo ThinkPad E14 - categoría Laptops', 'Laptops', 3299.0, 12, 4, 70, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (2, 'LAP-002', 'Laptop HP ProBook 440', 'Laptop HP ProBook 440 - categoría Laptops', 'Laptops', 2899.0, 8, 3, 60, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (3, 'LAP-003', 'Laptop ASUS VivoBook 15', 'Laptop ASUS VivoBook 15 - categoría Laptops', 'Laptops', 2199.0, 15, 5, 55, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (4, 'LAP-004', 'Laptop Dell Latitude 3440', 'Laptop Dell Latitude 3440 - categoría Laptops', 'Laptops', 3599.0, 5, 3, 65, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (5, 'LAP-005', 'MacBook Air M2 13"', 'MacBook Air M2 13" - categoría Laptops', 'Laptops', 4999.0, 4, 2, 80, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (6, 'PER-001', 'Mouse inalámbrico Logitech M185', 'Mouse inalámbrico Logitech M185 - categoría Periféricos', 'Periféricos', 49.9, 60, 15, 50, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (7, 'PER-002', 'Teclado mecánico Redragon Kumara', 'Teclado mecánico Redragon Kumara - categoría Periféricos', 'Periféricos', 189.0, 25, 8, 75, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (8, 'PER-003', 'Monitor LG 24" Full HD', 'Monitor LG 24" Full HD - categoría Periféricos', 'Periféricos', 599.0, 18, 5, 60, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (9, 'PER-004', 'Monitor Samsung 27" Curvo', 'Monitor Samsung 27" Curvo - categoría Periféricos', 'Periféricos', 899.0, 7, 4, 55, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (10, 'PER-005', 'Webcam Logitech C920', 'Webcam Logitech C920 - categoría Periféricos', 'Periféricos', 349.0, 11, 5, 45, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (11, 'PER-006', 'Audífonos HyperX Cloud II', 'Audífonos HyperX Cloud II - categoría Periféricos', 'Periféricos', 399.0, 6, 5, 85, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (12, 'PER-007', 'Impresora Epson EcoTank L3250', 'Impresora Epson EcoTank L3250 - categoría Periféricos', 'Periféricos', 749.0, 9, 3, 50, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (13, 'RED-001', 'Router TP-Link Archer C6', 'Router TP-Link Archer C6 - categoría Redes', 'Redes', 199.0, 20, 6, 40, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (14, 'RED-002', 'Switch TP-Link 8 puertos Gigabit', 'Switch TP-Link 8 puertos Gigabit - categoría Redes', 'Redes', 129.0, 30, 8, 35, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (15, 'RED-003', 'Access Point Ubiquiti U6 Lite', 'Access Point Ubiquiti U6 Lite - categoría Redes', 'Redes', 529.0, 6, 4, 50, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (16, 'RED-004', 'Cable UTP Cat6 caja 305 m', 'Cable UTP Cat6 caja 305 m - categoría Redes', 'Redes', 459.0, 10, 3, 30, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (17, 'ALM-001', 'SSD Kingston NV2 1TB', 'SSD Kingston NV2 1TB - categoría Almacenamiento', 'Almacenamiento', 249.0, 40, 10, 70, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (18, 'ALM-002', 'Disco externo Seagate 2TB', 'Disco externo Seagate 2TB - categoría Almacenamiento', 'Almacenamiento', 299.0, 22, 6, 45, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (19, 'ALM-003', 'USB SanDisk Ultra 64GB', 'USB SanDisk Ultra 64GB - categoría Almacenamiento', 'Almacenamiento', 29.9, 120, 30, 40, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (20, 'ALM-004', 'NAS Synology DS223j', 'NAS Synology DS223j - categoría Almacenamiento', 'Almacenamiento', 1299.0, 3, 2, 35, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (21, 'SOF-001', 'Microsoft 365 Empresa Básico (1 año)', 'Microsoft 365 Empresa Básico (1 año) - categoría Software', 'Software', 289.0, 100, 20, 60, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (22, 'SOF-002', 'Antivirus ESET Endpoint (5 PC)', 'Antivirus ESET Endpoint (5 PC) - categoría Software', 'Software', 459.0, 35, 10, 40, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (23, 'SOF-003', 'Windows 11 Pro OEM', 'Windows 11 Pro OEM - categoría Software', 'Software', 799.0, 25, 5, 50, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (24, 'ACC-001', 'Mochila para laptop Targus 15.6"', 'Mochila para laptop Targus 15.6" - categoría Accesorios', 'Accesorios', 159.0, 28, 8, 45, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (25, 'ACC-002', 'Base refrigerante Cooler Master', 'Base refrigerante Cooler Master - categoría Accesorios', 'Accesorios', 119.0, 14, 5, 35, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (26, 'ACC-003', 'Hub USB-C 7 en 1 Ugreen', 'Hub USB-C 7 en 1 Ugreen - categoría Accesorios', 'Accesorios', 179.0, 19, 6, 65, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (27, 'ACC-004', 'Supresor de picos Forza 8 tomas', 'Supresor de picos Forza 8 tomas - categoría Accesorios', 'Accesorios', 69.0, 45, 10, 30, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (28, 'ACC-005', 'UPS Forza 1000VA', 'UPS Forza 1000VA - categoría Accesorios', 'Accesorios', 399.0, 6, 4, 55, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (29, 'POS-001', 'Lector de código de barras Honeywell', 'Lector de código de barras Honeywell - categoría Punto de venta', 'Punto de venta', 389.0, 9, 4, 50, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (30, 'POS-002', 'Impresora térmica de tickets Epson', 'Impresora térmica de tickets Epson - categoría Punto de venta', 'Punto de venta', 899.0, 5, 3, 55, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (31, 'POS-003', 'Gaveta de dinero metálica', 'Gaveta de dinero metálica - categoría Punto de venta', 'Punto de venta', 289.0, 7, 3, 30, 1);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (32, 'POS-004', 'Terminal POS táctil 15"', 'Terminal POS táctil 15" - categoría Punto de venta', 'Punto de venta', 2499.0, 2, 2, 45, 1);
INSERT INTO pasarelas_pago (id, codigo, nombre, habilitada) VALUES (1, 'PAYPAL', 'PayPal', 1);
INSERT INTO pasarelas_pago (id, codigo, nombre, habilitada) VALUES (2, 'YAPE', 'Yape', 1);
INSERT INTO pasarelas_pago (id, codigo, nombre, habilitada) VALUES (3, 'PLIN', 'Plin', 1);
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('estrategia_precio', 'ESTANDAR', 'Estrategia de precios activa (ESTANDAR, DESCUENTO, DINAMICO)');
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('descuento_porcentaje', '10', 'Porcentaje usado por la estrategia DESCUENTO');
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('factor_temporada', '1.0', 'Multiplicador de temporada para la estrategia DINAMICO');
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('sensibilidad_demanda', '0.20', 'Ajuste máximo por demanda (0.20 = ±20%)');
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('tipo_cambio_usd', '3.75', 'Tipo de cambio PEN/USD usado por el adaptador PayPal');
