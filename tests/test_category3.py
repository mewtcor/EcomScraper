import unittest
from pathlib import Path

import psycopg2

from scraper.config import DATABASE_URL


@unittest.skipUnless(DATABASE_URL, 'Configure PostgreSQL before database checks')
class Category3DatabaseTests(unittest.TestCase):
    def test_category3_survives_scrape_merge(self):
        conn = psycopg2.connect(DATABASE_URL)
        try:
            with conn.cursor() as cur:
                cur.execute('SET search_path TO scraper')
                cur.execute("INSERT INTO t_supplier (name) VALUES ('category3 test') RETURNING supplier_id")
                supplier_id = cur.fetchone()[0]
                cur.execute('INSERT INTO t_website (name, supplier_id) VALUES (%s, %s) RETURNING website_id',
                            ['category3 test', supplier_id])
                website_id = cur.fetchone()[0]
                cur.execute('INSERT INTO t_scrape_run (website_id) VALUES (%s) RETURNING run_id', [website_id])
                run_id = cur.fetchone()[0]
                cur.execute('''INSERT INTO t_products_work (name, url, run_id, category3)
                               VALUES ('Test product', 'https://example.com/item', %s, 'Drills')
                               RETURNING product_work_id''', [run_id])
                product_work_id = cur.fetchone()[0]
                cur.execute('''INSERT INTO t_product_variants_work (product_work_id, run_id, product_code)
                               VALUES (%s, %s, 'SKU-1')''', [product_work_id, run_id])
                cur.execute(Path('scraper/merge.sql').read_text(), [run_id])
                cur.execute('SELECT category3 FROM t_products WHERE website_id=%s', [website_id])
                self.assertEqual(cur.fetchone()[0], 'Drills')
        finally:
            conn.rollback()
            conn.close()


if __name__ == '__main__':
    unittest.main()
