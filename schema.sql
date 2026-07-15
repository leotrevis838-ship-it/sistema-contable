-- ============================================================
-- Esquema PostgreSQL: Sistema Contable (Libro Mayor & Diario)
-- ============================================================
-- Ejecutar como: psql -U contable_user -d contable_db -f schema.sql

CREATE TABLE IF NOT EXISTS compras (
    id              VARCHAR(40) PRIMARY KEY,
    fecha           DATE NOT NULL,
    comprobante     VARCHAR(60) NOT NULL,
    proveedor       VARCHAR(150) NOT NULL,
    ruc             VARCHAR(20),
    descripcion     VARCHAR(250),
    base            NUMERIC(14,2) NOT NULL CHECK (base >= 0),
    igv             NUMERIC(14,2) NOT NULL CHECK (igv >= 0),
    total           NUMERIC(14,2) NOT NULL CHECK (total >= 0),
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ventas (
    id              VARCHAR(40) PRIMARY KEY,
    fecha           DATE NOT NULL,
    tipo_comprobante VARCHAR(20) NOT NULL DEFAULT 'Factura' CHECK (tipo_comprobante IN ('Factura','Boleta')),
    comprobante     VARCHAR(60) NOT NULL,
    cliente         VARCHAR(150) NOT NULL,
    ruc             VARCHAR(20),
    descripcion     VARCHAR(250),
    base            NUMERIC(14,2) NOT NULL CHECK (base >= 0),
    igv             NUMERIC(14,2) NOT NULL CHECK (igv >= 0),
    total           NUMERIC(14,2) NOT NULL CHECK (total >= 0),
    costo           NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (costo >= 0),
    retencion       NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (retencion >= 0),
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- La retención (12%) solo puede existir si el comprobante es Factura
    CONSTRAINT retencion_solo_factura CHECK (retencion = 0 OR tipo_comprobante = 'Factura')
);

CREATE TABLE IF NOT EXISTS asientos_iniciales (
    id              VARCHAR(40) PRIMARY KEY,
    fecha           DATE NOT NULL,
    glosa           VARCHAR(300) NOT NULL,
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS asientos_iniciales_lineas (
    id              SERIAL PRIMARY KEY,
    asiento_id      VARCHAR(40) NOT NULL REFERENCES asientos_iniciales(id) ON DELETE CASCADE,
    cuenta          VARCHAR(20) NOT NULL,
    nombre          VARCHAR(150) NOT NULL,
    naturaleza      CHAR(1) NOT NULL CHECK (naturaleza IN ('D','H')),
    debe            NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (debe >= 0),
    haber           NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (haber >= 0)
);

CREATE INDEX IF NOT EXISTS idx_compras_fecha ON compras(fecha);
CREATE INDEX IF NOT EXISTS idx_ventas_fecha ON ventas(fecha);
CREATE INDEX IF NOT EXISTS idx_asientos_iniciales_fecha ON asientos_iniciales(fecha);
CREATE INDEX IF NOT EXISTS idx_lineas_asiento_id ON asientos_iniciales_lineas(asiento_id);
