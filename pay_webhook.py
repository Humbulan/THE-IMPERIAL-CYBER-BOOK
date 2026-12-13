#!/usr/bin/env python3
import os, subprocess
from flask import Flask, request, jsonify

SOCK = os.path.expanduser('~/mysql_run/mysql.sock')
os.environ['MYSQL_PWD'] = 'RootStrongPass123!'
app = Flask(__name__)

def query(sql):
    r = subprocess.run(['mariadb','-u','root','-S',SOCK,'-D','imperial_nexus','-B','-N','-e',sql], capture_output=True, text=True)
    return r.stdout.strip()

@app.route('/payfast/itn', methods=['POST'])
def payfast_itn():
    data = request.form.to_dict()
    amount = data.get('amount_gross') or data.get('amount', '0')
    item = data.get('item_name', 'Unknown')
    pf_id = data.get('pf_payment_id', '')
    status = data.get('payment_status', 'UNKNOWN')
    
    if status == 'COMPLETE':
        query(f"INSERT INTO payment (amount, is_demo, payment_method, reference, status) VALUES ({float(amount)}, 0, 'payfast', 'PF-{pf_id}', 'COMPLETE');")
        return 'OK', 200
    return 'IGNORED', 200

@app.route('/api/payments', methods=['GET'])
def list_payments():
    rows = query("SELECT id, amount, payment_method, reference, created_at FROM payment WHERE is_demo=0 ORDER BY id DESC LIMIT 20;")
    result = [{'id': r.split('\t')[0], 'amount': r.split('\t')[1], 'method': r.split('\t')[2], 'reference': r.split('\t')[3], 'date': r.split('\t')[4]} for r in rows.split('\n') if r.strip()]
    return jsonify(result)

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8090)
