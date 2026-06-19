# Security Hardening Roadmap

This file documents the next security improvements for the payment application.

## Priority fixes

- Enable CSRF protection for all form POST routes.
- Set secure session cookie options in Flask:
  - `SESSION_COOKIE_SECURE = True`
  - `SESSION_COOKIE_HTTPONLY = True`
  - `SESSION_COOKIE_SAMESITE = "Lax"`
- Add rate limiting for authentication and password reset endpoints.
- Use cryptographically secure password reset tokens.
- Validate payment link amounts and reject invalid values.
- Enforce HTTPS for callback and webhook URLs.

## Files added

- `security.py` — security helper functions and CSRF initialization.
- `forms.py` — WTForms-based form definitions for signup, login, payment link creation, checkout, and password reset.

## Recommended next steps

1. Update `app.py` to use `security.init_security(app)`.
2. Refactor templates to render WTForms fields and include `{{ form.hidden_tag() }}`.
3. Add rate limiting using `Flask-Limiter`.
4. Add explicit validation for `amount` in `create_link`.
5. Keep secrets out of source control and use environment variables for production.
