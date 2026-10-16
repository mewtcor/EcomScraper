"""Runtime settings; keep credentials in environment variables."""
import os
from pathlib import Path

_local_url = Path(__file__).resolve().parents[1] / '.local' / 'database-url.txt'
DATABASE_URL = os.environ.get('DATABASE_URL') or (_local_url.read_text().strip() if _local_url.exists() else '')
USER_AGENT = os.environ.get('USER_AGENT', 'ecomscraper/1.0 (local development)')
DEBUG_PAUSE = False
CLEAR_WORK_TABLES = False
try:
    DISPATCHER_RUN_INTERVAL = int(os.environ.get('DISPATCHER_RUN_INTERVAL', '10'))
except ValueError as exc:
    raise ValueError('DISPATCHER_RUN_INTERVAL must be an integer number of seconds') from exc
