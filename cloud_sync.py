# -*- coding: utf-8 -*-
"""
cloud_sync.py
─────────────
يرفع التذاكر على السيرفر السحابي (Render) بعد كل حفظ
أضفه في main.py بعد save_ticket()

الاستخدام:
    from cloud_sync import push_ticket, sync_all

الإعداد:
    - غيّر CLOUD_URL لرابط Render بتاعك
    - غيّر API_KEY لو غيّرته على Render
"""

import threading
import json
import urllib.request
import urllib.error
import sqlite3
import os

# ──────────────────────────────────────────────────────────────
# ⚙️  غيّر الرابط هنا بعد رفع الباكند على Render
CLOUD_URL = "https://YOUR-APP.onrender.com"
API_KEY   = "mizan2024"
# ──────────────────────────────────────────────────────────────


def _headers():
    return {
        "Content-Type": "application/json",
        "X-API-Key": API_KEY,
    }


def push_ticket(ticket_data: dict, silent: bool = True):
    """
    يرفع تذكرة واحدة للسيرفر في thread منفصل (لا يأثر على الأداء)
    ticket_data: نفس الـ dict اللي بتبعته لـ save_ticket
    """
    def _send():
        try:
            body = json.dumps(ticket_data, ensure_ascii=False).encode("utf-8")
            req  = urllib.request.Request(
                CLOUD_URL + "/api/tickets",
                data=body, method="POST", headers=_headers()
            )
            with urllib.request.urlopen(req, timeout=10) as r:
                resp = json.loads(r.read())
                if not silent:
                    print(f"✅ Cloud sync: تذكرة {ticket_data.get('ticket_no')} رُفعت")
        except urllib.error.HTTPError as e:
            if e.code == 409:
                pass  # مسجلة مسبقاً — مش مشكلة
            elif not silent:
                print(f"⚠️ Cloud sync error {e.code}: {e.reason}")
        except Exception as ex:
            if not silent:
                print(f"⚠️ Cloud sync failed: {ex}")

    threading.Thread(target=_send, daemon=True).start()


def sync_all(db_path: str, status_callback=None):
    """
    يرفع كل التذاكر المحلية دفعة واحدة — استخدمه لأول مرة
    أو لما تيجي تزامن بعد انقطاع
    """
    def _run():
        try:
            if status_callback:
                status_callback("⏳ جاري رفع البيانات...")
            con = sqlite3.connect(db_path)
            cur = con.cursor()
            cur.execute("""
                SELECT ticket_no, truck_num, trailer_num, weight_in, weight_out,
                       net_weight, driver_name, client_name, cargo, op_type, gov, date
                FROM tickets ORDER BY ticket_no
            """)
            rows = cur.fetchall()
            con.close()

            keys = ["ticket_no","truck_num","trailer_num","weight_in","weight_out",
                    "net_weight","driver_name","client_name","cargo","op_type","gov","date"]
            tickets = [dict(zip(keys, r)) for r in rows]

            if not tickets:
                if status_callback:
                    status_callback("✅ لا توجد بيانات للرفع")
                return

            body = json.dumps(tickets, ensure_ascii=False).encode("utf-8")
            req  = urllib.request.Request(
                CLOUD_URL + "/api/sync",
                data=body, method="POST", headers=_headers()
            )
            with urllib.request.urlopen(req, timeout=30) as r:
                resp = json.loads(r.read())
                msg  = f"✅ رُفع {resp['inserted']} — تخطى {resp['skipped']}"
                print(msg)
                if status_callback:
                    status_callback(msg)

        except Exception as ex:
            msg = f"❌ فشل الرفع: {ex}"
            print(msg)
            if status_callback:
                status_callback(msg)

    threading.Thread(target=_run, daemon=True).start()
