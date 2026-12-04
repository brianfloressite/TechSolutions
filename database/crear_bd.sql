-- TechSolutions · Paso 1 de la base de datos MySQL
-- Crea la base "techsolutions" y el usuario de la aplicación.
-- Ejecutar como root:
--   Linux/macOS : mysql -u root -p < database/crear_bd.sql
--   PowerShell  : Get-Content database\crear_bd.sql | mysql -u root -p
-- Las tablas y los datos de demostración los crea la API al iniciar (o con schema_mysql.sql).

CREATE DATABASE IF NOT EXISTS techsolutions
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'techsolutions'@'localhost' IDENTIFIED BY 'techsolutions123';
CREATE USER IF NOT EXISTS 'techsolutions'@'%'         IDENTIFIED BY 'techsolutions123';
GRANT ALL PRIVILEGES ON techsolutions.* TO 'techsolutions'@'localhost';
GRANT ALL PRIVILEGES ON techsolutions.* TO 'techsolutions'@'%';

-- Base opcional para ejecutar las pruebas automáticas contra MySQL (TEST_DATABASE_URL)
CREATE DATABASE IF NOT EXISTS techsolutions_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON techsolutions_test.* TO 'techsolutions'@'localhost';
GRANT ALL PRIVILEGES ON techsolutions_test.* TO 'techsolutions'@'%';
FLUSH PRIVILEGES;
