-- =====================================================================
--  AGROVERDE - Sistema multi-tenant de visitas agronomicas
--  Motor: MySQL 8.0.16 o superior (necesita CHECK real y DEFAULT (UUID()))
--  Ejecutar en MySQL Workbench: abrir pestana nueva, pegar, rayo (Execute)
-- =====================================================================

CREATE DATABASE IF NOT EXISTS agroverde
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE agroverde;

-- ---------------------------------------------------------------------
-- 1. TENANTS: la empresa / tienda agricola. Raiz del aislamiento.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tenants (
  id_tenant         VARCHAR(36)  NOT NULL DEFAULT (UUID()),
  nombre_empresa    VARCHAR(150) NOT NULL,
  nit_rut           VARCHAR(20)  NOT NULL,
  telefono_contacto VARCHAR(20)  NULL,
  email_corporativo VARCHAR(100) NULL,
  estado_activo     TINYINT(1)   NOT NULL DEFAULT 1,
  fecha_registro    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_tenant),
  CONSTRAINT uq_tenants_nit UNIQUE (nit_rut)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2. USUARIOS: agronomos de cada empresa y el administrador de la app.
--    El login es por email. password_hash guarda el hash, nunca la clave.
--    id_tenant es NULL solo para el SUPER_ADMIN (administrador de la app,
--    no pertenece a ninguna empresa). Los demas roles siempre llevan empresa;
--    esa regla la valida el controlador (MySQL no deja poner un CHECK sobre
--    una columna que es llave foranea).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
  id_usuario     VARCHAR(36)  NOT NULL DEFAULT (UUID()),
  id_tenant      VARCHAR(36)  NULL,
  rol            ENUM('SUPER_ADMIN','TENANT_ADMIN','AGRONOMO','CLIENTE')
                              NOT NULL DEFAULT 'AGRONOMO',
  nombres        VARCHAR(100) NOT NULL,
  apellidos      VARCHAR(100) NOT NULL,
  documento_id   VARCHAR(20)  NULL,
  telefono       VARCHAR(20)  NULL,
  email          VARCHAR(100) NOT NULL,
  password_hash  VARCHAR(255) NOT NULL,
  estado_activo  TINYINT(1)   NOT NULL DEFAULT 1,
  fecha_creacion DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_usuario),
  CONSTRAINT uq_usuarios_email UNIQUE (email),
  CONSTRAINT fk_usuarios_tenant
    FOREIGN KEY (id_tenant) REFERENCES tenants (id_tenant)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  INDEX idx_usuarios_tenant_rol (id_tenant, rol)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 3. CLIENTES (agricultores). Cada uno tiene un agronomo asignado.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clientes (
  id_cliente           VARCHAR(36)  NOT NULL DEFAULT (UUID()),
  id_tenant            VARCHAR(36)  NOT NULL,
  id_agronomo_asignado VARCHAR(36)  NULL,
  nombres_completos    VARCHAR(150) NOT NULL,
  telefono_whatsapp    VARCHAR(20)  NULL,
  direccion_municipio  VARCHAR(150) NULL,
  fecha_registro       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_cliente),
  CONSTRAINT fk_clientes_tenant
    FOREIGN KEY (id_tenant) REFERENCES tenants (id_tenant)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_clientes_agronomo
    FOREIGN KEY (id_agronomo_asignado) REFERENCES usuarios (id_usuario)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  INDEX idx_clientes_tenant (id_tenant),
  INDEX idx_clientes_agronomo (id_agronomo_asignado)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 4. FINCAS: predios de un cliente
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fincas (
  id_finca         VARCHAR(36)  NOT NULL DEFAULT (UUID()),
  id_tenant        VARCHAR(36)  NOT NULL,
  id_cliente       VARCHAR(36)  NOT NULL,
  nombre_finca     VARCHAR(100) NOT NULL,
  municipio_vereda VARCHAR(100) NULL,
  fecha_registro   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_finca),
  CONSTRAINT fk_fincas_tenant
    FOREIGN KEY (id_tenant) REFERENCES tenants (id_tenant)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_fincas_cliente
    FOREIGN KEY (id_cliente) REFERENCES clientes (id_cliente)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  INDEX idx_fincas_tenant (id_tenant),
  INDEX idx_fincas_cliente (id_cliente)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 5. LOTES: parcela de una finca con un cultivo y variedad
--    (no lleva id_tenant: se hereda de la finca, como en el ERD)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS lotes (
  id_lote          VARCHAR(36)   NOT NULL DEFAULT (UUID()),
  id_finca         VARCHAR(36)   NOT NULL,
  nombre_lote      VARCHAR(100)  NOT NULL,
  nombre_cultivo   VARCHAR(50)   NOT NULL,
  variedad_cultivo VARCHAR(50)   NULL,
  area_hectareas   DECIMAL(8,2)  NULL,
  fecha_registro   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_lote),
  CONSTRAINT fk_lotes_finca
    FOREIGN KEY (id_finca) REFERENCES fincas (id_finca)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT chk_lotes_area CHECK (area_hectareas IS NULL OR area_hectareas > 0),
  INDEX idx_lotes_finca (id_finca)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 6. VISITAS: registro principal de la asistencia tecnica
