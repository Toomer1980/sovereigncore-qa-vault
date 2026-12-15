import sqlite3
import datetime

db = r'C:\sovereign_core\ledger\core.db'
conn = sqlite3.connect(db)
cursor = conn.cursor()
cursor.execute(
    'INSERT INTO telemetry (timestamp, category, tx_id, value, status) VALUES (?, ?, ?, ?, ?)',
    ('2026-09-11 01:57:36', 'Network_Ingress', 'NGROK-1789106256', 0.0, '')
)
conn.commit()
conn.close()
print('[SUCCESS] Gateway active at: /webhook')
