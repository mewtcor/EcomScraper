import collections
import copy
import json
import re
from urllib.parse import urljoin

import lxml.html
import requests

from scraper.products_extractor import ProductsExtractor

Variant = collections.namedtuple('variants', 'option_type product_code additional url images name')


class WhitelineModProductExtractor(ProductsExtractor):
    """Whiteline's Odoo storefront: variant SKUs, specs and category ids are embedded in the product page."""

    def __init__(self, http_tools):
        self.http_tools = http_tools

    def create_product_object(self):
        # Listing pages after the first append ?page=N to product links.
        self.url = self.url.split('?')[0]
        product = super().create_product_object()
        names = self.category_names()
        product.category1 = names[0] if names else ''
        product.category2 = names[1] if len(names) > 1 else ''
        product.category3 = names[-1] if len(names) > 2 else ''
        return product

    def category_names(self):
        """Names from the top category down to the product's own category, from the menu on the page."""
        own_id = (self.tree.xpath('//input[@class="product_category_id"]/@value') or [''])[0]
        categories = {}
        for link in self.tree.xpath('//a[contains(@href,"/shop/category/")]'):
            match = re.search(r'/shop/category/(?:(.+)-)?(\d+)$', link.get('href').split('?')[0])
            if match:
                name = ' '.join(link.text_content().split())
                # The one category without a slug (PEBL Outdoor) is the parent of the pebl-outdoor-* slugs.
                slug = match.group(1) or re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
                categories[match.group(2)] = (slug, name)
        if own_id not in categories:
            return []
        own_slug = categories[own_id][0]
        ancestors = sorted((slug, name) for slug, name in categories.values()
                           if own_slug.startswith(slug + '-'))
        return [name for _, name in ancestors] + [categories[own_id][1]]

    def combination_info(self, template_id, variant_id, condition=None):
        """Stock, condition offers and gallery are filled in by the page's own JSON call, so make it too."""
        response = requests.post(urljoin(self.url, '/website_sale/get_combination_info'), headers=self.http_tools.headers,
                                 timeout=30, json={'jsonrpc': '2.0', 'method': 'call', 'id': 1, 'params': {
                                     'product_template_id': int(template_id), 'product_id': int(variant_id),
                                     'combination': [], 'add_qty': 1, 'parent_combination': [],
                                     **({'condition': condition} if condition else {})}})
        response.raise_for_status()
        result = response.json().get('result')
        if not result:
            raise RuntimeError(f'Whiteline stock lookup failed for variant {variant_id}: {response.text[:200]}')
        return result

    def create_variant_objects(self):
        skus = json.loads((self.tree.xpath('//p[contains(@class,"o_wl_pdp_sku")]/@data-wl-skus') or ['{}'])[0])
        skus = {variant_id: sku for variant_id, sku in skus.items() if sku}
        if not skus:
            raise RuntimeError('Whiteline variant SKUs are unavailable; refusing to save a parent-only product.')

        template_id = self.tree.xpath('//input[@class="product_template_id"]/@value')[0]
        attribute_names = self.tree.xpath('//li[contains(@class,"variant_attribute")]/@data-attribute_name')
        badge = ' '.join(' '.join(self.tree.xpath('//span[contains(@class,"o_wl_badge")]/text()')).split())

        variants = []
        for variant_id, sku in skus.items():
            # Spec tables are shared by groups of variants; keep only this variant's, then run the configured selectors.
            variant_tree = copy.deepcopy(self.tree)
            for element in variant_tree.xpath('//*[@data-wl-variants]'):
                if variant_id not in element.get('data-wl-variants').split():
                    element.getparent().remove(element)
            additional = {}
            for key, settings in self.json_cfg.get('additional_selectors', {}).items():
                additional[key] = self.selector(settings['xpath'], settings.get('rules', ''), input_tree=variant_tree,
                                                index=settings.get('index', 0), **settings.get('kwargs', {}) or {})

            info = self.combination_info(template_id, variant_id)
            offers = info.get('condition_offers') or []
            # Attribute values only appear in the variant's display name: "Balance Sofa Bed (Light Grey, Fabric)".
            values = re.search(r'\(([^()]*)\)$', info.get('display_name') or '')
            attribute_values = values.group(1).split(', ') if values else []
            gallery = lxml.html.fromstring(info['carousel']) if info.get('carousel') else None
            images = list(dict.fromkeys(
                urljoin(self.url, src) for src in
                (gallery.xpath('//img/@src[contains(.,"/image_1024/")]') if gallery is not None else [])))
            images = images or [urljoin(self.url, f'/web/image/product.product/{variant_id}/image_1024')]
            name = ' / '.join(attribute_names + (['Condition'] if offers else [])) or sku

            # Each condition (New, Open Box, ...) is its own variant; Open Box's code is the SKU plus the site's
            # condition code, e.g. AW1280-NOP.
            conditions = [(sku, 'New', info)] + [
                (f"{sku}-{offer['condition'].upper()}",
                 f"{offer['label']}, {offer['free_qty']} available ${offer['price']:,.2f}",
                 self.combination_info(template_id, variant_id, offer['condition']))
                for offer in offers] if offers else [(sku, None, info)]
            for code, condition, condition_info in conditions:
                free_qty = condition_info.get('free_qty', 0)
                out_of_stock = free_qty <= 0 and not condition_info.get('allow_out_of_stock_order')
                details = dict(additional, variant_id=variant_id, stock_quantity=free_qty,
                               variant_option=', '.join(attribute_values + ([condition] if condition else [])),
                               stock='Out of Stock' if out_of_stock else condition_info.get('promise_text', ''))
                if badge:
                    details['badge'] = badge
                variants.append(Variant('S', code, json.dumps(details), self.url, images, name))
        return variants
