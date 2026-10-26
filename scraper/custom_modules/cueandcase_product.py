import collections
import json
from urllib.parse import urljoin, urlsplit, urlunsplit, urlencode

from scraper.products_extractor import ProductsExtractor


class CueAndCaseProductExtractor(ProductsExtractor):
    def create_product_object(self):
        product = super().create_product_object()
        payload = self.tree.xpath('//script[@id="elevar-product-view"]/text()')
        items = json.loads(payload[0]).get('items', []) if payload else []
        if not items or not items[0].get('category'):
            raise ValueError(f'Missing product category: {self.url}')
        category = items[0]['category']
        product.category1 = 'Cue Cases' if category == 'Cue Cases' else 'Cues'
        product.category2 = category
        product.category3 = items[0].get('brand', '')
        return product

    def create_variant_images(self, link):
        # shortcut: gallery media have no reliable variant mapping, split per variant if the site exposes one.
        sources = self.tree.xpath('//ul[starts-with(@id, "Slider-Gallery-")]/li[contains(concat(" ", normalize-space(@class), " "), " product__media-item ")]//div[contains(concat(" ", normalize-space(@class), " "), " product__media ")]//img/@src')
        return list(dict.fromkeys(urljoin(link, src) for src in sources if src))

    def create_variant_objects(self):
        payload = self.tree.xpath('//variant-selects//script[@type="application/json"]/text()')
        if not payload:
            payload = self.tree.xpath('//script[@id="product__variant-picker-single"]/text()')
        if not payload:
            raise ValueError(f'Missing variant data: {self.url}')
        variants = json.loads(payload[0])
        if isinstance(variants, dict):
            variants = [variants]
        if not isinstance(variants, list):
            raise ValueError(f'Invalid variant data: {self.url}')

        fields = 'option_type, product_code, additional, url, images, name'
        images = self.create_variant_images(self.url)
        if not images:
            raise ValueError(f'Missing product images: {self.url}')
        result = []
        for item in variants:
            if not isinstance(item, dict) or not item.get('id') or not item.get('sku'):
                raise ValueError(f'Invalid variant: {self.url}')
            variant = collections.namedtuple('variants', fields)
            variant.option_type = 'S'
            variant.product_code = str(item['sku']).strip()
            if not variant.product_code:
                raise ValueError(f'Empty variant SKU: {self.url}')
            additional = {'price': f"{item['price'] / 100:.2f}", 'available': bool(item.get('available'))}
            if item.get('compare_at_price') is not None:
                additional['compare_at_price'] = f"{item['compare_at_price'] / 100:.2f}"
            variant.additional = json.dumps(additional)
            parts = urlsplit(self.url)
            variant.url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode({'variant': item['id']}), ''))
            variant.images = images
            variant.name = item.get('title') or ''
            result.append(variant)
        if not result:
            raise ValueError(f'No variants: {self.url}')
        return result
