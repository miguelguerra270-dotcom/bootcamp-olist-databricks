-- ============================================================
-- GOBIERNO · 04 · RLS Y MASCARAS CLASICAS (por tabla)
-- La alternativa anterior a ABAC, para comparar: el filtro y las
-- mascaras se atan a UNA tabla concreta. Funciona, pero:
--   1. hay que repetirlo en cada tabla nueva, y
--   2. CREATE OR REPLACE TABLE lo borra: por eso este script vuelve
--      a aplicarlos justo despues de reconstruir la tabla.
-- Esa ventana de segundos sin proteccion es la razon de ser de ABAC.
--
-- consumo.clientes_contacto: lista para campanas comerciales.
-- POL-11: solo clientes con consentimiento de marketing.
-- ============================================================

USE CATALOG ${catalogo};

-- La funcion de filtro lee la tabla de derechos con la identidad de
-- quien consulta: los consumidores necesitan verla (solo esa tabla).
GRANT USE SCHEMA ON SCHEMA gobierno TO `olist_analistas`;
GRANT USE SCHEMA ON SCHEMA gobierno TO `olist_analistas_sp`;
GRANT SELECT ON TABLE gobierno.acceso_por_estado TO `olist_analistas`;
GRANT SELECT ON TABLE gobierno.acceso_por_estado TO `olist_analistas_sp`;

-- Filtro con tabla de derechos: el acceso se concede con datos
-- (INSERT en gobierno.acceso_por_estado), no con codigo.
CREATE OR REPLACE FUNCTION gobierno.rf_estado_por_derechos(p_estado STRING)
RETURNS BOOLEAN
COMMENT 'RLS clasico POL-04. Gobierno ve todo; el resto, los estados concedidos'
RETURN is_account_group_member('olist_gobierno')
    OR EXISTS (
         SELECT 1
         FROM gobierno.acceso_por_estado AS a
         WHERE a.usuario = current_user()
           AND a.estado  = p_estado
       );

-- Las mascaras clasicas SI preguntan quien consulta: no hay
-- clausula TO que lo resuelva por ellas.
CREATE OR REPLACE FUNCTION gobierno.mc_email_clasico(valor STRING)
RETURNS STRING
COMMENT 'Mascara clasica POL-02. Sin mascara para olist_gobierno'
RETURN CASE
  WHEN is_account_group_member('olist_gobierno') THEN valor
  ELSE gobierno.mascara_email(valor)
END;

CREATE OR REPLACE FUNCTION gobierno.mc_telefono_clasico(valor STRING)
RETURNS STRING
COMMENT 'Mascara clasica POL-02. Sin mascara para olist_gobierno'
RETURN CASE
  WHEN is_account_group_member('olist_gobierno') THEN valor
  ELSE gobierno.mascara_telefono(valor)
END;

CREATE OR REPLACE TABLE consumo.clientes_contacto
COMMENT 'Grano: una fila por persona con consentimiento de marketing. RLS y mascaras por tabla (clasico).'
AS
SELECT
  customer_id,
  nombre_completo,
  email,
  telefono,
  estado,
  segmento
FROM gold.dim_customer
WHERE consentimiento_marketing;

ALTER TABLE consumo.clientes_contacto SET ROW FILTER gobierno.rf_estado_por_derechos ON (estado);
ALTER TABLE consumo.clientes_contacto ALTER COLUMN email    SET MASK gobierno.mc_email_clasico;
ALTER TABLE consumo.clientes_contacto ALTER COLUMN telefono SET MASK gobierno.mc_telefono_clasico;
