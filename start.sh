#!/bin/bash
# Initialize DB if not exists
python3 -c "
import os, sqlite3
db = os.environ.get('DB_PATH', 'mizan.db')
os.makedirs(os.path.dirname(db), exist_ok=True) if os.path.dirname(db) else None
con = sqlite3.connect(db)
con.execute('''CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_no INTEGER UNIQUE, truck_num TEXT, trailer_num TEXT,
    weight_in TEXT, weight_out TEXT, net_weight TEXT,
    driver_name TEXT, client_name TEXT, cargo TEXT,
    op_type TEXT, gov TEXT, date TEXT
)''')
con.commit(); con.close()
print('DB ready:', db)
"
exec gunicorn app:app --bind 0.0.0.0:$PORT --workers 2
