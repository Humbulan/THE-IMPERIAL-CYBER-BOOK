#!/usr/bin/env python3
import os, subprocess, requests
from flask import Flask, request, redirect

YOCO_SECRET_KEY = "sk_test_230fd9b92zKoqgq532d46b78f8f3"
SOCK = os.path.expanduser('~/mysql_run/mysql.sock')
os.environ['MYSQL_PWD'] = 'RootStrongPass123!'
app = Flask(__name__)

def query(sql):
    r = subprocess.run(['mariadb','-u','root','-S',SOCK,'-D','imperial_nexus','-B','-N','-e',sql], capture_output=True, text=True)
    return r.stdout.strip() + r.stderr.strip()

@app.route('/pay/<plan>')
def create_checkout(plan):
    amounts = {"starter": 299, "pro": 999, "enterprise": 4999}
    amount = amounts.get(plan.lower())
    if not amount: return "Invalid plan", 400
    headers = {"Authorization": f"Bearer {YOCO_SECRET_KEY}", "Content-Type": "application/json"}
    payload = {
        "amount": amount * 100,
        "currency": "ZAR",
        "successUrl": "https://humbuskim.dpdns.org/pay.html?status=success",
        "cancelUrl": "https://humbuskim.dpdns.org/pay.html?status=cancel",
        "metadata": {"plan": plan}
    }
    resp = requests.post("https://payments.yoco.com/api/checkouts", json=payload, headers=headers)
    if resp.status_code in (200, 201):
        return redirect(resp.json().get("redirectUrl"))
    else:
        print(f"YOCO API ERROR: {resp.text}")
        return f"Yoco API Error: {resp.text}", 500

@app.route('/yoco-webhook', methods=['POST'])
def yoco_webhook():
    data = request.json
    print(f"WEBHOOK RECEIVED: {data}")
    if data.get('type') == 'payment.succeeded':
        amount_rands = data['payload']['amount'] / 100
        ref = data['payload']['id']
        sql = f"INSERT INTO payment (amount, is_demo, payment_method, reference, status) VALUES ({amount_rands}, 0, 'yoco', 'YOC-{ref}', 'COMPLETE');"
        res = query(sql)
        print(f"DB INSERT RESULT: {res}")
        return 'OK', 200
    return 'IGNORED', 200

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8125)