--    proxima_atendida: pequena adicion al ERD para conservar la funcion
--    "Alertas / Marcar como visitado" que ya existe en main.py.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS visitas (
  id_visita               VARCHAR(36)   NOT NULL DEFAULT (UUID()),
  id_tenant               VARCHAR(36)   NOT NULL,
  id_agronomo             VARCHAR(36)   NOT NULL,
  id_cliente              VARCHAR(36)   NOT NULL,
  id_lote                 VARCHAR(36)   NOT NULL,
  fecha_visita            DATETIME      NOT NULL,
  estado_visita           ENUM('PROGRAMADA','COMPLETADA','CANCELADA')
                                        NOT NULL DEFAULT 'COMPLETADA',
  observaciones_generales TEXT          NULL,
  costo_asistencia        DECIMAL(10,2) NULL,
  fecha_proxima_visita    DATE          NULL,
  proxima_atendida        TINYINT(1)    NOT NULL DEFAULT 0,
  fecha_registro          DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_visita),
  CONSTRAINT fk_visitas_tenant
    FOREIGN KEY (id_tenant)   REFERENCES tenants (id_tenant)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_visitas_agronomo
    FOREIGN KEY (id_agronomo) REFERENCES usuarios (id_usuario)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_visitas_cliente
    FOREIGN KEY (id_cliente)  REFERENCES clientes (id_cliente)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_visitas_lote
    FOREIGN KEY (id_lote)     REFERENCES lotes (id_lote)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT chk_visitas_costo CHECK (costo_asistencia IS NULL OR costo_asistencia >= 0),
  CONSTRAINT chk_visitas_proxima
    CHECK (fecha_proxima_visita IS NULL OR fecha_proxima_visita >= DATE(fecha_visita)),
  INDEX idx_visitas_tenant_fecha (id_tenant, fecha_visita),
  INDEX idx_visitas_alertas (id_tenant, id_agronomo, fecha_proxima_visita)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 7. HALLAZGOS_VISITA: plagas / enfermedades de una visita
--    ON DELETE CASCADE aqui SI es correcto: un hallazgo no existe sin su
--    visita (es parte de ella). En el resto de tablas usamos RESTRICT.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS hallazgos_visita (
  id_hallazgo               VARCHAR(36)  NOT NULL DEFAULT (UUID()),
  id_visita                 VARCHAR(36)  NOT NULL,
  tipo_hallazgo             ENUM('PLAGA','ENFERMEDAD','DEFICIENCIA_NUTRICIONAL') NOT NULL,
  nombre_problema           VARCHAR(100) NOT NULL,
  nivel_severidad           ENUM('BAJO','MEDIO','ALTO','CRITICO') NOT NULL DEFAULT 'MEDIO',
  recomendacion_tratamiento TEXT         NULL,
  PRIMARY KEY (id_hallazgo),
  CONSTRAINT fk_hallazgos_visita
    FOREIGN KEY (id_visita) REFERENCES visitas (id_visita)
    ON UPDATE CASCADE ON DELETE CASCADE,
  INDEX idx_hallazgos_visita (id_visita)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 8. REPORTES: informes enviados al cliente (WhatsApp / PDF)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS reportes (
  id_reporte             VARCHAR(36) NOT NULL DEFAULT (UUID()),
  id_tenant              VARCHAR(36) NOT NULL,
  id_visita              VARCHAR(36) NOT NULL,
  fecha_generacion       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  contenido_resumen      TEXT        NULL,
  estado_envio_whatsapp  ENUM('PENDIENTE','ENVIADO','FALLIDO') NOT NULL DEFAULT 'PENDIENTE',
  PRIMARY KEY (id_reporte),
  CONSTRAINT fk_reportes_tenant
    FOREIGN KEY (id_tenant) REFERENCES tenants (id_tenant)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_reportes_visita
    FOREIGN KEY (id_visita) REFERENCES visitas (id_visita)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  INDEX idx_reportes_tenant (id_tenant),
  INDEX idx_reportes_visita (id_visita)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- VISTA para la pantalla Historial (JOIN de 5 tablas). La app SIEMPRE
-- la consulta con WHERE id_tenant = ? (aislamiento multi-tenant).
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_visitas_detalle AS
SELECT v.id_visita,
       v.id_tenant,
       v.id_agronomo,
       v.id_cliente,
       v.fecha_visita,
       v.estado_visita,
       v.costo_asistencia,
       v.fecha_proxima_visita,
       v.proxima_atendida,
       v.observaciones_generales,
       t.nombre_empresa                    AS empresa,
       CONCAT(u.nombres, ' ', u.apellidos) AS agronomo,
       c.nombres_completos                 AS cliente,
       c.telefono_whatsapp,
       f.nombre_finca,
       l.nombre_lote,
       l.nombre_cultivo,
       l.variedad_cultivo,
       l.area_hectareas
FROM visitas v
JOIN tenants  t ON t.id_tenant  = v.id_tenant
JOIN usuarios u ON u.id_usuario = v.id_agronomo
JOIN clientes c ON c.id_cliente = v.id_cliente
JOIN lotes    l ON l.id_lote    = v.id_lote
JOIN fincas   f ON f.id_finca   = l.id_finca;

-- ---------------------------------------------------------------------
-- Usuario de la aplicacion con minimo privilegio (NO usar root)
-- Cambia la clave antes de entregar.
-- ---------------------------------------------------------------------
CREATE USER IF NOT EXISTS 'agroverde_app'@'localhost' IDENTIFIED BY 'CambiaEstaClave_2026';
GRANT SELECT, INSERT, UPDATE, DELETE ON agroverde.* TO 'agroverde_app'@'localhost';
FLUSH PRIVILEGES;
