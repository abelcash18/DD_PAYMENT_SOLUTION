import os
from dotenv import load_dotenv

# Load .env file into environment
load_dotenv()

# =========================
# FLASK CONFIG
# =========================
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY")

# =========================
# PAYSTACK CONFIG
# =========================
PAYSTACK_SECRET_KEY = os.getenv("PAYSTACK_SECRET_KEY")

# =========================
# EMAIL CONFIG
# =========================
MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
MAIL_PORT = int(os.getenv("MAIL_PORT", 587))
MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "True").lower() == "true"
MAIL_USERNAME = os.getenv("MAIL_USERNAME")
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", MAIL_USERNAME)

# =========================
# BASE URL
# =========================
BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:5000")

# =========================
# PAYSTACK CONNECT / OAUTH
# =========================
PAYSTACK_CONNECT_CLIENT_ID = os.getenv("PAYSTACK_CONNECT_CLIENT_ID")
PAYSTACK_CONNECT_CLIENT_SECRET = os.getenv("PAYSTACK_CONNECT_CLIENT_SECRET")
PAYSTACK_OAUTH_AUTHORIZE_URL = os.getenv("PAYSTACK_OAUTH_AUTHORIZE_URL", "https://paystack.com/connect/authorize")
PAYSTACK_OAUTH_TOKEN_URL = os.getenv("PAYSTACK_OAUTH_TOKEN_URL", "https://api.paystack.co/oauth/token")

# Platform fee percentage (optional): e.g. 1.0 for 1%
PLATFORM_FEE_PERCENT = float(os.getenv("PLATFORM_FEE_PERCENT", "0"))