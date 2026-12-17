-- ============================================================
-- GOBIERNO · 01 · ETIQUETAS GOBERNADAS (Nivel 2)
-- Una etiqueta gobernada tiene valores permitidos cerrados y
-- permisos propios (quien puede asignarla). Son de CUENTA: se crean
-- una vez y valen para todos los catalogos.
--
-- Por que gobernadas y no libres: con etiquetas libres, alguien
-- escribe 'PII', otro 'pii' y otro 'personal', y la politica ABAC
-- que busca has_tag_value('pii', 'email') no encuentra nada.
--
-- @tolerar_existente: si la etiqueta ya existe, el CREATE falla y se
-- continua; el ALTER siguiente sincroniza los valores con el repo.
-- Los valores coinciden con la seccion etiquetas de
-- gobierno/contrato_gobierno.yml (la CI lo comprueba).
-- ============================================================

-- @tolerar_existente
CREATE GOVERNED TAG sensibilidad VALUES ('publico', 'interno', 'confidencial', 'restringido');
ALTER GOVERNED TAG sensibilidad SET VALUES ('publico', 'interno', 'confidencial', 'restringido');
ALTER GOVERNED TAG sensibilidad SET DESCRIPTION 'Nivel de sensibilidad del activo. Politica POL-01.';

-- @tolerar_existente
CREATE GOVERNED TAG pii VALUES ('nombre', 'email', 'telefono', 'direccion', 'fecha_nacimiento', 'identificador', 'texto_libre');
ALTER GOVERNED TAG pii SET VALUES ('nombre', 'email', 'telefono', 'direccion', 'fecha_nacimiento', 'identificador', 'texto_libre');
ALTER GOVERNED TAG pii SET DESCRIPTION 'Categoria de dato personal. Activa las mascaras ABAC (POL-02).';

-- @tolerar_existente
CREATE GOVERNED TAG dominio VALUES ('comercial', 'clientes', 'logistica', 'finanzas');
ALTER GOVERNED TAG dominio SET VALUES ('comercial', 'clientes', 'logistica', 'finanzas');
ALTER GOVERNED TAG dominio SET DESCRIPTION 'Dominio de datos responsable del activo.';

-- @tolerar_existente
CREATE GOVERNED TAG cde VALUES ('si');
ALTER GOVERNED TAG cde SET VALUES ('si');
ALTER GOVERNED TAG cde SET DESCRIPTION 'Elemento critico de datos. Ver gobierno.cde.';

-- @tolerar_existente
CREATE GOVERNED TAG rls VALUES ('estado');
ALTER GOVERNED TAG rls SET VALUES ('estado');
ALTER GOVERNED TAG rls SET DESCRIPTION 'Columna usada por el filtro de filas por region (POL-04).';

-- @tolerar_existente
CREATE GOVERNED TAG owner_negocio VALUES ('gerencia_comercial', 'gerencia_clientes', 'gerencia_operaciones');
ALTER GOVERNED TAG owner_negocio SET VALUES ('gerencia_comercial', 'gerencia_clientes', 'gerencia_operaciones');
ALTER GOVERNED TAG owner_negocio SET DESCRIPTION 'Area de negocio duena del dato (Owner).';

-- @tolerar_existente
CREATE GOVERNED TAG steward VALUES ('gobierno_comercial', 'gobierno_clientes', 'gobierno_logistica');
ALTER GOVERNED TAG steward SET VALUES ('gobierno_comercial', 'gobierno_clientes', 'gobierno_logistica');
ALTER GOVERNED TAG steward SET DESCRIPTION 'Steward responsable de la calidad y la clasificacion.';
