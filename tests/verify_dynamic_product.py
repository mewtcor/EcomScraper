"""Read-only verification of one dynamic product; never queues a scrape run."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scraper.http_tools import HttpTools
from scraper.products_extractor import start_extract


def main():
    root = Path(__file__).resolve().parents[1]
    cfg = json.loads((root / 'configs/webscraper-pagination.json').read_text())
    url = 'https://webscraper.io/test-sites/product/mercedes-benz-w123-280e-1955-c001'
    tools = HttpTools()
    try:
        html, _, status = tools.get_page_html(url, use_selenium=True, max_get_url_attempts=1)
        assert status == 200
        product = start_extract(url, html, cfg['products'], cfg['website_name'], http_tools=tools)
        records = [dict(product_code=v.product_code, **json.loads(v.additional), images=v.images)
                   for v in product.variants]
        expected = {(transmission, color): str(228511 + surcharge + index * 20)
                    for transmission, surcharge in [('Manual', 0), ('Semi-automatic', 200), ('Automatic', 400)]
                    for index, color in enumerate(['Red', 'Black', 'Silver', 'Blue'])}
        assert len(records) == len(expected) == 12
        assert len({r['product_code'] for r in records}) == 12
        assert {(r['transmission'], r['color']): r['price'] for r in records} == expected
        assert all(r['currency'] == 'USD' and r['images'] for r in records)
        output = root / 'artifacts'
        output.mkdir(exist_ok=True)
        (output / 'dynamic-product-verification.json').write_text(
            json.dumps(dict(url=url, name=product.name, variants=records), indent=2), encoding='utf-8')
        tools.dynamic_scraper.current_webdriver.save_screenshot(str(output / 'dynamic-product.png'))
        print(json.dumps(dict(name=product.name, variants=len(records),
                              prices=[r['price'] for r in records], database_writes=0)))
    finally:
        tools.close()


if __name__ == '__main__':
    main()
