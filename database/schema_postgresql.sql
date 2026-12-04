-- TechSolutions - esquema para postgresql
-- Generado con backend/scripts/exportar_sql.py

CREATE TABLE configuracion (
	clave VARCHAR(60) NOT NULL, 
	valor VARCHAR(255) NOT NULL, 
	descripcion VARCHAR(255), 
	PRIMARY KEY (clave)
);

CREATE TABLE pasarelas_pago (
	id SERIAL NOT NULL, 
	codigo VARCHAR(20) NOT NULL, 
	nombre VARCHAR(60) NOT NULL, 
	habilitada BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (codigo)
);

CREATE TABLE productos (
	id SERIAL NOT NULL, 
	sku VARCHAR(30) NOT NULL, 
	nombre VARCHAR(150) NOT NULL, 
	descripcion VARCHAR(400), 
	categoria VARCHAR(60) NOT NULL, 
	precio_base FLOAT NOT NULL, 
	stock INTEGER NOT NULL, 
	stock_minimo INTEGER NOT NULL, 
	demanda INTEGER NOT NULL, 
	activo BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (sku)
);
CREATE INDEX ix_productos_categoria ON productos (categoria);
CREATE INDEX ix_productos_nombre ON productos (nombre);

CREATE TABLE roles (
	id SERIAL NOT NULL, 
	nombre VARCHAR(30) NOT NULL, 
	descripcion VARCHAR(150), 
	PRIMARY KEY (id), 
	UNIQUE (nombre)
);

CREATE TABLE usuarios (
	id SERIAL NOT NULL, 
	username VARCHAR(50) NOT NULL, 
	nombre VARCHAR(120) NOT NULL, 
	email VARCHAR(120), 
	password_hash VARCHAR(255) NOT NULL, 
	rol_id INTEGER NOT NULL, 
	activo BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(rol_id) REFERENCES roles (id)
);
CREATE UNIQUE INDEX ix_usuarios_username ON usuarios (username);

CREATE TABLE auditoria_reportes (
	id SERIAL NOT NULL, 
	usuario_id INTEGER, 
	username VARCHAR(50), 
	reporte VARCHAR(40) NOT NULL, 
	permitido BOOLEAN NOT NULL, 
	motivo VARCHAR(255), 
	desde_cache BOOLEAN NOT NULL, 
	creado_en TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id)
);

CREATE TABLE notificaciones (
	id SERIAL NOT NULL, 
	usuario_id INTEGER NOT NULL, 
	producto_id INTEGER, 
	tipo VARCHAR(30) NOT NULL, 
	mensaje VARCHAR(255) NOT NULL, 
	leida BOOLEAN NOT NULL, 
	creado_en TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id), 
	FOREIGN KEY(producto_id) REFERENCES productos (id)
);
CREATE INDEX ix_notificaciones_usuario_id ON notificaciones (usuario_id);

CREATE TABLE pedidos (
	id SERIAL NOT NULL, 
	cliente VARCHAR(120) NOT NULL, 
	cliente_contacto VARCHAR(120), 
	estado VARCHAR(20) NOT NULL, 
	descuento_pct FLOAT NOT NULL, 
	estrategia_precio VARCHAR(30) NOT NULL, 
	metodo_pago VARCHAR(20), 
	usuario_id INTEGER, 
	creado_en TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	actualizado_en TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id)
);
CREATE INDEX ix_pedidos_creado_en ON pedidos (creado_en);
CREATE INDEX ix_pedidos_estado ON pedidos (estado);

CREATE TABLE detalle_pedido (
	id SERIAL NOT NULL, 
	pedido_id INTEGER NOT NULL, 
	producto_id INTEGER NOT NULL, 
	cantidad INTEGER NOT NULL, 
	precio_unitario FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(pedido_id) REFERENCES pedidos (id), 
	FOREIGN KEY(producto_id) REFERENCES productos (id)
);

