# -*- coding: utf-8 -*-
"""
app.py — Mizan Backend API
Flask server for Render.com deployment
Eng. Ahmed Adma — Weighing Systems
"""

import os
import io
import sqlite3
import tempfile
from datetime import datetime
from flask import Flask, jsonify, send_file, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # السماح للـ GitHub Pages تتصل

DB_PATH = os.environ.get("DB_PATH", "mizan.db")


# ─── إنشاء قاعدة البيانات ───────────────────────────────────────────────────
def init_db():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_no    INTEGER UNIQUE,
            truck_num    TEXT,
            trailer_num  TEXT,
            weight_in    TEXT,
            weight_out   TEXT,
            net_weight   TEXT,
            driver_name  TEXT,
            client_name  TEXT,
            cargo        TEXT,
            op_type      TEXT,
            gov          TEXT,
            date         TEXT
        )
    """)
    con.commit()
    con.close()


def get_db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


# ─── Routes ─────────────────────────────────────────────────────────────────

@app.route("/")
def health():
    return jsonify({"status": "ok", "app": "Mizan API", "version": "1.0"})


@app.route("/api/tickets", methods=["GET"])
def get_tickets():
    limit = request.args.get("limit", 50, type=int)
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT ticket_no, truck_num, trailer_num, weight_in, weight_out,
               net_weight, driver_name, client_name, cargo, op_type, gov, date
        FROM tickets ORDER BY ticket_no DESC LIMIT ?
    """, (limit,))
    rows = cur.fetchall()
    con.close()
    keys = ["ticket_no","truck_num","trailer_num","weight_in","weight_out",
            "net_weight","driver_name","client_name","cargo","op_type","gov","date"]
    return jsonify([dict(zip(keys, r)) for r in rows])


@app.route("/api/stats", methods=["GET"])
def get_stats():
    today = datetime.now().strftime("%Y-%m-%d")
    con = get_db()
    cur = con.cursor()

    cur.execute("SELECT COUNT(*) FROM tickets")
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM tickets WHERE date LIKE ?", (f"{today}%",))
    today_count = cur.fetchone()[0]

    cur.execute("""
        SELECT COALESCE(SUM(CAST(net_weight AS REAL)), 0)
        FROM tickets WHERE date LIKE ?
    """, (f"{today}%",))
    net_today = cur.fetchone()[0]

    cur.execute("""
        SELECT net_weight FROM tickets ORDER BY ticket_no DESC LIMIT 1
    """)
    row = cur.fetchone()
    last_net = row[0] if row else "---"

    cur.execute("""
        SELECT op_type, COUNT(*) as cnt FROM tickets GROUP BY op_type
    """)
    op_dist = {r[0]: r[1] for r in cur.fetchall()}

    cur.execute("""
        SELECT gov, COUNT(*) as cnt FROM tickets
        GROUP BY gov ORDER BY cnt DESC LIMIT 5
    """)
    top_govs = [{"gov": r[0], "count": r[1]} for r in cur.fetchall()]

    cur.execute("""
        SELECT SUBSTR(date,1,10) as day,
               COUNT(*) as cnt,
               ROUND(SUM(CAST(net_weight AS REAL)),3) as net
        FROM tickets
        GROUP BY day ORDER BY day DESC LIMIT 7
    """)
    daily = [{"date": r[0], "count": r[1], "net": r[2]} for r in cur.fetchall()]

    con.close()
    return jsonify({
        "total": total,
        "today_count": today_count,
        "net_today": round(net_today, 3),
        "last_net": last_net,
        "op_distribution": op_dist,
        "top_govs": top_govs,
        "daily_last7": daily,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })


