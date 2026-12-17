-- ============================================================
-- SILVER · stg_clientes_crm
-- La fuente con datos personales. Silver la conserva completa para
-- quien tenga derecho (olist_gobierno); gold solo recibe lo minimo
-- necesario: ni direccion ni fecha de nacimiento (minimizacion).
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_clientes_crm (
  CONSTRAINT email_con_formato EXPECT (email RLIKE '^[^@ ]+@[^@ ]+\\.[^@ ]+$'),
  CONSTRAINT segmento_conocido EXPECT (segmento IN ('estandar', 'premium', 'corporativo'))
)
COMMENT 'Grano: una fila por persona del CRM (customer_id = customer_unique_id de Olist). Contiene PII.'
TBLPROPERTIES ('capa' = 'silver', 'contiene_pii' = 'true')
AS
WITH origen AS (
  SELECT * FROM bronze.clientes_crm
)
SELECT
  customer_unique_id                     AS customer_id,
  trim(nombre_completo)                  AS nombre_completo,
  lower(trim(email))                     AS email,
  trim(telefono)                         AS telefono,
  trim(direccion)                        AS direccion,
  try_cast(fecha_nacimiento AS DATE)          AS fecha_nacimiento,

  -- El dato derivado que SI puede viajar a gold: un rango, no la fecha.
  -- Fecha de referencia FIJA (fin del dataset): con current_date() el
  -- rango cambiaria cada ano sin que cambie el dato.
  CASE
    WHEN try_cast(fecha_nacimiento AS DATE) IS NULL THEN 'desconocido'
    WHEN floor(months_between(DATE'2018-12-31', try_cast(fecha_nacimiento AS DATE)) / 12) < 25 THEN '18-24'
    WHEN floor(months_between(DATE'2018-12-31', try_cast(fecha_nacimiento AS DATE)) / 12) < 35 THEN '25-34'
    WHEN floor(months_between(DATE'2018-12-31', try_cast(fecha_nacimiento AS DATE)) / 12) < 45 THEN '35-44'
    WHEN floor(months_between(DATE'2018-12-31', try_cast(fecha_nacimiento AS DATE)) / 12) < 55 THEN '45-54'
    ELSE '55+'
  END                                    AS rango_edad,

  lower(trim(segmento))                  AS segmento,
  lower(trim(consentimiento_marketing)) = 'true' AS consentimiento_marketing,
  try_cast(fecha_alta_crm AS DATE)            AS fecha_alta_crm,

  _archivo_origen AS archivo_origen,
  _cargado_en     AS cargado_en
FROM origen;
