#!/usr/bin/env python3
import os, subprocess
from datetime import datetime

MY_PHONE = "27735629585"
SOCK = os.path.expanduser('~/mysql_run/mysql.sock')
os.environ['MYSQL_PWD'] = 'RootStrongPass123!'

def query(sql):
    r = subprocess.run(['mariadb','-u','root','-S',SOCK,'-D','imperial_nexus','-B','-N','-e',sql], capture_output=True, text=True)
    return r.stdout.strip()

def main():
    tenders = query("SELECT tender_number, title, closing_date FROM tender_monitor WHERE is_demo=0 AND status IN ('active','planned') AND closing_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY) ORDER BY closing_date ASC;")
    if not tenders: return
    
    already = set(query("SELECT tender_number FROM tender_alerts_log;").split('\n'))
    new_rows = [r.split('\t') for r in tenders.split('\n') if r.strip() and r.split('\t')[0] not in already]
    if not new_rows: return

    msg = f"🚨 {len(new_rows)} TENDER(S) CLOSING IN 7 DAYS\n\n"
    for num, title, close in new_rows:
        msg += f"📋 {title[:60]}\n   {num[:40]}\n   Closes: {close}\n\n"
    msg += f"Imperial Nexus | {datetime.now().strftime('%Y-%m-%d %H:%M')}"

    wa_script = os.path.expanduser('~/imperial-whatsapp.sh')
    if os.path.exists(wa_script):
        # Pass the message as an argument instead of stdin
        result = subprocess.run([wa_script, 'send', MY_PHONE, msg], capture_output=True, text=True)
        if result.returncode == 0:
            for num, _, _ in new_rows:
                query(f"INSERT IGNORE INTO tender_alerts_log (tender_number, alert_channel) VALUES ('{num}', 'whatsapp');")
            print(f"✅ Sent and logged {len(new_rows)} WhatsApp alerts.")
        else:
            print(f"❌ Failed to send. Return code: {result.returncode}")
            print(f"STDOUT: {result.stdout}")
            print(f"STDERR: {result.stderr}")
    else:
        print("❌ Could not find ~/imperial-whatsapp.sh")

if __name__ == '__main__': main()
