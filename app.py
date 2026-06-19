from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify,
    flash
)

import uuid
import requests
import hmac
import hashlib
import json
import logging
import sqlite3
from datetime import datetime, timedelta

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from flask_mail import Mail, Message
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from database import get_connection, create_tables, get_setting, set_setting
from services.payment_service import PaymentService
from services.transaction_service import TransactionService
from config import (
    FLASK_SECRET_KEY, 
    PAYSTACK_SECRET_KEY,
    MAIL_SERVER,
    MAIL_PORT,
    MAIL_USE_TLS,
    MAIL_USERNAME,
    MAIL_PASSWORD,
    MAIL_DEFAULT_SENDER,
    BASE_URL
)
from config import (
    PAYSTACK_CONNECT_CLIENT_ID,
    PAYSTACK_CONNECT_CLIENT_SECRET,
    PAYSTACK_OAUTH_AUTHORIZE_URL,
    PAYSTACK_OAUTH_TOKEN_URL,
    PLATFORM_FEE_PERCENT
)
from security import init_security
from auth import verify_login, login_required
from forms import (
    SignupForm,
    LoginForm,
    CreateLinkForm,
    PaymentForm,
    ForgotPasswordForm,
    ResetPasswordForm,
    AdminFeeForm
)

from security import generate_secure_token

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = FLASK_SECRET_KEY

# Initialize security
init_security(app)

# Initialize Flask-Limiter
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

# Configure Flask-Mail
app.config['MAIL_SERVER'] = MAIL_SERVER
app.config['MAIL_PORT'] = MAIL_PORT
app.config['MAIL_USE_TLS'] = MAIL_USE_TLS
app.config['MAIL_USERNAME'] = MAIL_USERNAME
app.config['MAIL_PASSWORD'] = MAIL_PASSWORD
app.config['MAIL_DEFAULT_SENDER'] = MAIL_DEFAULT_SENDER

mail = Mail(app)

create_tables()

payment_service = PaymentService()
transaction_service = TransactionService()


# =========================
# WEBHOOK SECURITY
# =========================
def verify_webhook_signature(payload, signature):
    """
    Verify Paystack webhook signature using HMAC-SHA512.
    Returns True if signature is valid, False otherwise.
    """
    try:
        # Compute expected signature
        h = hmac.new(
            PAYSTACK_SECRET_KEY.encode('utf-8'),
            payload,
            hashlib.sha512
        )
        expected_signature = h.hexdigest()
        
        # Compare signatures (constant-time comparison)
        return hmac.compare_digest(signature, expected_signature)
    except Exception as e:
        logger.error(f"Signature verification error: {str(e)}")
        return False


# =========================
# HOME
# =========================
@app.route("/")
def home():
    return render_template("home.html")


# =========================
# SIGNUP
# =========================
@app.route("/signup", methods=["GET", "POST"])
def signup():

    # If already logged in, redirect to dashboard
    if session.get("merchant_id"):
        return redirect("/dashboard")

    form = SignupForm()
    if form.validate_on_submit():
        business_name = form.business_name.data
        email = form.email.data
        password = form.password.data

        hashed_password = generate_password_hash(password)

        merchant_id = str(uuid.uuid4())

        conn = get_connection()
        cursor = conn.cursor()

        # Check if email already exists
        cursor.execute("SELECT id FROM merchants WHERE email=?", (email,))
        existing_merchant = cursor.fetchone()

        if existing_merchant:
            conn.close()
            flash("Email already registered. Please login instead.", "error")
            return redirect(url_for("login"))

        try:
            cursor.execute("""
            INSERT INTO merchants (id, business_name, email, password)
            VALUES (?, ?, ?, ?)
            """, (merchant_id, business_name, email, hashed_password))

            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            flash("An error occurred during signup. Please try again.", "error")
            return redirect(url_for("signup"))
        finally:
            conn.close()

        session["is_new_user"] = True
        flash("Account created successfully! Please login.", "success")
        return redirect("/login")

    return render_template("signup.html", form=form)


