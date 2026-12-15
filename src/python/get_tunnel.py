import httpx
import sqlite3
import time
from pathlib import Path

try:
    response = httpx.get("http://127.0.0.1:4040/api/tunnels", timeout=5.0)
    data = response.json()
    tunnels = data.get("tunnels", [])
    if tunnels:
        public_url = tunnels[0]["public_url"] + "/webhook"
        db_file = Path(r"C:\sovereign_core\ledger\core.db")
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO telemetry (timestamp, category, tx_id, value, status) VALUES (datetime('now'), ?, ?, ?, ?)",
            ("Network_Ingress", f"NGROK-{int(time.time())}", 0.0, public_url)
        )
        conn.commit()
        conn.close()
        print(f"[SUCCESS] Active Webhook Endpoint: {public_url}")
    else:
        print("[ERROR] No active tunnels found via API.")
except Exception as e:
    print(f"[ERROR] Connection failed: {e}")
