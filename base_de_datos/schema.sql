-- =====================================================================
-- ESQUEMA DE BASE DE DATOS - FARMACIA LAUREN
-- =====================================================================
-- Este archivo une el modelo académico (DER con LOTE y CLIENTE/fiado)
-- con las tablas pedidas en el prompt de la app real (usuarios, roles,
-- auditoria, movimientos_inventario, cajas).
--
-- Convención: todas las llaves primarias se llaman id_<tabla_singular>.
-- =====================================================================

-- ---------- SEGURIDAD Y USUARIOS ----------

CREATE TABLE IF NOT EXISTS roles (
    id_rol      INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre      TEXT NOT NULL UNIQUE          -- 'administrador' | 'empleado'
);

CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario      INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_usuario  TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    password_salt   TEXT NOT NULL,
    nombre_completo TEXT NOT NULL,
    id_rol          INTEGER NOT NULL,
    activo          INTEGER NOT NULL DEFAULT 1,   -- 1 = activo, 0 = desactivado
    fecha_creacion  TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (id_rol) REFERENCES roles(id_rol)
);

-- ---------- CATÁLOGO DE PRODUCTOS ----------

CREATE TABLE IF NOT EXISTS categorias (
    id_categoria    INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS productos (
    id_producto     INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo          TEXT NOT NULL UNIQUE,
    nombre          TEXT NOT NULL,
    id_categoria    INTEGER,
    descripcion     TEXT,
    marca           TEXT,
    precio_compra   REAL NOT NULL DEFAULT 0 CHECK (precio_compra >= 0),
    precio_venta    REAL NOT NULL DEFAULT 0 CHECK (precio_venta >= 0),
    stock_minimo    INTEGER NOT NULL DEFAULT 0 CHECK (stock_minimo >= 0),
    fecha_registro  TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    estado          TEXT NOT NULL DEFAULT 'activo',   -- 'activo' | 'inactivo'
    FOREIGN KEY (id_categoria) REFERENCES categorias(id_categoria)
);

-- Nota importante: aquí NO guardamos "stock_actual" como columna fija.
-- El stock real de un producto es la suma de cantidad_disponible de
-- todos sus lotes vigentes (ver tabla lotes). Esto evita que el stock
-- se desincronice del detalle real de vencimientos.

-- ---------- PROVEEDORES Y COMPRAS ----------

CREATE TABLE IF NOT EXISTS proveedores (
    id_proveedor        INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre               TEXT NOT NULL,
    empresa              TEXT,
    telefono             TEXT,
    correo               TEXT,
    direccion            TEXT,
    nit                  TEXT,
    plazo_credito_dias   INTEGER DEFAULT 0,
    estado               TEXT NOT NULL DEFAULT 'activo'
);

CREATE TABLE IF NOT EXISTS compras (
    id_compra           INTEGER PRIMARY KEY AUTOINCREMENT,
    id_proveedor         INTEGER NOT NULL,
    id_usuario           INTEGER NOT NULL,
    fecha                TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    numero_factura       TEXT,
    total                REAL NOT NULL DEFAULT 0 CHECK (total >= 0),
    estado               TEXT NOT NULL DEFAULT 'pendiente',  -- pendiente|pagada|pagada_parcial
    FOREIGN KEY (id_proveedor) REFERENCES proveedores(id_proveedor),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

CREATE TABLE IF NOT EXISTS detalle_compras (
    id_detalle_compra    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_compra             INTEGER NOT NULL,
    id_producto           INTEGER NOT NULL,
    cantidad               INTEGER NOT NULL CHECK (cantidad > 0),
    precio_compra_unitario REAL NOT NULL CHECK (precio_compra_unitario >= 0),
    FOREIGN KEY (id_compra) REFERENCES compras(id_compra),
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
);

-- ---------- LOTES (control de vencimiento) ----------
-- Cada entrada de mercadería genera un lote propio, con su propia
-- fecha de vencimiento. Un mismo producto puede tener varios lotes
-- vivos a la vez con vencimientos distintos (esto es lo que el
-- prompt simplificado no contemplaba, y que decidiste mantener).

CREATE TABLE IF NOT EXISTS lotes (
    id_lote               INTEGER PRIMARY KEY AUTOINCREMENT,
    id_producto            INTEGER NOT NULL,
    id_compra              INTEGER,                 -- puede ser NULL (carga inicial de inventario)
    numero_lote            TEXT,
    cantidad_ingresada     INTEGER NOT NULL CHECK (cantidad_ingresada >= 0),
    cantidad_disponible    INTEGER NOT NULL CHECK (cantidad_disponible >= 0),
    fecha_vencimiento      TEXT NOT NULL,
    fecha_ingreso           TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto),
    FOREIGN KEY (id_compra) REFERENCES compras(id_compra)
);

-- ---------- CLIENTES Y CRÉDITO (fiado) ----------

CREATE TABLE IF NOT EXISTS clientes (
    id_cliente     INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT NOT NULL,
    apellido        TEXT,
    telefono        TEXT,
    direccion       TEXT,
    ci_nit          TEXT,
    estado          TEXT NOT NULL DEFAULT 'activo'
);

-- ---------- VENTAS ----------

CREATE TABLE IF NOT EXISTS ventas (
    id_venta       INTEGER PRIMARY KEY AUTOINCREMENT,
    id_cliente      INTEGER,             -- NULL = venta al contado sin registrar cliente
    id_usuario      INTEGER NOT NULL,    -- empleado que atendió
    fecha_hora      TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    metodo_pago     TEXT NOT NULL,       -- efectivo | qr | tarjeta | fiado
    estado          TEXT NOT NULL DEFAULT 'pagada',  -- pagada|fiada|fiada_parcial|anulada
    total            REAL NOT NULL DEFAULT 0 CHECK (total >= 0),
    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

CREATE TABLE IF NOT EXISTS detalle_ventas (
    id_detalle_venta     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_venta              INTEGER NOT NULL,
    id_lote                INTEGER NOT NULL,     -- se vende de un lote específico (control PEPS)
    cantidad                INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unitario         REAL NOT NULL CHECK (precio_unitario >= 0),
    FOREIGN KEY (id_venta) REFERENCES ventas(id_venta),
    FOREIGN KEY (id_lote) REFERENCES lotes(id_lote)
);

-- ---------- CRÉDITOS (fiado) Y PAGOS PARCIALES ----------

CREATE TABLE IF NOT EXISTS creditos_cliente (
    id_credito       INTEGER PRIMARY KEY AUTOINCREMENT,
    id_cliente        INTEGER NOT NULL,
    id_venta           INTEGER NOT NULL UNIQUE,
    monto_total          REAL NOT NULL CHECK (monto_total >= 0),
    saldo_pendiente       REAL NOT NULL CHECK (saldo_pendiente >= 0),
    estado                TEXT NOT NULL DEFAULT 'pendiente',  -- pendiente|pagado_parcial|pagado_total
    fecha                  TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente),
    FOREIGN KEY (id_venta) REFERENCES ventas(id_venta)
);

CREATE TABLE IF NOT EXISTS pagos_credito (
    id_pago         INTEGER PRIMARY KEY AUTOINCREMENT,
    id_credito       INTEGER NOT NULL,
    id_usuario        INTEGER NOT NULL,
    monto              REAL NOT NULL CHECK (monto > 0),
    fecha_hora         TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (id_credito) REFERENCES creditos_cliente(id_credito),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

-- ---------- GASTOS ----------

CREATE TABLE IF NOT EXISTS gastos (
    id_gasto        INTEGER PRIMARY KEY AUTOINCREMENT,
    concepto         TEXT NOT NULL,
    categoria         TEXT,               -- alquiler | servicios | sueldos | reparacion | otro
    monto              REAL NOT NULL CHECK (monto > 0),
    metodo_pago         TEXT NOT NULL,
    fecha_hora           TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    id_usuario            INTEGER NOT NULL,
    descripcion            TEXT,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

-- ---------- MOVIMIENTOS DE INVENTARIO (bitácora) ----------

CREATE TABLE IF NOT EXISTS movimientos_inventario (
    id_movimiento    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_producto        INTEGER NOT NULL,
    id_lote              INTEGER,
    tipo                   TEXT NOT NULL,      -- entrada | salida | ajuste | vencimiento
    cantidad                INTEGER NOT NULL,
    fecha_hora               TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    referencia                 TEXT,           -- ej. 'compra:12' o 'venta:45'
    id_usuario                  INTEGER NOT NULL,
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto),
    FOREIGN KEY (id_lote) REFERENCES lotes(id_lote),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

-- ---------- CAJA ----------

CREATE TABLE IF NOT EXISTS cajas (
    id_caja          INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario         INTEGER NOT NULL,       -- quién abrió la caja
    fecha_apertura       TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    fecha_cierre           TEXT,
    monto_apertura           REAL NOT NULL DEFAULT 0,
    monto_cierre               REAL,
    diferencia                   REAL,
    observaciones                  TEXT,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

CREATE TABLE IF NOT EXISTS movimientos_caja (
    id_movimiento_caja   INTEGER PRIMARY KEY AUTOINCREMENT,
    id_caja                INTEGER NOT NULL,
    tipo                      TEXT NOT NULL,   -- ingreso_venta|pago_credito|pago_proveedor|pago_gasto|retiro
    monto                      REAL NOT NULL,
    metodo_pago                  TEXT,
    referencia                     TEXT,       -- ej. 'venta:45'
    fecha_hora                       TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (id_caja) REFERENCES cajas(id_caja)
);

-- ---------- AUDITORÍA ----------

CREATE TABLE IF NOT EXISTS auditoria (
    id_auditoria     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario         INTEGER NOT NULL,
    accion               TEXT NOT NULL,
    modulo                 TEXT NOT NULL,
    descripcion               TEXT,
    fecha_hora                 TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

-- ---------- ÍNDICES ÚTILES ----------

CREATE INDEX IF NOT EXISTS idx_lotes_producto ON lotes(id_producto);
CREATE INDEX IF NOT EXISTS idx_lotes_vencimiento ON lotes(fecha_vencimiento);
CREATE INDEX IF NOT EXISTS idx_ventas_fecha ON ventas(fecha_hora);
CREATE INDEX IF NOT EXISTS idx_detalle_ventas_venta ON detalle_ventas(id_venta);
CREATE INDEX IF NOT EXISTS idx_movimientos_inventario_producto ON movimientos_inventario(id_producto);
