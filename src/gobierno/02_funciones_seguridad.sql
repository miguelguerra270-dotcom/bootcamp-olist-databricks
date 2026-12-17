-- ============================================================
-- GOBIERNO · 02 · FUNCIONES DE MASCARA Y FILTRO (Nivel 2)
-- Las funciones de las politicas ABAC NO preguntan quien consulta:
-- eso lo decide la clausula TO/EXCEPT de la politica. Asi una misma
-- funcion sirve para cualquier grupo y se prueba con un SELECT.
--
--   SELECT gobierno.mascara_email('daniela.barbosa403@example.org');
--   -> d***@example.org
-- ============================================================

USE CATALOG ${catalogo};

CREATE OR REPLACE FUNCTION gobierno.mascara_email(valor STRING)
RETURNS STRING
COMMENT 'ABAC POL-02. Conserva la inicial y el dominio: d***@example.org'
RETURN CASE
  WHEN valor IS NULL THEN NULL
  ELSE concat(left(valor, 1), '***@', substring_index(valor, '@', -1))
END;

CREATE OR REPLACE FUNCTION gobierno.mascara_telefono(valor STRING)
RETURNS STRING
COMMENT 'ABAC POL-02. Solo los cuatro ultimos digitos: ***-3076'
RETURN CASE
  WHEN valor IS NULL THEN NULL
  ELSE concat('***-', right(valor, 4))
END;

CREATE OR REPLACE FUNCTION gobierno.mascara_nombre(valor STRING)
RETURNS STRING
COMMENT 'ABAC POL-02. Solo iniciales: Daniela Barbosa Martins -> D. B. M.'
RETURN CASE
  WHEN valor IS NULL OR valor = 'sin_crm' THEN valor
  ELSE array_join(transform(split(valor, ' '), x -> concat(left(x, 1), '.')), ' ')
END;

CREATE OR REPLACE FUNCTION gobierno.filtro_estado_sp(estado STRING)
RETURNS BOOLEAN
COMMENT 'ABAC POL-04. Fila visible solo si pertenece a Sao Paulo'
RETURN estado = 'SP';
