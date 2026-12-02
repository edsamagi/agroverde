-- =====================================================================
--  AGROVERDE - datos de prueba (ejecutar DESPUES de schema.sql)
--  Dos empresas (tenants) para demostrar el aislamiento de datos.
--  Clave de TODOS los usuarios de prueba: Agro2026*
--  (hash PBKDF2-SHA256, formato  algoritmo$iteraciones$salt$hash)
--  Ejecutar todo el script en UNA sola pestana: usa variables @...
-- =====================================================================
USE agroverde;

-- Identificadores (UUID) generados una vez y reutilizados
SET @t1 = UUID(), @t2 = UUID();
SET @u1 = UUID(), @u2 = UUID(), @u3 = UUID();
SET @c1 = UUID(), @c2 = UUID(), @c3 = UUID();
SET @f1 = UUID(), @f2 = UUID(), @f3 = UUID();
SET @l1 = UUID(), @l2 = UUID(), @l3 = UUID(), @l4 = UUID();
SET @v1 = UUID(), @v2 = UUID(), @v3 = UUID(), @v4 = UUID();

INSERT INTO tenants (id_tenant, nombre_empresa, nit_rut, telefono_contacto, email_corporativo) VALUES
  (@t1, 'Agroverde',        '900123456-1', '3101112233', 'contacto@agroverde.com'),
  (@t2, 'Campo y Cosecha',  '901987654-3', '3204445566', 'info@campoycosecha.com');

INSERT INTO usuarios (id_usuario, id_tenant, rol, nombres, apellidos, documento_id, telefono, email, password_hash) VALUES
  -- administrador de la app: SIN empresa (id_tenant NULL)
  (@u1, NULL, 'SUPER_ADMIN', 'Administrador', 'AgroRécord', '1001001001', '3101234000', 'admin@agrorecord.com',
   'pbkdf2_sha256$200000$a1b2c3d4e5f60718293a4b5c6d7e8f90$27bd64c4a744a8b308d7ea18046f16288d00c0f7dc65e2e99cd1d4dc1050faa2'),
  (@u2, @t1, 'AGRONOMO',     'Iván',  'Ramírez', '1002002002', '3101234001', 'ivan@agroverde.com',
   'pbkdf2_sha256$200000$0f1e2d3c4b5a69788796a5b4c3d2e1f0$1c37d1eeae31074391eada2353a15a72195c29d7711f7196275b300cfe567b99'),
  (@u3, @t2, 'AGRONOMO',     'Carlos','Mendoza', '1003003003', '3201234002', 'carlos@campoycosecha.com',
   'pbkdf2_sha256$200000$11223344556677889900aabbccddeeff$13b40eda215f0107a0f48e745519db5a546fc79539256693f088ba4ed43a4217');

INSERT INTO clientes (id_cliente, id_tenant, id_agronomo_asignado, nombres_completos, telefono_whatsapp, direccion_municipio) VALUES
  (@c1, @t1, @u2, 'Sebastián Torres',        '3101234567', 'La union, Valle'),
  (@c2, @t1, @u2, 'Finca Los Andes S.A.S.',  '3209876543', 'Roldanillo, Valle'),
  (@c3, @t2, @u3, 'María Rojas',             '3005551234', 'Zarzal, Valle');

INSERT INTO fincas (id_finca, id_tenant, id_cliente, nombre_finca, municipio_vereda) VALUES
  (@f1, @t1, @c1, 'La Esperanza', 'La union - vereda San luis'),
  (@f2, @t1, @c2, 'Los Andes',    'Roldanillo - vereda Santa rita'),
  (@f3, @t2, @c3, 'El Mirador',   'Neiva - vereda Limones');

INSERT INTO lotes (id_lote, id_finca, nombre_lote, nombre_cultivo, variedad_cultivo, area_hectareas) VALUES
  (@l1, @f1, 'Lote 1',     'Uva',     'Isabella', 2.50),
  (@l2, @f1, 'Lote 2',     'Pimentón', NULL,       1.20),
  (@l3, @f2, 'Lote Norte', 'Lulo',     'Castilla', 3.00),
  (@l4, @f3, 'Lote A',     'Maíz',     'Criollo',  4.00);

