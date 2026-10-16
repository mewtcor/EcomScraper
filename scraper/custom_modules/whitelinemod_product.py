from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time
from urllib.parse import urlencode, urlparse
from lxml import etree, html


class WhitelineModProductExtractor(ProductsExtractor):
    category_names = {
        'living-room': 'Living',
        'bedroom': 'Bedroom',
        'dining-collection': 'Dining',
        'outdoor': 'Outdoor',
        'ocassional': 'Occasional',
        'lighting': 'Lighting',
        'artwork': 'Artwork',
    }

    def __init__(self, http_tools):
        self.http_tools = http_tools

    def create_product_object(self):
        product = super().create_product_object()
        category_xpath = self.json_cfg.get('category_links_xpath')
        if not category_xpath:
            return product
        category_links = []
        for link in self.tree.xpath(category_xpath):
            path = urlparse(link.get('href', '')).path.split('/product-category/', 1)
            if len(path) != 2:
                continue
            parts = path[1].strip('/').split('/')
            if parts[0] == 'shop':
                parts = parts[1:]
            if parts and parts[0] in self.category_names:
                category_links.append((parts, link.text_content().strip()))

        if category_links:
            path = next((parts for parts, _ in category_links if len(parts) > 1), category_links[0][0])
            product.category1 = self.category_names[path[0]]
            product.category2 = next((name for parts, name in category_links if parts == path[:2]),
                                     path[1].replace('-', ' ').title()) if len(path) > 1 else ''
        return product

    def create_variant_objects(self):
        forms = self.tree.xpath('//form[@data-product_variations]')
        if forms:
            data = None
            for form in forms:
                try:
                    candidate = json.loads(form.get('data-product_variations'))
                except (ValueError, TypeError):
                    continue
                if isinstance(candidate, list) and candidate:
                    data = candidate
                    break
            if not isinstance(data, list) or not data:
                raise RuntimeError('Whiteline variation data is unavailable; refusing to save a parent-only product.')
            variant_type = collections.namedtuple('variants', 'option_type product_code additional url images name')
            variants = []
            for item in data:
                if not item.get('sku'):
                    raise ValueError('Whiteline variation has no SKU.')
                attributes = item['attributes']
                names = []
                for key, value in attributes.items():
                    options = form.xpath('.//select[@name=$key]/option[@value=$value]', key=key, value=value)
                    names.append(options[0].text_content().strip() if options else value)
                additional = {}
                for key, settings in self.json_cfg.get('additional_selectors', {}).items():
                    if key not in ('price', 'availability'):
                        additional[key] = self.selector(settings['xpath'], settings['rules'],
                                                        index=settings['index'], **settings.get('kwargs', {}))
                availability = item.get('availability_html', '')
                additional.update(attributes=attributes, price=item['display_price'],
                                  regular_price=item['display_regular_price'],
                                  is_in_stock=item['is_in_stock'], stock_quantity=item.get('max_qty'),
                                  availability=html.fromstring(availability).text_content().strip() if availability else '',
                                  variation_id=item['variation_id'],
                                  variation_description=item.get('variation_description', ''))
                image = item.get('image') or {}
                images = [image.get('full_src') or image.get('url') or image.get('src')]
                for entry in item.get('variation_gallery_images', []):
                    gallery_images = entry.get('data', {}).get('images', {})
                    full_image = gallery_images.get('full') if isinstance(gallery_images, dict) else None
                    images.append(full_image or entry.get('full_src') or entry.get('url') or entry.get('src'))
                images = list(dict.fromkeys(url for url in images if url))
                url = self.url + ('&' if '?' in self.url else '?') + urlencode(attributes)
                variants.append(variant_type('S', item['sku'], json.dumps(additional), url, images, ' / '.join(names)))
            return variants

        # The older site exposes SKU text nodes; current simple products use element contexts.
        if all(isinstance(node, etree._Element) for node in self.tree.xpath(self.json_cfg['variant_settings']['xpath'])):
            return super().create_variant_objects()

        def get_variant_details(link, sku, variant_tree=None):
            variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
            variant_nt.url = link
            variant_nt.option_type = 'S'  # This is not platform agnostic

            variant_nt.product_code = sku

            if variant_nt.product_code:
                pass

            # TODO: Proper formatting of json
            variant_nt_additional_fields = {}
            for additional_selector in self.json_cfg.get('additional_selectors', {}):
                variant_nt_additional_fields[additional_selector] = self.selector(
                    self.json_cfg['additional_selectors'][additional_selector]['xpath'],
                    self.json_cfg['additional_selectors'][additional_selector]['rules'],
                    input_tree=variant_tree,
                    index=self.json_cfg['additional_selectors'][additional_selector]['index'],
                    **self.json_cfg['additional_selectors'][additional_selector].get('kwargs', {}) or {})

            if not variant_nt_additional_fields:
                variant_nt.additional = None
            else:
                variant_nt.additional = json.dumps(variant_nt_additional_fields)

            variant_nt.images = self.create_variant_images(link)

            # TODO: Implement variant name extracting.
            if not isinstance(variant_nt.name, str):
                variant_nt.name = ""

            return variant_nt


        return_list = []
        # Use to select wrapper for each element E.G Product card
        variant_list = self.tree.xpath(self.json_cfg['variant_settings']['xpath'])
        for variant in variant_list:
            return_list.append(get_variant_details(self.url, self.clean_product_code(str(variant).strip())))
        return return_list