# =========================
# LOGIN
# =========================
@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM merchants WHERE email=?
        """, (email,))

        merchant = cursor.fetchone()
        conn.close()

        if not merchant:
            flash("Invalid email or password.", "error")
            return redirect(url_for("login"))

        if not check_password_hash(merchant["password"], password):
            flash("Invalid email or password.", "error")
            return redirect(url_for("login"))

        session["merchant_id"] = merchant["id"]
        session["business_name"] = merchant["business_name"]

        is_new_user = session.pop("is_new_user", False)
        if is_new_user:
            session["welcome_message"] = f"Welcome {merchant['business_name']}! Thanks for joining DD Payment."
        else:
            session["welcome_message"] = f"Welcome back, {merchant['business_name']}!"

        return redirect("/welcome")

    goodbye_message = session.pop("goodbye_message", None)
    return render_template("login.html", form=form, goodbye_message=goodbye_message)


# =========================
# WELCOME
# =========================
@app.route("/welcome")
def welcome():
    if "merchant_id" not in session:
        return redirect("/login")

    welcome_message = session.pop("welcome_message", None)

    if not welcome_message:
        return redirect("/dashboard")

    return render_template("welcome.html", welcome_message=welcome_message)


# =========================
# LOGOUT
# =========================
@app.route("/logout")
def logout():
    if "merchant_id" not in session:
        return redirect("/login")

    name = session.get("business_name")
    return render_template("goodbye.html", goodbye_message=f"Bye {name}! See you again.")


@app.route("/confirm-logout", methods=["POST"])
def confirm_logout():
    session.clear()
    return redirect("/login")


# =========================
# PAYSTACK CONNECT (OAUTH) ROUTES
# =========================
@app.route("/connect-paystack")
def connect_paystack():
    if "merchant_id" not in session:
        return redirect("/login")

    if not PAYSTACK_CONNECT_CLIENT_ID or not PAYSTACK_CONNECT_CLIENT_SECRET:
        flash("Paystack Connect is not configured on this platform.", "error")
        return redirect(url_for("dashboard"))

    state = generate_secure_token()
    session["paystack_oauth_state"] = state

    redirect_uri = f"{BASE_URL}/connect/callback"
    authorize_url = f"{PAYSTACK_OAUTH_AUTHORIZE_URL}?client_id={PAYSTACK_CONNECT_CLIENT_ID}&redirect_uri={redirect_uri}&state={state}"

    return redirect(authorize_url)


@app.route("/connect/callback")
def connect_callback():
    code = request.args.get("code")
    state = request.args.get("state")

    expected = session.pop("paystack_oauth_state", None)
    if not expected or state != expected:
        flash("Invalid or missing OAuth state. Please try again.", "error")
        return redirect(url_for("dashboard"))

    if not code:
        flash("Missing authorization code from Paystack.", "error")
        return redirect(url_for("dashboard"))

    try:
        payload = {
            "client_id": PAYSTACK_CONNECT_CLIENT_ID,
            "client_secret": PAYSTACK_CONNECT_CLIENT_SECRET,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": f"{BASE_URL}/connect/callback"
        }

        res = requests.post(PAYSTACK_OAUTH_TOKEN_URL, data=payload, timeout=10)
        res_json = res.json()

        # Try common shapes for token response
        access_token = res_json.get("access_token") or res_json.get("data", {}).get("access_token")
        refresh_token = res_json.get("refresh_token") or res_json.get("data", {}).get("refresh_token")
        expires_in = res_json.get("expires_in") or res_json.get("data", {}).get("expires_in")

        data = res_json.get("data") or {}
        account_id = data.get("resource_owner") or data.get("resource_owner_id") or data.get("merchant_id") or data.get("id")

        if not access_token or not account_id:
            logger.error(f"Unexpected token response: {res_json}")
            flash("Failed to link Paystack account. Please try again.", "error")
            return redirect(url_for("dashboard"))

        expires_at = None
        if expires_in:
            try:
                expires_at = datetime.now() + timedelta(seconds=int(expires_in))
            except Exception:
                expires_at = None

        # Persist to merchant
        merchant_id = session.get("merchant_id")
        if not merchant_id:
            flash("You must be logged in to link an account.", "error")
            return redirect(url_for("login"))

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        UPDATE merchants
        SET paystack_account_id=?, paystack_access_token=?, paystack_refresh_token=?, paystack_token_expires_at=?
        WHERE id=?
        """, (account_id, access_token, refresh_token, expires_at, merchant_id))

        conn.commit()
        conn.close()

        flash("Paystack account connected successfully!", "success")
        return redirect(url_for("dashboard"))

    except Exception as e:
        logger.error(f"Error exchanging OAuth code: {str(e)}")
        flash("Failed to complete Paystack connection.", "error")
        return redirect(url_for("dashboard"))