-- Fechas relativas a hoy para que "Alertas" siempre tenga datos
INSERT INTO visitas (id_visita, id_tenant, id_agronomo, id_cliente, id_lote, fecha_visita,
                     estado_visita, observaciones_generales, costo_asistencia, fecha_proxima_visita) VALUES
  (@v1, @t1, @u2, @c1, @l1, CURDATE() - INTERVAL 10 DAY + INTERVAL 9 HOUR,
   'COMPLETADA', 'Floración uniforme, presencia de manchas en hojas bajeras.', 80000,
   CURDATE() - INTERVAL 2 DAY),                        -- seguimiento VENCIDO
  (@v2, @t1, @u2, @c2, @l3, CURDATE() - INTERVAL 3 DAY + INTERVAL 10 HOUR,
   'COMPLETADA', 'Cultivo en desarrollo vegetativo.', 60000,
   CURDATE() + INTERVAL 5 DAY),                        -- seguimiento próximo
  (@v3, @t2, @u3, @c3, @l4, CURDATE() - INTERVAL 1 DAY + INTERVAL 8 HOUR,
   'COMPLETADA', 'Se observa daño en cogollo.', 50000,
   NULL),                                              -- otro tenant
  (@v4, @t1, @u2, @c1, @l2, CURDATE() + INTERVAL 7 DAY + INTERVAL 9 HOUR,
   'PROGRAMADA', NULL, NULL, NULL);

INSERT INTO hallazgos_visita (id_visita, tipo_hallazgo, nombre_problema, nivel_severidad, recomendacion_tratamiento) VALUES
  (@v1, 'ENFERMEDAD', 'Roya',    'ALTO',  'Aplicar fungicida según la etiqueta del producto y repetir a los 15 días.'),
  (@v1, 'PLAGA',      'Broca',   'MEDIO', 'Recolección sanitaria de frutos caídos y monitoreo semanal.'),
  (@v2, 'PLAGA',      'Trips',   'BAJO',  'Monitoreo; no requiere aplicación por ahora.'),
  (@v3, 'PLAGA',      'Gusano cogollero', 'ALTO', 'Aplicación dirigida al cogollo según etiqueta.');

INSERT INTO reportes (id_tenant, id_visita, contenido_resumen, estado_envio_whatsapp) VALUES
  (@t1, @v1, 'Reporte de visita: Roya (alto) y Broca (medio). Próxima visita en 15 días.', 'ENVIADO');

-- ---------------------------------------------------------------------
-- PUNTOS DE CONTROL
-- ---------------------------------------------------------------------
SELECT 'tenants' AS tabla, COUNT(*) AS filas FROM tenants
UNION ALL SELECT 'usuarios', COUNT(*) FROM usuarios
UNION ALL SELECT 'clientes', COUNT(*) FROM clientes
UNION ALL SELECT 'fincas',   COUNT(*) FROM fincas
UNION ALL SELECT 'lotes',    COUNT(*) FROM lotes
UNION ALL SELECT 'visitas',  COUNT(*) FROM visitas
UNION ALL SELECT 'hallazgos_visita', COUNT(*) FROM hallazgos_visita
UNION ALL SELECT 'reportes', COUNT(*) FROM reportes;

-- Aislamiento: el agrónomo de Agroverde solo debe ver SUS 3 visitas (no la de Campo y Cosecha)
SELECT cliente, nombre_finca, nombre_cultivo, fecha_visita, estado_visita
FROM v_visitas_detalle
WHERE id_tenant = (SELECT id_tenant FROM tenants WHERE nit_rut = '900123456-1')
ORDER BY fecha_visita DESC;

-- Alertas (equivale a pantalla_alertas): próximas visitas en <= 15 días o vencidas, no atendidas
SELECT cliente, fecha_proxima_visita, DATEDIFF(fecha_proxima_visita, CURDATE()) AS dias
FROM v_visitas_detalle
WHERE id_tenant = (SELECT id_tenant FROM tenants WHERE nit_rut = '900123456-1')
  AND fecha_proxima_visita IS NOT NULL
  AND proxima_atendida = 0
  AND fecha_proxima_visita <= CURDATE() + INTERVAL 15 DAY
ORDER BY fecha_proxima_visita;
