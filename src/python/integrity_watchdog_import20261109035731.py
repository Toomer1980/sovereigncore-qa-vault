import os
import hashlib

def get_file_hash(filepath):
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as f:
        hasher.update(f.read())
    return hasher.hexdigest()

def verify_core_files():
    print("[M.O.N.D.A.Y. Security] Scanning directory integrity...")
    files = [f for f in os.listdir('.') if f.endswith('.py')]
    for file in files:
        h = get_file_hash(file)
        print(f"    -> {file}: SHA256 [{h[:8]}...]")

if __name__ == '__main__':
    verify_core_files()