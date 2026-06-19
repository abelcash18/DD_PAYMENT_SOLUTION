import uuid
from database import get_connection


class TransactionService:

    def create_transaction(self, merchant_id, payment_link_id, email, amount, reference, status="pending"):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO transactions
            (id, merchant_id, payment_link_id, customer_email, amount, reference, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (str(uuid.uuid4()), merchant_id, payment_link_id, email, amount, reference, status))

        conn.commit()
        conn.close()

    def update_status(self, reference, status):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT merchant_id, customer_email, amount, status
            FROM transactions
            WHERE reference=?
        """, (reference,))

        row = cursor.fetchone()

        if not row or row["status"] == "success":
            conn.close()
            return None

        cursor.execute("""
            UPDATE transactions
            SET status=?
            WHERE reference=?
        """, (status, reference))

        conn.commit()
        conn.close()

        return {
            "merchant_id": row["merchant_id"],
            "email": row["customer_email"],
            "amount": row["amount"],
            "status": row["status"]
        }
    
    def get_transaction(self, reference):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM transactions
            WHERE reference=?
        """, (reference,))

        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        return {
            "id": row["id"],
            "merchant_id": row["merchant_id"],
            "payment_link_id": row["payment_link_id"],
            "customer_email": row["customer_email"],
            "amount": row["amount"],
            "reference": row["reference"],
            "status": row["status"],
            "created_at": row["created_at"]
        }

    def get_all(self):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM transactions ORDER BY created_at DESC")
        rows = cursor.fetchall()

        conn.close()
        return rows