@app.route("/disconnect-paystack", methods=["POST"])
def disconnect_paystack():
    if "merchant_id" not in session:
        return redirect("/login")

    merchant_id = session["merchant_id"]
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE merchants
    SET paystack_account_id=NULL, paystack_access_token=NULL, paystack_refresh_token=NULL, paystack_token_expires_at=NULL
    WHERE id=?
    """, (merchant_id,))

    conn.commit()
    conn.close()

    flash("Disconnected Paystack account.", "info")
    return redirect(url_for("dashboard"))


# =========================
# ADMIN
# =========================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if verify_login(username, password):
            session["admin"] = True
            flash("Admin login successful.", "success")
            return redirect(url_for("admin_settings"))

        flash("Invalid admin credentials.", "error")

    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    flash("Admin logged out.", "info")
    return redirect(url_for("admin_login"))


@app.route("/admin/settings", methods=["GET", "POST"])
@login_required
def admin_settings():
    current_fee = get_setting("platform_fee_percent")
    if current_fee is None:
        current_fee = PLATFORM_FEE_PERCENT

    try:
        current_fee = float(current_fee)
    except Exception:
        current_fee = PLATFORM_FEE_PERCENT

    form = AdminFeeForm(platform_fee_percent=current_fee)

    if form.validate_on_submit():
        fee_value = float(form.platform_fee_percent.data)
        set_setting("platform_fee_percent", fee_value)
        flash(f"Platform fee updated to {fee_value}%.", "success")
        return redirect(url_for("admin_settings"))

    # Monitoring data
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, business_name, email, paystack_account_id FROM merchants ORDER BY created_at DESC")
    merchants = cursor.fetchall()
    cursor.execute("SELECT id, merchant_id, payment_link_id, customer_email, amount, reference, status, created_at FROM transactions ORDER BY created_at DESC LIMIT 20")
    transactions = cursor.fetchall()
    conn.close()

    return render_template(
        "admin_settings.html",
        form=form,
        current_fee=current_fee,
        merchants=merchants,
        transactions=transactions
    )


# =========================
# FORGOT PASSWORD
# =========================
@app.route("/forgot-password", methods=["GET", "POST"])
@limiter.limit("3 per hour", methods=["POST"])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT id, business_name FROM merchants WHERE email=?", (email,))
        merchant = cursor.fetchone()

        if merchant:
            # Generate secure token
            from security import generate_secure_token
            token = generate_secure_token()
            expires_at = datetime.now() + timedelta(hours=1)  # Token expires in 1 hour

            cursor.execute("""
            INSERT INTO password_reset_tokens (id, merchant_id, token, expires_at)
            VALUES (?, ?, ?, ?)
            """, (str(uuid.uuid4()), merchant["id"], token, expires_at))

            conn.commit()

            # Send reset email
            reset_url = f"{BASE_URL}/reset-password/{token}"
            msg = Message("Password Reset Request",
                         recipients=[email])
            msg.body = f"Hello {merchant['business_name']},\n\nYou requested a password reset. Click the link below to reset your password:\n\n{reset_url}\n\nThis link will expire in 1 hour.\n\nIf you didn't request this, please ignore this email."
            try:
                mail.send(msg)
            except Exception as e:
                logger.error(f"Failed to send reset email: {str(e)}")

        conn.close()

        flash("If an account with that email exists, a password reset link has been sent.", "info")
        return redirect(url_for("login"))

    return render_template("forgot_password.html", form=form)


# =========================
# RESET PASSWORD
# =========================
@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT merchant_id FROM password_reset_tokens 
    WHERE token=? AND expires_at > datetime('now')
    """, (token,))

    reset_token = cursor.fetchone()
    conn.close()

    if not reset_token:
        flash("Invalid or expired reset token.", "error")
        return redirect(url_for("forgot_password"))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        password = form.password.data

        hashed_password = generate_password_hash(password)

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("UPDATE merchants SET password=? WHERE id=?",
                      (hashed_password, reset_token["merchant_id"]))

        # Delete the used token
        cursor.execute("DELETE FROM password_reset_tokens WHERE token=?", (token,))

        conn.commit()
        conn.close()

        flash("Password reset successfully! Please login with your new password.", "success")
        return redirect("/login")

    return render_template("reset_password.html", form=form, token=token)