if __name__ == '__main__':
    import scraper.http_tools

    url = 'https://www.whitelinemod.com/patio/outdoor-dining/outdoor-bar-table/stone-outdoor-bar-table.html'
    ht = scraper.http_tools.HttpTools()
    ps, _,_ = ht.get_page_html(url, use_selenium=False)

    xe = WhitelineModProductExtractor(ht)
    xe.run(url, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//ul[@class='product-specs clearfix']/li[2]/text()[normalize-space()!='']",
                   "product_code": "//ul[@class='product-specs clearfix']/li[2]/text()[normalize-space()!='']"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@itemprop='name']/text()", "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@itemprop='name']/text()", "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "", "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                   "xpath": "//div[@id='collapse_description_tabbed']/div/div", "kwargs": {
                       "multiline": True
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='MagicToolboxSelectorsContainer']/div/a[1]/@href", "kwargs": ""
               }, "image_file_name_2": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='MagicToolboxSelectorsContainer']/div/a[2]/@href", "kwargs": ""
               }, "image_file_name_3": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='MagicToolboxSelectorsContainer']/div/a[3]/@href", "kwargs": ""
               }, "image_file_name_4": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='MagicToolboxSelectorsContainer']/div/a[4]/@href", "kwargs": ""
               }, "image_file_name_5": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[@class='MagicToolboxSelectorsContainer']/div/a[5]/@href", "kwargs": ""
               }
           }, "additional_selectors": {
               "Pack": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Pack']/following-sibling::td/text()"
               }, "Size": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Size']/following-sibling::td/text()"
               }, "Color": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Color']/following-sibling::td/text()"
               }, "Frame": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Frame']/following-sibling::td/text()"
               }, "Shape": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Shape']/following-sibling::td/text()"
               }, "Extras": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Extras']/following-sibling::td/text()"
               }, "Finish": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Finish']/following-sibling::td/text()"
               }, "Origin": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Origin']/following-sibling::td/text()"
               }, "Material": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Material']/following-sibling::td/text()"
               }, "Materials": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Materials']/following-sibling::td/text()"
               }, "Arm Height": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Arm Height']/following-sibling::td/text()"
               }, "Color Code": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Color Code']/following-sibling::td/text()"
               }, "Dimensions": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Dimensions']/following-sibling::td/text()"
               }, "Seat Depth": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Seat Depth']/following-sibling::td/text()"
               }, "Carton Size": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Carton Size']/following-sibling::td/text()"
               }, "Packing Way": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Packing Way']/following-sibling::td/text()"
               }, "Seat Height": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Seat Height']/following-sibling::td/text()"
               }, "Minimum Order": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Minimum Order']/following-sibling::td/text()"
               }, "Clearance Text": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Clearance Text']/following-sibling::td/text()"
               }, "Item Dimension": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Item Dimension']/following-sibling::td/text()"
               }, "Gross Weight lb": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Gross Weight (lb)']/following-sibling::td/text()"
               }, "Pack Volume CBM": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Pack Volume (CBM)']/following-sibling::td/text()"
               }, "Assembly Required": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Assembly Required']/following-sibling::td/text()"
               }, "Use Quantity Ranges Based Stock Status": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//table[@id='product-attribute-specs-table']//tr/th[text()='Use Quantity Ranges Based Stock Status']/following-sibling::td/text()"
               }
           }
           }
    , 'test_site')