CREATE TABLE mementos_pedido (
	id SERIAL NOT NULL, 
	pedido_id INTEGER NOT NULL, 
	etiqueta VARCHAR(120) NOT NULL, 
	snapshot TEXT NOT NULL, 
	creado_en TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(pedido_id) REFERENCES pedidos (id)
);
CREATE INDEX ix_mementos_pedido_pedido_id ON mementos_pedido (pedido_id);

CREATE TABLE pagos (
	id SERIAL NOT NULL, 
	pedido_id INTEGER NOT NULL, 
	pasarela VARCHAR(20) NOT NULL, 
	monto FLOAT NOT NULL, 
	referencia VARCHAR(80) NOT NULL, 
	estado VARCHAR(20) NOT NULL, 
	mensaje VARCHAR(255), 
	creado_en TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(pedido_id) REFERENCES pedidos (id)
);

CREATE TABLE historial_comandos (
	id SERIAL NOT NULL, 
	pedido_id INTEGER, 
	comando VARCHAR(40) NOT NULL, 
	descripcion VARCHAR(255) NOT NULL, 
	usuario_id INTEGER, 
	memento_id INTEGER, 
	deshecho BOOLEAN NOT NULL, 
	creado_en TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(pedido_id) REFERENCES pedidos (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id), 
	FOREIGN KEY(memento_id) REFERENCES mementos_pedido (id)
);
CREATE INDEX ix_historial_comandos_pedido_id ON historial_comandos (pedido_id);