# =========================
# DASHBOARD
# =========================
@app.route("/dashboard")
def dashboard():

    if "merchant_id" not in session:
        return redirect("/login")

    merchant_id = session["merchant_id"]

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM payment_links
    WHERE merchant_id=?
    ORDER BY created_at DESC
    """, (merchant_id,))
    links = cursor.fetchall()

    cursor.execute("""
    SELECT * FROM transactions
    WHERE merchant_id=?
    ORDER BY created_at DESC
    """, (merchant_id,))
    transactions = cursor.fetchall()

    cursor.execute("""
    SELECT SUM(amount) as revenue
    FROM transactions
    WHERE merchant_id=? AND status='success'
    """, (merchant_id,))

    revenue = cursor.fetchone()["revenue"] or 0
    welcome_message = session.pop("welcome_message", None)

    # Fetch merchant connection status
    cursor.execute("SELECT paystack_account_id FROM merchants WHERE id=?", (merchant_id,))
    merchant_row = cursor.fetchone()
    connected_account_id = merchant_row["paystack_account_id"] if merchant_row else None

    conn.close()

    return render_template(
        "dashboard.html",
        links=links,
        transactions=transactions,
        revenue=revenue,
        welcome_message=welcome_message,
        connected_account_id=connected_account_id
    )


# =========================
# CREATE PAYMENT LINK
# =========================
@app.route("/create-link", methods=["GET", "POST"])
def create_link():

    if "merchant_id" not in session:
        return redirect("/login")

    form = CreateLinkForm()
    if form.validate_on_submit():
        merchant_id = session["merchant_id"]

        title = form.title.data
        description = form.description.data
        amount = form.amount.data

        # Convert to kobo and validate
        amount_kobo = int(amount * 100)
        if amount_kobo <= 0:
            flash("Amount must be greater than 0.", "error")
            return redirect(url_for("create_link"))

        if amount_kobo > 10000000:  # Max 100,000 Naira
            flash("Amount cannot exceed ₦100,000.", "error")
            return redirect(url_for("create_link"))

        slug = str(uuid.uuid4())[:8]
        link_id = str(uuid.uuid4())

        conn = get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
            INSERT INTO payment_links
            (id, merchant_id, title, description, amount, slug)
            VALUES (?, ?, ?, ?, ?, ?)
            """, (link_id, merchant_id, title, description, amount_kobo, slug))

            conn.commit()
            flash("Payment link created successfully!", "success")
        except Exception as e:
            conn.rollback()
            flash("Error creating payment link. Please try again.", "error")
            logger.error(f"Error creating payment link: {str(e)}")
        finally:
            conn.close()

        return redirect("/dashboard")

    return render_template("create_link.html", form=form)


