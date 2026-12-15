import socket
import os

def run_port_audit():
    print("[M.O.N.D.A.Y.] Running real-time socket diagnostic scan...")
    ports = [5000, 443, 80]
    for p in ports:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1.0)
            res = s.connect_ex(('127.0.0.1', p))
            state = "ACTIVE / BOUND (Secure)" if res == 0 else "CLEAR / AVAILABLE"
            print(f"[SOCKET AUDIT] Port {p}: {state}")

if __name__ == "__main__":
    run_port_audit()
