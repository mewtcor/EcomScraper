"""Set up a private, repository-local PostgreSQL server and demo configuration."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / '.local'
BIN = LOCAL / 'pgsql' / 'bin'
DATA = LOCAL / 'pgdata'


def pg(command, *args):
    subprocess.run([str(BIN / (command + '.exe')), *map(str, args)], check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)


def main():
    import psycopg2
    from psycopg2.extras import Json
    LOCAL.mkdir(exist_ok=True)
    if not (BIN / 'initdb.exe').exists():
        archive = LOCAL / 'postgresql.zip'
        if not archive.exists():
            print('Downloading portable PostgreSQL...')
            urllib.request.urlretrieve(
                'https://get.enterprisedb.com/postgresql/postgresql-16.4-1-windows-x64-binaries.zip', archive)
        with zipfile.ZipFile(archive) as source:
            source.extractall(LOCAL, members=[n for n in source.namelist()
                if n.startswith(('pgsql/bin/', 'pgsql/lib/', 'pgsql/share/'))])
    url_file = LOCAL / 'database-url.txt'
    if not DATA.exists():
        password = secrets.token_urlsafe(32)
        password_file = LOCAL / 'init-password.txt'
        password_file.write_text(password)
        try:
            pg('initdb', '-D', DATA, '-U', 'ecomscraper', '--auth=scram-sha-256',
               '--pwfile', password_file, '--encoding=UTF8', '--locale=C')
        finally:
            password_file.unlink(missing_ok=True)
        url_file.write_text(f'postgresql://ecomscraper:{password}@127.0.0.1:55432/ecomscraper')
    if not url_file.exists():
        raise RuntimeError('Local database credentials missing; restore .local/database-url.txt')
    status = subprocess.run([str(BIN / 'pg_ctl.exe'), '-D', str(DATA), 'status'],
                            capture_output=True)
    if status.returncode:
        pg('pg_ctl', '-D', DATA, '-l', LOCAL / 'postgresql.log',
           '-o', '-h 127.0.0.1 -p 55432', '-w', 'start')
    url = url_file.read_text().strip()
    conn = psycopg2.connect(url.rsplit('/', 1)[0] + '/postgres')
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname='ecomscraper'")
            if not cur.fetchone():
                cur.execute('CREATE DATABASE ecomscraper')
    finally:
        conn.close()
    site = json.loads((ROOT / 'configs' / 'books-demo.json').read_text())
    with psycopg2.connect(url) as conn, conn.cursor() as cur:
        cur.execute((ROOT / 'database' / 'schema.sql').read_text())
        cur.execute("SELECT website_id FROM scraper.t_website WHERE name=%s", [site['name']])
        row = cur.fetchone()
        if not row:
            cur.execute('INSERT INTO scraper.t_website (name,next_scrape) VALUES (%s,now()) RETURNING website_id', [site['name']])
            website_id = cur.fetchone()[0]
            cur.execute('INSERT INTO scraper.t_config (website_id,initial_url,config_links,config_products) VALUES (%s,%s,%s,%s)',
                        [website_id, site['initial_url'], Json(site['links']), Json(site['products'])])
        else:
            website_id = row[0]
        cur.execute((ROOT / 'database' / 'ui.sql').read_text())
    print(f'Database ready on localhost:55432; demo website ID: {website_id}')


if __name__ == '__main__':
    main()
