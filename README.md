# DD Payment

Simple Flask payment link app using Paystack.

## Getting started

1. Create a Python virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Create a `.env` file with:
   ```env
   FLASK_SECRET_KEY=your_flask_secret_key
   PAYSTACK_SECRET_KEY=your_paystack_secret_key
   BASE_URL=http://127.0.0.1:5000
   ```
4. Run the app:
   ```powershell
   python app.py
   ```

## Notes

- Use `http://127.0.0.1:5000` locally.
- If you want Paystack webhooks, expose the app with ngrok and set `BASE_URL` to the ngrok URL.
- `payment.db` is the local SQLite database and is ignored by git.

## Ready for GitHub

- `.gitignore` is included
- dependencies are recorded in `requirements.txt`
- keep `.env` out of source control
# DD_PAYMENT_SOLUTION
