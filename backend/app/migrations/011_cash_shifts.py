"""Add the shift ledger without changing legacy refunds."""
VERSION = "011_cash_shifts"


def up(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS cash_shifts (
        id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
        opened_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, closed_at DATETIME,
        automatic BOOLEAN NOT NULL, opening INTEGER NOT NULL, counted INTEGER,
        expected INTEGER, version INTEGER NOT NULL DEFAULT 0)""")
    conn.execute("""CREATE UNIQUE INDEX IF NOT EXISTS uq_open_shift
                    ON cash_shifts(user_id) WHERE closed_at IS NULL""")
    conn.execute("""CREATE TABLE IF NOT EXISTS cash_entries (
        id INTEGER PRIMARY KEY, shift_id INTEGER NOT NULL REFERENCES cash_shifts(id),
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        kind VARCHAR(24) NOT NULL, method VARCHAR(16) NOT NULL,
        cents INTEGER NOT NULL, reference_id INTEGER, reason VARCHAR(250))""")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_cash_entries_shift_id ON cash_entries(shift_id)")
    conn.commit()


def down(conn):
    conn.execute("DROP TABLE IF EXISTS cash_entries")
    conn.execute("DROP TABLE IF EXISTS cash_shifts")
    conn.commit()
