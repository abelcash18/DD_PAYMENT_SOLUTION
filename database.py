import sqlite3

DB_NAME = "payment.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():

    conn = get_connection()
    cursor = conn.cursor()

    # MERCHANTS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS merchants (
        id TEXT PRIMARY KEY,
        business_name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        wallet_balance INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # PAYMENT LINKS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payment_links (
        id TEXT PRIMARY KEY,
        merchant_id TEXT,
        title TEXT,
        description TEXT,
        amount INTEGER,
        slug TEXT UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # TRANSACTIONS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id TEXT PRIMARY KEY,
        merchant_id TEXT,
        payment_link_id TEXT,
        customer_email TEXT,
        amount INTEGER,
        reference TEXT UNIQUE,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # PASSWORD RESET TOKENS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS password_reset_tokens (
        id TEXT PRIMARY KEY,
        merchant_id TEXT,
        token TEXT UNIQUE,
        expires_at TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (merchant_id) REFERENCES merchants (id)
    )
    """)

    # SETTINGS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()

    # Ensure Paystack Connect fields exist for merchants (safe migration)
    ensure_paystack_fields()


def get_setting(key, default=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key=?", (key,))
    row = cursor.fetchone()
    conn.close()

    return row["value"] if row else default


def set_setting(key, value):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO settings (key, value) VALUES (?, ?)
    ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP
    """, (key, str(value)))
    conn.commit()
    conn.close()

    # Ensure Paystack Connect fields exist for merchants (safe migration)
    ensure_paystack_fields()


def ensure_paystack_fields():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(merchants)")
    existing = [row[1] for row in cursor.fetchall()]

    # Add columns if they don't exist
    fields_to_add = [
        ("paystack_account_id", "TEXT"),
        ("paystack_access_token", "TEXT"),
        ("paystack_refresh_token", "TEXT"),
        ("paystack_token_expires_at", "TIMESTAMP")
    ]

    for name, col_type in fields_to_add:
        if name not in existing:
            try:
                cursor.execute(f"ALTER TABLE merchants ADD COLUMN {name} {col_type}")
            except Exception:
                # If adding a column fails, skip to avoid breaking existing DBs
                pass

    conn.commit()
    conn.close()