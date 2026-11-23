"""
Migración 001: Crear tablas articulos y movimientos_inventario.
Spec 002: RF-010, RF-014.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""

VERSION = "001_crear_articulos_y_movimientos"
DESCRIPCION = "Crear tablas articulos y movimientos_inventario con indices y restricciones"


def up(conn):
    """
    Aplica la migración en la base de datos SQLite.
    
    Args:
        conn: Conexión sqlite3 activa o engine/connection de SQLAlchemy.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    # Tabla articulos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS articulos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo VARCHAR(50) NOT NULL,
            codigo_barras VARCHAR(13),
            nombre VARCHAR(200) NOT NULL,
            descripcion VARCHAR(500),
            costo NUMERIC(15, 2) NOT NULL,
            precio NUMERIC(15, 2) NOT NULL,
            stock NUMERIC(15, 3) NOT NULL DEFAULT 0.000,
            stock_minimo NUMERIC(15, 3) NOT NULL DEFAULT 0.000,
            unidad_medida VARCHAR(20) NOT NULL,
            categoria VARCHAR(100),
            activo BOOLEAN NOT NULL DEFAULT 1,
            fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            fecha_actualiza DATETIME
        );
    """)

    # Índices tabla articulos
    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_articulos_codigo ON articulos(codigo);")
    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_articulos_codigo_barras ON articulos(codigo_barras);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_articulos_nombre ON articulos(nombre);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_articulos_categoria ON articulos(categoria);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_articulos_activo ON articulos(activo);")

    # Tabla movimientos_inventario
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movimientos_inventario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            articulo_id INTEGER NOT NULL REFERENCES articulos(id) ON DELETE RESTRICT,
            tipo VARCHAR(20) NOT NULL,
            cantidad NUMERIC(15, 3) NOT NULL,
            costo_unitario NUMERIC(15, 2) NOT NULL,
            stock_anterior NUMERIC(15, 3) NOT NULL,
            stock_nuevo NUMERIC(15, 3) NOT NULL,
            usuario_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            referencia VARCHAR(255)
        );
    """)

    # Índices tabla movimientos_inventario
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_movimientos_articulo_id ON movimientos_inventario(articulo_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_movimientos_usuario_id ON movimientos_inventario(usuario_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_movimientos_fecha ON movimientos_inventario(fecha);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_movimientos_tipo ON movimientos_inventario(tipo);")

    if hasattr(conn, "commit"):
        conn.commit()


def down(conn):
    """
    Revierte la migración en la base de datos SQLite.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn
    cursor.execute("DROP TABLE IF EXISTS movimientos_inventario;")
    cursor.execute("DROP TABLE IF EXISTS articulos;")
    if hasattr(conn, "commit"):
        conn.commit()
