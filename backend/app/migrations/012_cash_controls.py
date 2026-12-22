"""Cash controls 1.1. Keep existing shifts and ledger entries intact."""
VERSION = "012_cash_controls"


def up(conn):
    for table, column, definition in (
        ("cash_shifts", "phase", "VARCHAR(16) NOT NULL DEFAULT 'open'"),
        ("cash_shifts", "details", "JSON"),
        ("cash_entries", "details", "JSON"),
    ):
        if column not in {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
    conn.execute("UPDATE cash_shifts SET phase='closed' WHERE closed_at IS NOT NULL AND phase='open'")
    conn.execute("""CREATE TABLE IF NOT EXISTS cash_requests (
        id INTEGER PRIMARY KEY, shift_id INTEGER NOT NULL REFERENCES cash_shifts(id),
        kind VARCHAR(20) NOT NULL, details JSON NOT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, decided_at DATETIME,
        decided_by INTEGER REFERENCES users(id), approved BOOLEAN, comment VARCHAR(250))""")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_cash_requests_shift_id ON cash_requests(shift_id)")
    conn.commit()
