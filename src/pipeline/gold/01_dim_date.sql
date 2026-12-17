-- ============================================================
-- GOLD · dim_date
-- Garantiza que no falte ningun dia aunque no haya ventas ese dia.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.dim_date
COMMENT 'Grano: una fila por dia calendario entre 2016-01-01 y 2018-12-31.'
TBLPROPERTIES ('capa' = 'gold')
AS
WITH fechas AS (
  SELECT explode(sequence(DATE'2016-01-01', DATE'2018-12-31', INTERVAL 1 DAY)) AS fecha
)
SELECT
  md5(CAST(fecha AS STRING))        AS date_sk,
  fecha,
  year(fecha)                       AS anio,
  quarter(fecha)                    AS trimestre,
  month(fecha)                      AS mes,
  dayofweek(fecha)                  AS dia_semana,
  date_format(fecha, 'MMMM')        AS nombre_mes,
  CAST(date_trunc('MONTH', fecha) AS DATE) AS inicio_mes,
  last_day(fecha)                   AS fin_mes,
  date_format(fecha, 'yyyy-MM')     AS anio_mes,

  -- weekday(): 0 = lunes ... 6 = domingo. No depende de la
  -- configuracion regional de la sesion.
  weekday(fecha) IN (5, 6)          AS es_fin_semana
FROM fechas;
