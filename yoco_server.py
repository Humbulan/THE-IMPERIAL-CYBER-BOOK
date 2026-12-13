#!/usr/bin/env python3
import os, subprocess, requests
from flask import Flask, request, redirect, jsonify

# --- YOCO KEYS ---
# We are using your test key for now. Replace with sk_live_... to accept real money!
YOCO_SECRET_KEY = "sk_test_230fd9b92zKoqgq532d46b78f8f3"

SOCK = os.path.expanduser('~/mysql_run/mysql.sock')
os.environ['MYSQL_PWD'] = 'RootStrongPass123!'
app = Flask(__name__)

def query(sql):
    r = subprocess.run(['mariadb','-u','root','-S',SOCK,'-D','imperial_nexus','-B','-N','-e',sql], capture_output=True, text=True)
    return r.stdout.strip()

@app.route('/pay/<plan>')
def create_checkout(plan):
    amounts = {"starter": 299, "pro": 999, "enterprise": 4999}
    amount = amounts.get(plan.lower())
    if not amount: return "Invalid plan", 400

    headers = {
        "Authorization": f"Bearer {YOCO_SECRET_KEY}",
        "Content-Type": "application/json"
    }
    # Yoco checkout API (converts to cents)
    payload = {
        "amount": amount * 100,
        "currency": "ZAR",
        "successUrl": "https://humbu.dpdns.org/pay.html?status=success",
        "cancelUrl": "https://humbu.dpdns.org/pay.html?status=cancel",
        "metadata": {"plan": plan}
    }
    
    resp = requests.post("https://payments.yoco.com/api/checkouts", json=payload, headers=headers)
    if resp.status_code in (200, 201):
        return redirect(resp.json().get("redirectUrl"))
    else:
        return f"Yoco API Error: {resp.text}", 500

@app.route('/yoco-webhook', methods=['POST'])
def yoco_webhook():
    data = request.json
    if data.get('type') == 'payment.succeeded':
        amount_cents = data['payload']['amount']
        amount_rands = amount_cents / 100
        ref = data['payload']['id']
        # Insert into your existing payment table
        query(f"INSERT INTO payment (amount, is_demo, payment_method, reference, status) VALUES ({amount_rands}, 0, 'yoco', 'YOC-{ref}', 'COMPLETE');")
        return 'OK', 200
    return 'IGNORED', 200

if __name__ == '__main__':
    print("💳 Yoco Server running on http://127.0.0.1:8091")
    app.run(host='127.0.0.1', port=8091)
