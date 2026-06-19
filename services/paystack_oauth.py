import requests
import logging
from datetime import datetime, timedelta

from config import (
    PAYSTACK_OAUTH_TOKEN_URL,
    PAYSTACK_CONNECT_CLIENT_ID,
    PAYSTACK_CONNECT_CLIENT_SECRET,
)
from database import get_connection

logger = logging.getLogger(__name__)


def _refresh_access_token(refresh_token):
    payload = {
        "client_id": PAYSTACK_CONNECT_CLIENT_ID,
        "client_secret": PAYSTACK_CONNECT_CLIENT_SECRET,
        "grant_type": "refresh_token",
        "refresh_token": refresh_token
    }

    try:
        res = requests.post(PAYSTACK_OAUTH_TOKEN_URL, data=payload, timeout=10)
        return res.json()
    except Exception as e:
        logger.error(f"Error calling token endpoint: {e}")
        return None


def get_valid_access_token(merchant_id):
    """
    Return a valid access token for the given merchant. If the current token
    is expired (or close to expiring), attempt to refresh it using the
    stored refresh token. Persist refreshed tokens back to the DB.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT paystack_access_token, paystack_refresh_token, paystack_token_expires_at FROM merchants WHERE id=?",
        (merchant_id,)
    )
    row = cursor.fetchone()

    if not row:
        conn.close()
        return None

    access_token = row["paystack_access_token"]
    refresh_token = row["paystack_refresh_token"]
    expires_at = row["paystack_token_expires_at"]

    # If token present and not expiring within 30s, return it
    if access_token and expires_at:
        try:
            # SQLite stores datetime as string; parse with fromisoformat if possible
            if isinstance(expires_at, str):
                expires_dt = datetime.fromisoformat(expires_at)
            else:
                expires_dt = expires_at

            if expires_dt and expires_dt > datetime.now() + timedelta(seconds=30):
                conn.close()
                return access_token
        except Exception:
            # Fall through to attempt refresh
            pass

    # Try refresh if we have a refresh token
    if refresh_token:
        resp = _refresh_access_token(refresh_token)
        if not resp:
            conn.close()
            return None

        # Support different response shapes
        access = resp.get("access_token") or resp.get("data", {}).get("access_token")
        refresh = resp.get("refresh_token") or resp.get("data", {}).get("refresh_token")
        expires_in = resp.get("expires_in") or resp.get("data", {}).get("expires_in")

        if access:
            new_expires_at = None
            if expires_in:
                try:
                    new_expires_at = datetime.now() + timedelta(seconds=int(expires_in))
                except Exception:
                    new_expires_at = None

            try:
                cursor.execute(
                    """
                    UPDATE merchants
                    SET paystack_access_token=?, paystack_refresh_token=?, paystack_token_expires_at=?
                    WHERE id=?
                    """,
                    (access, refresh, new_expires_at, merchant_id)
                )
                conn.commit()
            except Exception as e:
                logger.error(f"Failed to persist refreshed token for merchant {merchant_id}: {e}")

            conn.close()
            return access

    conn.close()
    return None
