import secrets
from flask_wtf import CSRFProtect

csrf = CSRFProtect()


def init_security(app):
    """Initialize security-related Flask configuration."""
    app.config.setdefault("SESSION_COOKIE_SECURE", True)
    app.config.setdefault("SESSION_COOKIE_HTTPONLY", True)
    app.config.setdefault("SESSION_COOKIE_SAMESITE", "Lax")
    app.config.setdefault("WTF_CSRF_TIME_LIMIT", 3600)
    app.config.setdefault("WTF_CSRF_SECRET_KEY", app.secret_key)

    csrf.init_app(app)


def generate_secure_token(length=32):
    """Generate a cryptographically secure token for password resets and similar workflows."""
    return secrets.token_urlsafe(length)
