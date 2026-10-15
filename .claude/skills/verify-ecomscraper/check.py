"""Verification helper for ecomscraper. Stdlib only.

  python check.py doctor [--base http://127.0.0.1:8080]
  python check.py data   [--base ...] [--website-id 1] [--out DIR]   # read-only API proof
  python check.py csv    [--base ...] [--website-id 1] [--out DIR]   # CSV export proof

Run with the repo's interpreter: .\\env\\Scripts\\python.exe -I <path>\\check.py ...
Evidence is written to --out (default: artifacts/verification/ in the repo root).
"""
import argparse, csv, http.cookiejar, io, json, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def opener(base):
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    op.open(base + '/', timeout=15).read()  # GET / sets the "user" cookie the API requires
    return op


def get(op, url):
    return op.open(url, timeout=30).read()


def out_dir(a):
    d = Path(a.out) if a.out else ROOT / 'artifacts' / 'verification'
    d.mkdir(parents=True, exist_ok=True)
    return d


def doctor(a):
    op = opener(a.base)
    sites = json.loads(get(op, a.base + '/api/v1/websites/'))['data']
    runs = json.loads(get(op, a.base + '/api/v1/runs/?status=active'))['data']
    print('suppliers:', {k: [w['website_name'] for w in v['websites']] for k, v in sites.items()})
    print('active runs:', len(runs))
    assert 'Books to Scrape' in sites, 'demo supplier missing: run setup_local.py'
    assert not runs, 'a scrape is active; do not start another against the same website'
    print('DOCTOR OK')


def data(a):
    op = opener(a.base)
    rows = json.loads(get(op, f'{a.base}/api/v1/data/{a.website_id}'))['data']
    assert rows, 'no variants stored: run a demo scrape first'
    r = rows[0]
    assert r['name'] and r['product_code'] and r['additional'].get('price'), r
    (out_dir(a) / 'data.json').write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f"DATA OK: {len(rows)} variants; first={r['name']!r} price={r['additional']['price']!r}".encode("ascii", "backslashreplace").decode())


def csv_export(a):
    op = opener(a.base)
    body = get(op, f'{a.base}/api/v1/csv/{a.website_id}/').decode('utf-8-sig')
    (out_dir(a) / 'export.csv').write_text(body, encoding='utf-8')
    rows = list(csv.DictReader(io.StringIO(body)))
    assert rows and rows[0]['productname'], 'empty or malformed CSV'
    print(f'CSV OK: {len(rows)} rows; columns={list(rows[0])[:5]}...')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['doctor', 'data', 'csv'])
    p.add_argument('--base', default='http://127.0.0.1:8080')
    p.add_argument('--website-id', default='1')
    p.add_argument('--out')
    a = p.parse_args()
    try:
        {'doctor': doctor, 'data': data, 'csv': csv_export}[a.cmd](a)
    except AssertionError as e:
        sys.exit(f'FAIL: {e}')
