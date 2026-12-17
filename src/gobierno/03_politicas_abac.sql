-- ============================================================
-- GOBIERNO · 03 · POLITICAS ABAC (Nivel 2)
-- Una politica por regla, adjunta al ESQUEMA gold: cubre las tablas
-- que existen hoy y las que se creen manana. Que columnas se
-- enmascaran no lo dice la politica: lo dicen las ETIQUETAS. Etiquetar
-- una columna nueva con pii = email la protege sin tocar este archivo.
--
-- Ingenieria no figura en EXCEPT a proposito: si quien ejecuta el
-- pipeline entrara en olist_analistas, los refrescos leerian datos
-- enmascarados. Lo impide la tarea preflight, no la politica.
--
-- CREATE OR REPLACE: volver a ejecutar corrige cualquier cambio manual.
-- ============================================================

USE CATALOG ${catalogo};

CREATE OR REPLACE POLICY mascara_email
ON SCHEMA gold
COMMENT 'POL-02. Email enmascarado para analistas'
COLUMN MASK gobierno.mascara_email
TO `olist_analistas`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'email') AS col
ON COLUMN col;

CREATE OR REPLACE POLICY mascara_telefono
ON SCHEMA gold
COMMENT 'POL-02. Telefono enmascarado para analistas'
COLUMN MASK gobierno.mascara_telefono
TO `olist_analistas`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'telefono') AS col
ON COLUMN col;

CREATE OR REPLACE POLICY mascara_nombre
ON SCHEMA gold
COMMENT 'POL-02. Nombre reducido a iniciales para analistas'
COLUMN MASK gobierno.mascara_nombre
TO `olist_analistas`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'nombre') AS col
ON COLUMN col;

CREATE OR REPLACE POLICY filtro_region_sp
ON SCHEMA gold
COMMENT 'POL-04. El analista regional solo ve filas de Sao Paulo'
ROW FILTER gobierno.filtro_estado_sp
TO `olist_analistas_sp`
FOR TABLES
MATCH COLUMNS has_tag_value('rls', 'estado') AS est
USING COLUMNS (est);
