"""Run blocking PostgreSQL queries off Tornado's event loop."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import psycopg2
from psycopg2.extras import RealDictCursor
from tornado.ioloop import IOLoop


class QueryResult:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        rows, self.rows = self.rows, []
        return rows

    def fetchone(self):
        return self.rows.pop(0) if self.rows else None


class Database:
    def __init__(self, dsn):
        self.dsn = dsn
        self.executor = ThreadPoolExecutor(max_workers=1)

    def _execute(self, sql, params):
        with closing(psycopg2.connect(self.dsn, options='-c search_path=scraper',
                                     cursor_factory=RealDictCursor)) as conn:
            with conn, conn.cursor() as cursor:
                cursor.execute(sql, params)
                return QueryResult(cursor.fetchall() if cursor.description else [])

    def execute(self, sql, params=None):
        return IOLoop.current().run_in_executor(self.executor, self._execute, sql, params)

    def connect(self):
        return self.execute('SELECT 1')

    def close(self):
        self.executor.shutdown(wait=False)
