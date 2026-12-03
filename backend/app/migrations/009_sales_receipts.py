"""
Migración 009: Esquema de recibos de venta, cobros y saldos de clientes.
Spec 007, RF-070, RF-071, RF-072, RF-074, RF-075, RF-077 y D-12.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""
VERSION = "009_sales_receipts"
DESCRIPCION = "Crear tablas de recibos, cobros, abonos, devoluciones y caja; añadir taxable y saldo_pendiente; limite_credito a NUMERIC"

TABLA_ARTICULOS = "articles"
TABLA_CLIENTES = "clientes"
TABLA_CLIENTES_NUEVA = "clientes_nueva_009"

TABLAS_SQL = [
    """
    CREATE TABLE IF NOT EXISTS company_settings (
        clave TEXT PRIMARY KEY,
        valor TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS sales_receipts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        numero TEXT NOT NULL UNIQUE,
        customer_id INTEGER NOT NULL REFERENCES clientes(id),
        user_id INTEGER NOT NULL REFERENCES users(id),
        status TEXT NOT NULL DEFAULT 'emitido' CHECK (status IN ('emitido', 'anulado')),
        subtotal_bruto NUMERIC(15,2) NOT NULL DEFAULT 0,
        descuento NUMERIC(15,2) NOT NULL DEFAULT 0,
        base_gravada NUMERIC(15,2) NOT NULL DEFAULT 0,
        subtotal_exento NUMERIC(15,2) NOT NULL DEFAULT 0,
        iva NUMERIC(15,2) NOT NULL DEFAULT 0,
        total NUMERIC(15,2) NOT NULL DEFAULT 0,
        fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS sales_receipt_lines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        receipt_id INTEGER NOT NULL REFERENCES sales_receipts(id),
        article_id INTEGER NOT NULL REFERENCES articles(id),
        quantity NUMERIC(15,3) NOT NULL,
        unit_price NUMERIC(15,2) NOT NULL,
        taxable BOOLEAN NOT NULL,
        tax_rate NUMERIC(5,4) NOT NULL,
        importe_bruto NUMERIC(15,2) NOT NULL,
        parte_descuento NUMERIC(15,2) NOT NULL DEFAULT 0,
        iva NUMERIC(15,2) NOT NULL DEFAULT 0,
        line_total NUMERIC(15,2) NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS sales_receipt_payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        receipt_id INTEGER NOT NULL REFERENCES sales_receipts(id),
        tipo TEXT NOT NULL CHECK (tipo IN ('efectivo', 'plastico', 'credito')),
        amount NUMERIC(15,2) NOT NULL CHECK (amount > 0),
        fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS customer_payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL REFERENCES clientes(id),
        amount NUMERIC(15,2) NOT NULL CHECK (amount > 0),
        forma TEXT NOT NULL CHECK (forma IN ('efectivo', 'plastico')),
        user_id INTEGER NOT NULL REFERENCES users(id),
        fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS payment_applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        payment_id INTEGER NOT NULL REFERENCES customer_payments(id),
        receipt_id INTEGER NOT NULL REFERENCES sales_receipts(id),
        amount NUMERIC(15,2) NOT NULL CHECK (amount > 0),
        fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS customer_refunds (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL REFERENCES clientes(id),
        receipt_id INTEGER NOT NULL REFERENCES sales_receipts(id),
        amount NUMERIC(15,2) NOT NULL CHECK (amount > 0),
        user_id INTEGER NOT NULL REFERENCES users(id),
        fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        motivo TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS cash_movements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo TEXT NOT NULL CHECK (tipo IN ('entrada', 'salida')),
        amount NUMERIC(15,2) NOT NULL CHECK (amount > 0),
        origen TEXT NOT NULL CHECK (origen IN ('abono', 'devolucion')),
        referencia_id INTEGER,
        user_id INTEGER NOT NULL REFERENCES users(id),
        fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
]

INDICES_SQL = [
    "CREATE INDEX IF NOT EXISTS idx_sales_receipts_customer_id ON sales_receipts(customer_id);",
    "CREATE INDEX IF NOT EXISTS idx_sales_receipts_status ON sales_receipts(status);",
    "CREATE INDEX IF NOT EXISTS idx_sales_receipt_lines_receipt_id ON sales_receipt_lines(receipt_id);",
    "CREATE INDEX IF NOT EXISTS idx_sales_receipt_payments_receipt_id ON sales_receipt_payments(receipt_id);",
    "CREATE INDEX IF NOT EXISTS idx_customer_payments_customer_id ON customer_payments(customer_id);",
    "CREATE INDEX IF NOT EXISTS idx_payment_applications_payment_id ON payment_applications(payment_id);",
    "CREATE INDEX IF NOT EXISTS idx_payment_applications_receipt_id ON payment_applications(receipt_id);",
    "CREATE INDEX IF NOT EXISTS idx_customer_refunds_receipt_id ON customer_refunds(receipt_id);",
]

TABLAS_NUEVAS = [
    "company_settings",
    "sales_receipts",
    "sales_receipt_lines",
    "sales_receipt_payments",
    "customer_payments",
    "payment_applications",
    "customer_refunds",
    "cash_movements",
]


def _existe_tabla(cursor, nombre):
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (nombre,))
    return cursor.fetchone() is not None


