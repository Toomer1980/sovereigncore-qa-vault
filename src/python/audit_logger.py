import logging
from datetime import datetime

logging.basicConfig(
    filename='system_audit.log',
    level=logging.INFO,
    format='%(asctime)s - [SOVEREIGNCORE] - %(message)s'
)

def log_event(message):
    print(f'[AUDIT] {message}')
    logging.info(message)