-- ---------------- Datos iniciales ----------------
INSERT INTO roles (id, nombre, descripcion) VALUES (1, 'ADMIN', 'Administra configuración: pasarelas y estrategia de precios');
INSERT INTO roles (id, nombre, descripcion) VALUES (2, 'GERENTE', 'Accede a reportes completos y recibe alertas de stock');
INSERT INTO roles (id, nombre, descripcion) VALUES (3, 'CONTADOR', 'Accede a reportes financieros completos');
INSERT INTO roles (id, nombre, descripcion) VALUES (4, 'COMPRAS', 'Gestiona inventario y recibe alertas de stock');
INSERT INTO roles (id, nombre, descripcion) VALUES (5, 'VENDEDOR', 'Registra y procesa pedidos');
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (1, 'admin', 'Ana Administradora', 'admin@techsolutions.pe', 'scrypt:32768:8:1$wTK5PkDJ0EOE9oMc$dd27fa31fb3a057f7409f158279c6508445e245c97b7a31e14602638d7180f501ed87ee538236e88353abfd5dda9c047e3d953bf4629bf44f826255c6556459b', 1, TRUE);
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (2, 'gerente', 'Gonzalo Gerente', 'gerente@techsolutions.pe', 'scrypt:32768:8:1$xd3hy6Ir5huBNGbg$5aa6384cd4f2375eb3a892af3e6d7150d698018e29c822ef79a6fe6c210dd356cb5ba5ea318d20ef2c0856d6c1bd1a3d0bafad666dd1f56f1a7bf6b71036e653', 2, TRUE);
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (3, 'contador', 'Carla Contadora', 'contador@techsolutions.pe', 'scrypt:32768:8:1$3lot7XYGyWfYr441$6f07404e711ca42edc2df72edd6b345f0a9932a33d7e9eee08de648502bd567f0fce04f82e13d5edec578a22127abd81cf2698a04b7c70ebfc94350cd4e820f9', 3, TRUE);
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (4, 'compras', 'Carlos Compras', 'compras@techsolutions.pe', 'scrypt:32768:8:1$w3Eze7iFXFPztYpp$c5293c3e172b42d55af070c59214536b84d37729f78968f221678851d0ee941a851f3ca987df4906765c8c227692303f6777a7d7d6a7438d3e4973631c893524', 4, TRUE);
INSERT INTO usuarios (id, username, nombre, email, password_hash, rol_id, activo) VALUES (5, 'vendedor', 'Valeria Vendedora', 'vendedor@techsolutions.pe', 'scrypt:32768:8:1$zLRB1HVW2meJPjMj$0fcd76c883b977b7ac4f86806ffad6eb64a5160ff7c475e5f70cfe839fdb930ecfa59e8c9a40fc54f8994726c1aab921af6204f1ae8e5eed92ba76be568befc4', 5, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (1, 'LAP-001', 'Laptop Lenovo ThinkPad E14', 'Laptop Lenovo ThinkPad E14 - categoría Laptops', 'Laptops', 3299.0, 12, 4, 70, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (2, 'LAP-002', 'Laptop HP ProBook 440', 'Laptop HP ProBook 440 - categoría Laptops', 'Laptops', 2899.0, 8, 3, 60, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (3, 'LAP-003', 'Laptop ASUS VivoBook 15', 'Laptop ASUS VivoBook 15 - categoría Laptops', 'Laptops', 2199.0, 15, 5, 55, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (4, 'LAP-004', 'Laptop Dell Latitude 3440', 'Laptop Dell Latitude 3440 - categoría Laptops', 'Laptops', 3599.0, 5, 3, 65, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (5, 'LAP-005', 'MacBook Air M2 13"', 'MacBook Air M2 13" - categoría Laptops', 'Laptops', 4999.0, 4, 2, 80, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (6, 'PER-001', 'Mouse inalámbrico Logitech M185', 'Mouse inalámbrico Logitech M185 - categoría Periféricos', 'Periféricos', 49.9, 60, 15, 50, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (7, 'PER-002', 'Teclado mecánico Redragon Kumara', 'Teclado mecánico Redragon Kumara - categoría Periféricos', 'Periféricos', 189.0, 25, 8, 75, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (8, 'PER-003', 'Monitor LG 24" Full HD', 'Monitor LG 24" Full HD - categoría Periféricos', 'Periféricos', 599.0, 18, 5, 60, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (9, 'PER-004', 'Monitor Samsung 27" Curvo', 'Monitor Samsung 27" Curvo - categoría Periféricos', 'Periféricos', 899.0, 7, 4, 55, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (10, 'PER-005', 'Webcam Logitech C920', 'Webcam Logitech C920 - categoría Periféricos', 'Periféricos', 349.0, 11, 5, 45, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (11, 'PER-006', 'Audífonos HyperX Cloud II', 'Audífonos HyperX Cloud II - categoría Periféricos', 'Periféricos', 399.0, 6, 5, 85, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (12, 'PER-007', 'Impresora Epson EcoTank L3250', 'Impresora Epson EcoTank L3250 - categoría Periféricos', 'Periféricos', 749.0, 9, 3, 50, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (13, 'RED-001', 'Router TP-Link Archer C6', 'Router TP-Link Archer C6 - categoría Redes', 'Redes', 199.0, 20, 6, 40, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (14, 'RED-002', 'Switch TP-Link 8 puertos Gigabit', 'Switch TP-Link 8 puertos Gigabit - categoría Redes', 'Redes', 129.0, 30, 8, 35, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (15, 'RED-003', 'Access Point Ubiquiti U6 Lite', 'Access Point Ubiquiti U6 Lite - categoría Redes', 'Redes', 529.0, 6, 4, 50, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (16, 'RED-004', 'Cable UTP Cat6 caja 305 m', 'Cable UTP Cat6 caja 305 m - categoría Redes', 'Redes', 459.0, 10, 3, 30, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (17, 'ALM-001', 'SSD Kingston NV2 1TB', 'SSD Kingston NV2 1TB - categoría Almacenamiento', 'Almacenamiento', 249.0, 40, 10, 70, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (18, 'ALM-002', 'Disco externo Seagate 2TB', 'Disco externo Seagate 2TB - categoría Almacenamiento', 'Almacenamiento', 299.0, 22, 6, 45, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (19, 'ALM-003', 'USB SanDisk Ultra 64GB', 'USB SanDisk Ultra 64GB - categoría Almacenamiento', 'Almacenamiento', 29.9, 120, 30, 40, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (20, 'ALM-004', 'NAS Synology DS223j', 'NAS Synology DS223j - categoría Almacenamiento', 'Almacenamiento', 1299.0, 3, 2, 35, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (21, 'SOF-001', 'Microsoft 365 Empresa Básico (1 año)', 'Microsoft 365 Empresa Básico (1 año) - categoría Software', 'Software', 289.0, 100, 20, 60, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (22, 'SOF-002', 'Antivirus ESET Endpoint (5 PC)', 'Antivirus ESET Endpoint (5 PC) - categoría Software', 'Software', 459.0, 35, 10, 40, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (23, 'SOF-003', 'Windows 11 Pro OEM', 'Windows 11 Pro OEM - categoría Software', 'Software', 799.0, 25, 5, 50, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (24, 'ACC-001', 'Mochila para laptop Targus 15.6"', 'Mochila para laptop Targus 15.6" - categoría Accesorios', 'Accesorios', 159.0, 28, 8, 45, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (25, 'ACC-002', 'Base refrigerante Cooler Master', 'Base refrigerante Cooler Master - categoría Accesorios', 'Accesorios', 119.0, 14, 5, 35, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (26, 'ACC-003', 'Hub USB-C 7 en 1 Ugreen', 'Hub USB-C 7 en 1 Ugreen - categoría Accesorios', 'Accesorios', 179.0, 19, 6, 65, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (27, 'ACC-004', 'Supresor de picos Forza 8 tomas', 'Supresor de picos Forza 8 tomas - categoría Accesorios', 'Accesorios', 69.0, 45, 10, 30, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (28, 'ACC-005', 'UPS Forza 1000VA', 'UPS Forza 1000VA - categoría Accesorios', 'Accesorios', 399.0, 6, 4, 55, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (29, 'POS-001', 'Lector de código de barras Honeywell', 'Lector de código de barras Honeywell - categoría Punto de venta', 'Punto de venta', 389.0, 9, 4, 50, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (30, 'POS-002', 'Impresora térmica de tickets Epson', 'Impresora térmica de tickets Epson - categoría Punto de venta', 'Punto de venta', 899.0, 5, 3, 55, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (31, 'POS-003', 'Gaveta de dinero metálica', 'Gaveta de dinero metálica - categoría Punto de venta', 'Punto de venta', 289.0, 7, 3, 30, TRUE);
INSERT INTO productos (id, sku, nombre, descripcion, categoria, precio_base, stock, stock_minimo, demanda, activo) VALUES (32, 'POS-004', 'Terminal POS táctil 15"', 'Terminal POS táctil 15" - categoría Punto de venta', 'Punto de venta', 2499.0, 2, 2, 45, TRUE);
INSERT INTO pasarelas_pago (id, codigo, nombre, habilitada) VALUES (1, 'PAYPAL', 'PayPal', TRUE);
INSERT INTO pasarelas_pago (id, codigo, nombre, habilitada) VALUES (2, 'YAPE', 'Yape', TRUE);
INSERT INTO pasarelas_pago (id, codigo, nombre, habilitada) VALUES (3, 'PLIN', 'Plin', TRUE);
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('estrategia_precio', 'ESTANDAR', 'Estrategia de precios activa (ESTANDAR, DESCUENTO, DINAMICO)');
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('descuento_porcentaje', '10', 'Porcentaje usado por la estrategia DESCUENTO');
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('factor_temporada', '1.0', 'Multiplicador de temporada para la estrategia DINAMICO');
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('sensibilidad_demanda', '0.20', 'Ajuste máximo por demanda (0.20 = ±20%)');
INSERT INTO configuracion (clave, valor, descripcion) VALUES ('tipo_cambio_usd', '3.75', 'Tipo de cambio PEN/USD usado por el adaptador PayPal');
SELECT setval(pg_get_serial_sequence('roles', 'id'), (SELECT MAX(id) FROM roles));
SELECT setval(pg_get_serial_sequence('usuarios', 'id'), (SELECT MAX(id) FROM usuarios));
SELECT setval(pg_get_serial_sequence('productos', 'id'), (SELECT MAX(id) FROM productos));
SELECT setval(pg_get_serial_sequence('pasarelas_pago', 'id'), (SELECT MAX(id) FROM pasarelas_pago));