# =========================
# PAYMENT PAGE
# =========================
@app.route("/pay/<slug>", methods=["GET", "POST"])
def pay_page(slug):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM payment_links WHERE slug=?
    """, (slug,))

    payment_link = cursor.fetchone()

    if not payment_link:
        conn.close()
        flash("Payment link not found.", "error")
        return redirect(url_for("home"))

    form = PaymentForm()
    if form.validate_on_submit():
        email = form.email.data
        # Get a valid access token for the connected merchant (refresh if needed)
        from services.paystack_oauth import get_valid_access_token
        connected_token = get_valid_access_token(payment_link["merchant_id"])

        response = payment_service.initialize_payment(
            email,
            payment_link["amount"],
            metadata={
                "merchant_id": payment_link["merchant_id"],
                "link_id": payment_link["id"]
            },
            connected_token=connected_token
        )

        if not response["status"]:
            flash(response["message"], "error")
            conn.close()
            return redirect(url_for("pay_page", slug=slug))

        reference = response["reference"]

        try:
            transaction_service.create_transaction(
                payment_link["merchant_id"],
                payment_link["id"],
                email,
                payment_link["amount"],
                reference
            )
        except Exception as e:
            conn.close()
            logger.error(f"Failed to create transaction for {reference}: {str(e)}")
            flash("Unable to create payment record. Please try again.", "error")
            return redirect(url_for("pay_page", slug=slug))

        conn.close()

        return redirect(response["authorization_url"])

    conn.close()

    return render_template("payment_page.html", payment_link=payment_link, form=form)


# =========================
# WEBHOOK (SECURE)
# =========================
@app.route("/webhook", methods=["POST"])
def webhook():
    """
    Paystack webhook endpoint.
    - Verifies webhook signature
    - Processes payment status updates (idempotent)
    - Updates transactions and merchant wallet
    """
    # Get the raw request body for signature verification and parse JSON early
    payload = request.get_data()
    signature = request.headers.get("x-paystack-signature", "")

    try:
        data = request.get_json()
    except Exception as e:
        logger.error(f"Failed to parse webhook JSON: {str(e)}")
        return jsonify({"status": "error", "message": "Invalid JSON"}), 400

    # Extract event and transaction reference
    event = data.get("event")
    transaction_data = data.get("data", {})
    reference = transaction_data.get("reference")

    logger.info(f"Webhook received - Event: {event}, Reference: {reference}")

    # Only process charge.success and charge.failed events
    if event not in ["charge.success", "charge.failed"]:
        logger.info(f"Ignoring event: {event}")
        return jsonify({"status": "ok"}), 200

    if not reference:
        logger.error("No reference in webhook data")
        return jsonify({"status": "error", "message": "Missing reference"}), 400

    # First, try standard signature verification
    if verify_webhook_signature(payload, signature):
        # signature valid — proceed with normal processing below
        signature_valid = True
    else:
        signature_valid = False
        logger.warning(f"Invalid webhook signature: {signature}")

    # Local DB shield: ensure the reference exists before doing network calls
    tx = transaction_service.get_transaction(reference)
    if not tx:
        # If we don't have a record of this reference, silently ignore
        logger.info(f"Webhook for unknown reference {reference} — dropping")
        return jsonify({"status": "ok"}), 200

    # If signature invalid, attempt fallback verification using connected merchant token
    if not signature_valid:
        # Optional IP whitelist check
        trusted_ips = {"52.31.139.75", "52.49.173.169", "52.214.14.220"}
        remote = request.headers.get("X-Forwarded-For", request.remote_addr) or ""
        remote_ip = remote.split(",")[0].strip()

        if remote_ip not in trusted_ips:
            logger.warning(f"Webhook signature failed and remote IP {remote_ip} not in Paystack whitelist — rejecting")
            return jsonify({"status": "error", "message": "Invalid signature"}), 401

        # Get a valid connected token for merchant (refresh if needed)
        from services.paystack_oauth import get_valid_access_token

        connected_token = get_valid_access_token(tx["merchant_id"]) if tx and tx.get("merchant_id") else None

        if not connected_token:
            logger.error(f"Signature failed and no connected token available for merchant {tx.get('merchant_id')}")
            return jsonify({"status": "error", "message": "Invalid signature"}), 401

        # Call Paystack verify using connected token
        verification = payment_service.verify_payment(reference, connected_token=connected_token)

        if not verification.get("status"):
            logger.error(f"Fallback verification failed for {reference}: {verification.get('message')}")
            return jsonify({"status": "error", "message": "Verification failed"}), 401

        payment_data = verification.get("data") or {}
        payment_status = payment_data.get("status")

        # If fallback verification succeeds, process like a signed webhook, but log a warning
        logger.warning(f"Webhook signature failed, but fallback verification succeeded for reference: {reference}")

        try:
            # Only update if pending
            if tx["status"] == "pending":
                if payment_status == "success":
                    transaction_service.update_status(reference, "success")

                    # credit merchant wallet
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                    UPDATE merchants
                    SET wallet_balance = wallet_balance + ?
                    WHERE id=?
                    """, (tx["amount"], tx["merchant_id"]))
                    conn.commit()
                    conn.close()
                    logger.info(f"Fallback processed success for {reference}")
                else:
                    transaction_service.update_status(reference, "failed")
                    logger.info(f"Fallback processed failure for {reference}")

        except Exception as e:
            logger.error(f"Error processing fallback for {reference}: {e}")
            return jsonify({"status": "error", "message": str(e)}), 500

        return jsonify({"status": "ok"}), 200

    # If signature was valid, proceed with normal processing using the parsed event
    try:
        # Idempotent update: only update if pending
        if tx["status"] != "pending":
            logger.info(f"Transaction {reference} already processed as {tx['status']}, skipping")
            return jsonify({"status": "ok"}), 200

        if event == "charge.success":
            transaction_service.update_status(reference, "success")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
            UPDATE merchants
            SET wallet_balance = wallet_balance + ?
            WHERE id=?
            """, (tx["amount"], tx["merchant_id"]))
            conn.commit()
            conn.close()
            logger.info(f"Webhook marked {reference} success and credited merchant {tx['merchant_id']}")

        elif event == "charge.failed":
            transaction_service.update_status(reference, "failed")
            logger.info(f"Webhook marked {reference} failed")

    except Exception as e:
        logger.error(f"Error processing webhook for {reference}: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

    return jsonify({"status": "ok"}), 200


# =========================
# CALLBACK (REDIRECT - for manual verification)
# =========================
@app.route("/callback")
def callback():
    """
    Redirect endpoint after payment (for UX).
    Uses server-side verification, not webhook.
    """

    reference = request.args.get("reference")

    if not reference:
        return "No reference provided", 400

    verification = payment_service.verify_payment(reference)

    if not verification["status"]:
        logger.error(f"Payment verification failed for {reference}")
        return "Payment verification failed", 400

    payment_data = verification["data"]
    payment_status = payment_data.get("status")

    logger.info(f"Callback verification passed for {reference} with status {payment_status}")

    if payment_status == "success":
        update_result = transaction_service.update_status(reference, "success")

        if update_result:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
            UPDATE merchants
            SET wallet_balance = wallet_balance + ?
            WHERE id=?
            """, (update_result["amount"], update_result["merchant_id"]))

            conn.commit()
            conn.close()
            logger.info(f"Callback updated transaction {reference} to success and credited merchant {update_result['merchant_id']}")
        else:
            logger.warning(f"Callback update skipped for {reference} because transaction was already processed or not found")

    return redirect(url_for("receipt", reference=reference))


# =========================
# RECEIPT
# =========================
@app.route("/receipt/<reference>")
def receipt(reference):
    transaction = transaction_service.get_transaction(reference)

    if not transaction:
        return render_template("error.html", error_code=404, error_message="Transaction not found."), 404

    return render_template("receipt.html", transaction=transaction)


# =========================
# ERROR HANDLERS
# =========================
@app.errorhandler(404)
def page_not_found(e):
    return render_template("error.html", error_code=404, error_message="Page not found."), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template("error.html", error_code=500, error_message="Internal server error."), 500


# =========================
# RUN APP
# =========================
if __name__ == "__main__":
    app.run(debug=True, port=5000)