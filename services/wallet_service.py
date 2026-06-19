from database import get_connection


class WalletService:

    def create_wallet(self, email):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO wallets (user_email, balance)
            VALUES (?, 0)
        """, (email,))

        conn.commit()
        conn.close()

    def credit(self, email, amount):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE wallets
            SET balance = balance + ?
            WHERE user_email=?
        """, (amount, email))

        conn.commit()
        conn.close()

    def get_balance(self, email):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT balance FROM wallets WHERE user_email=?
        """, (email,))

        row = cursor.fetchone()
        conn.close()

        return row[0] if row else 0