def _columnas(cursor, tabla):
    return [fila[1] for fila in cursor.execute(f"PRAGMA table_info({tabla})").fetchall()]


def _reconstruir_clientes(cursor):
    """
    Convierte limite_credito de REAL a NUMERIC(15,2) y añade saldo_pendiente con CHECK >= 0.
    SQLite no permite cambiar el tipo de una columna, así que se reconstruye la tabla
    copiando los datos con ROUND(..., 2).
    """
    cursor.execute(f"DROP TABLE IF EXISTS {TABLA_CLIENTES_NUEVA};")
    cursor.execute(f"""
        CREATE TABLE {TABLA_CLIENTES_NUEVA} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            contacto TEXT,
            telefono TEXT,
            email TEXT,
            direccion TEXT,
            limite_credito NUMERIC(15,2) NOT NULL DEFAULT 0.00,
            saldo_pendiente NUMERIC(15,2) NOT NULL DEFAULT 0.00 CHECK (saldo_pendiente >= 0),
            activo BOOLEAN NOT NULL DEFAULT 1,
            fecha_creacion DATETIME NOT NULL DEFAULT (datetime('now'))
        );
    """)
    cursor.execute(f"""
        INSERT INTO {TABLA_CLIENTES_NUEVA}
            (id, nombre, contacto, telefono, email, direccion, limite_credito, activo, fecha_creacion)
        SELECT id, nombre, contacto, telefono, email, direccion,
               ROUND(limite_credito, 2), activo, fecha_creacion
        FROM {TABLA_CLIENTES};
    """)
    cursor.execute(f"DROP TABLE {TABLA_CLIENTES};")
    cursor.execute(f"ALTER TABLE {TABLA_CLIENTES_NUEVA} RENAME TO {TABLA_CLIENTES};")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_clientes_nombre ON clientes(nombre);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_clientes_activo ON clientes(activo);")


def up(conn):
    """
    Crea las tablas de recibos, cobros, abonos, devoluciones y caja.
    Añade taxable a articles y reconstruye clientes con limite_credito NUMERIC y saldo_pendiente.
    Idempotente: si ya está aplicada, no cambia nada.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    for sentencia in TABLAS_SQL:
        cursor.execute(sentencia)

    for sentencia in INDICES_SQL:
        cursor.execute(sentencia)

    if "taxable" not in _columnas(cursor, TABLA_ARTICULOS):
        cursor.execute(
            f"ALTER TABLE {TABLA_ARTICULOS} ADD COLUMN taxable BOOLEAN NOT NULL DEFAULT 1;"
        )

    columnas_clientes = _columnas(cursor, TABLA_CLIENTES)
    if "saldo_pendiente" not in columnas_clientes or _tipo_limite_es_real(cursor):
        _reconstruir_clientes(cursor)

    conn.commit()
    print(f"✓ Migración {VERSION} aplicada")


def _tipo_limite_es_real(cursor):
    for fila in cursor.execute(f"PRAGMA table_info({TABLA_CLIENTES})").fetchall():
        if fila[1] == "limite_credito":
            return fila[2].upper() == "REAL"
    return False


def down(conn):
    """
    Revierte la migración: elimina las tablas nuevas y las columnas añadidas.
    Conserva artículos y clientes; limite_credito vuelve a REAL.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    for tabla in reversed(TABLAS_NUEVAS):
        cursor.execute(f"DROP TABLE IF EXISTS {tabla};")

    if "taxable" in _columnas(cursor, TABLA_ARTICULOS):
        cursor.execute(f"ALTER TABLE {TABLA_ARTICULOS} DROP COLUMN taxable;")

    if _existe_tabla(cursor, TABLA_CLIENTES) and "saldo_pendiente" in _columnas(cursor, TABLA_CLIENTES):
        cursor.execute(f"DROP TABLE IF EXISTS {TABLA_CLIENTES_NUEVA};")
        cursor.execute(f"""
            CREATE TABLE {TABLA_CLIENTES_NUEVA} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                contacto TEXT,
                telefono TEXT,
                email TEXT,
                direccion TEXT,
                limite_credito REAL NOT NULL DEFAULT 0.0,
                activo BOOLEAN NOT NULL DEFAULT 1,
                fecha_creacion DATETIME NOT NULL DEFAULT (datetime('now'))
            );
        """)
        cursor.execute(f"""
            INSERT INTO {TABLA_CLIENTES_NUEVA}
                (id, nombre, contacto, telefono, email, direccion, limite_credito, activo, fecha_creacion)
            SELECT id, nombre, contacto, telefono, email, direccion,
                   limite_credito, activo, fecha_creacion
            FROM {TABLA_CLIENTES};
        """)
        cursor.execute(f"DROP TABLE {TABLA_CLIENTES};")
        cursor.execute(f"ALTER TABLE {TABLA_CLIENTES_NUEVA} RENAME TO {TABLA_CLIENTES};")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_clientes_nombre ON clientes(nombre);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_clientes_activo ON clientes(activo);")

    conn.commit()
    print(f"✓ Migración {VERSION} revertida")
