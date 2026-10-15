"""Run the existing dispatcher to completion, then verify permanent records."""
import argparse
import json
import logging
from pathlib import Path
import time

import psycopg2
from psycopg2.extras import RealDictCursor
from scraper import config
from scraper.dispatcher import run_dispatcher
from scraper.http_tools import HttpTools


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--website-id', type=int, required=True)
    parser.add_argument('--max-cycles', type=int, default=100)
    args = parser.parse_args()
    logging.getLogger().setLevel(logging.INFO)
    http = HttpTools()
    with psycopg2.connect(config.DATABASE_URL, cursor_factory=RealDictCursor) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute('SELECT website_id FROM scraper.t_config WHERE website_id=%s', [args.website_id])
            if not cur.fetchone():
                raise RuntimeError('Website configuration does not exist')
            for _ in range(args.max_cycles):
                run_dispatcher(http, args.website_id)
                cur.execute('SELECT failure FROM scraper.t_website WHERE website_id=%s', [args.website_id])
                if cur.fetchone()['failure']:
                    raise RuntimeError('Website failed; inspect scraper.t_website.failure and t_links_work.last_error')
                cur.execute('SELECT * FROM scraper.t_scrape_run WHERE website_id=%s ORDER BY run_id DESC LIMIT 1', [args.website_id])
                run = cur.fetchone()
                if run and run['finished']:
                    break
                time.sleep(1)
            else:
                raise RuntimeError('Cycle limit reached; scrape is unfinished and can be resumed')
            cur.execute('SELECT count(*) AS count FROM scraper.t_links_work WHERE run_id=%s AND (failures>0 OR retrieved IS NULL)', [run['run_id']])
            if cur.fetchone()['count']:
                raise RuntimeError('Run contains failed or unprocessed links')
            cur.execute('SELECT p.name,p.url,v.product_code,v.additional,i.filename AS image_url '
                        'FROM scraper.t_products p JOIN scraper.t_product_variants v USING(product_id) '
                        'LEFT JOIN scraper.t_variant_images i ON i.variant_id=v.variant_id '
                        'WHERE p.website_id=%s ORDER BY p.product_id', [args.website_id])
            products = cur.fetchall()
            if not products:
                raise RuntimeError('No products saved to permanent tables')
            cur.execute('SELECT count(*) AS count FROM scraper.t_links_work WHERE run_id=%s', [run['run_id']])
            report = dict(run_id=run['run_id'], website_id=args.website_id,
                          finished=str(run['finished']), links_processed=cur.fetchone()['count'],
                          stored_rows=len(products), products=products)
            output = Path(__file__).resolve().parent / 'artifacts' / 'scrape-evidence.json'
            output.parent.mkdir(exist_ok=True)
            output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
            print(f"SUCCESS: run {run['run_id']}, {report['links_processed']} links processed, {len(products)} stored product/variant/image rows")
            print(json.dumps(products[:2], indent=2, ensure_ascii=True))


if __name__ == '__main__':
    main()
