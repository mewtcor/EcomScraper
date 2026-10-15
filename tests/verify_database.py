"""Independent verification of the seeded 20-book demo after a scrape."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import psycopg2
from psycopg2.extras import RealDictCursor
from scraper.config import DATABASE_URL


with psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor) as conn, conn.cursor() as cur:
    cur.execute('SELECT current_database() AS database, current_user AS database_user')
    identity = dict(cur.fetchone())
    cur.execute("SELECT website_id FROM scraper.t_website WHERE name='Books to Scrape demo'")
    website_id = cur.fetchone()['website_id']
    cur.execute('SELECT run_id,started,finished FROM scraper.t_scrape_run WHERE website_id=%s ORDER BY run_id DESC LIMIT 1', [website_id])
    report = dict(cur.fetchone())
    assert report['finished'], 'Latest run is unfinished'
    cur.execute('SELECT count(*) AS total,count(*) FILTER (WHERE retrieved IS NULL OR failures>0) AS failed '
                'FROM scraper.t_links_work WHERE run_id=%s', [report['run_id']])
    links = dict(cur.fetchone())
    assert links == dict(total=21, failed=0), links
    counts = {}
    for table in ('t_products', 't_product_variants'):
        cur.execute(f'SELECT count(*) AS count FROM scraper.{table} WHERE website_id=%s', [website_id])
        counts[table] = cur.fetchone()['count']
    cur.execute('SELECT count(*) AS count FROM scraper.t_variant_images i JOIN scraper.t_product_variants v ON v.variant_id=i.variant_id WHERE v.website_id=%s', [website_id])
    counts['t_variant_images'] = cur.fetchone()['count']
    assert all(n == 20 for n in counts.values()), counts
    cur.execute('SELECT p.name,v.product_code,v.additional FROM scraper.t_products p '
                'JOIN scraper.t_product_variants v USING(product_id) WHERE p.website_id=%s ORDER BY p.name', [website_id])
    records = cur.fetchall()
    assert all(r['name'] and r['product_code'] and r['additional']['price'].startswith('\u00a3') for r in records)
    cur.execute("SELECT count(*) AS count FROM scraper.t_products WHERE website_id=%s AND (description IS NULL OR description='' OR category1 IS NULL OR category1='')", [website_id])
    assert cur.fetchone()['count'] == 0, 'Missing description or category'
    report.update(identity, links=links, permanent_counts=counts, examples=records[:3])
    output = Path(__file__).resolve().parents[1] / 'artifacts' / 'database-verification.json'
    output.write_text(json.dumps(report, default=str, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, default=str, indent=2, ensure_ascii=True))