@app.route("/api/tickets", methods=["POST"])
def add_ticket():
    """إضافة تذكرة جديدة من البرنامج المحلي"""
    secret = request.headers.get("X-API-Key", "")
    if secret != os.environ.get("API_KEY", "mizan2024"):
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()
    required = ["ticket_no","truck_num","weight_in","weight_out","net_weight","date"]
    if not all(k in data for k in required):
        return jsonify({"error": "Missing fields"}), 400

    con = get_db()
    cur = con.cursor()
    try:
        cur.execute("""
            INSERT INTO tickets
            (ticket_no, truck_num, trailer_num, weight_in, weight_out,
             net_weight, driver_name, client_name, cargo, op_type, gov, date)
            VALUES (:ticket_no,:truck_num,:trailer_num,:weight_in,:weight_out,
                    :net_weight,:driver_name,:client_name,:cargo,:op_type,:gov,:date)
        """, {
            "ticket_no":   data.get("ticket_no"),
            "truck_num":   data.get("truck_num", ""),
            "trailer_num": data.get("trailer_num", ""),
            "weight_in":   data.get("weight_in"),
            "weight_out":  data.get("weight_out"),
            "net_weight":  data.get("net_weight"),
            "driver_name": data.get("driver_name", ""),
            "client_name": data.get("client_name", ""),
            "cargo":       data.get("cargo", ""),
            "op_type":     data.get("op_type", ""),
            "gov":         data.get("gov", ""),
            "date":        data.get("date"),
        })
        con.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "Ticket already exists"}), 409
    finally:
        con.close()
    return jsonify({"success": True, "ticket_no": data["ticket_no"]}), 201


@app.route("/api/tickets/<int:ticket_no>", methods=["DELETE"])
def delete_ticket(ticket_no):
    secret = request.headers.get("X-API-Key", "")
    if secret != os.environ.get("API_KEY", "mizan2024"):
        return jsonify({"error": "Unauthorized"}), 401
    con = get_db()
    cur = con.cursor()
    cur.execute("DELETE FROM tickets WHERE ticket_no = ?", (ticket_no,))
    con.commit()
    con.close()
    return jsonify({"success": True})


@app.route("/api/sync", methods=["POST"])
def sync_tickets():
    """رفع مجموعة تذاكر دفعة واحدة من البرنامج المحلي"""
    secret = request.headers.get("X-API-Key", "")
    if secret != os.environ.get("API_KEY", "mizan2024"):
        return jsonify({"error": "Unauthorized"}), 401

    tickets = request.get_json()
    if not isinstance(tickets, list):
        return jsonify({"error": "Expected a list"}), 400

    con = get_db()
    cur = con.cursor()
    inserted = 0
    skipped = 0
    for t in tickets:
        try:
            cur.execute("""
                INSERT OR IGNORE INTO tickets
                (ticket_no, truck_num, trailer_num, weight_in, weight_out,
                 net_weight, driver_name, client_name, cargo, op_type, gov, date)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                t.get("ticket_no"), t.get("truck_num",""), t.get("trailer_num",""),
                t.get("weight_in"), t.get("weight_out"), t.get("net_weight"),
                t.get("driver_name",""), t.get("client_name",""), t.get("cargo",""),
                t.get("op_type",""), t.get("gov",""), t.get("date"),
            ))
            if cur.rowcount:
                inserted += 1
            else:
                skipped += 1
        except Exception:
            skipped += 1
    con.commit()
    con.close()
    return jsonify({"inserted": inserted, "skipped": skipped})


@app.route("/api/download")
def download_excel():
    """تحميل Excel — يحتاج export_report.py موجود"""
    try:
        from export_report import build_report
        con = get_db()
        cur = con.cursor()
        cur.execute("""
            SELECT ticket_no, truck_num, trailer_num, weight_in, weight_out,
                   net_weight, driver_name, client_name, cargo, op_type, gov, date
            FROM tickets ORDER BY ticket_no
        """)
        rows = cur.fetchall()
        con.close()

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
            tmp_path = tmp.name
        build_report(list(rows), tmp_path)

        fname = f"تقرير_الميزان_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        return send_file(tmp_path, as_attachment=True, download_name=fname,
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except ImportError:
        return jsonify({"error": "export_report not available on server"}), 501


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5050))
    app.run(host="0.0.0.0", port=port)
