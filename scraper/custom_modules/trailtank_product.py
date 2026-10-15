import collections
import json
import time
from selenium.webdriver.common.by import By
from scraper import logger
import lxml.html.clean as clean
import itertools
import copy

from scraper.products_extractor import ProductsExtractor


class TrailtankExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        # self.page_html = page_html
        # self.tree = self.build_tree()
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())
        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        self.page_html = cur_webdriver.page_source
        self.tree = self.build_tree()
        base_product = self.create_product_object()
        base_additional = json.loads(base_product.variants[0].additional) if base_product.variants else {}
        base_images = copy.copy(base_product.variants[0].images) if base_product.variants else []
        if not base_images:
            try:
                base_images.append(cur_webdriver.find_element_by_xpath("//div[@data-hook='product-image-item']/img").get_attribute('src'))
            except:
                pass

        variant_script_content = json.loads(cur_webdriver.find_element_by_xpath("//script[@id='wix-warmup-data']").get_attribute('innerHTML'))
        variants_list = {}
        variants_subdict = retrieve_nested_value(variant_script_content, 'product')
        if not variants_subdict['options']:
            return base_product
        for option in variants_subdict['options']:
            variants_list[option['title'].lower()] = [x['key'].lower() for x in option['selections']]
        keys, values = zip(*variants_list.items())
        combinations = [dict(zip(keys, v)) for v in itertools.product(*values)]

        if len(combinations) != len(variants_subdict['productItems']):
            variants = []
            for i in range(len(combinations)):
                add_sku = "-".join(v for _, v in sorted(combinations[i].items(), key=lambda x: x[0][1]))
                if not variants_subdict['productItems'][0]['sku']:
                    sku = f"{variants_subdict['sku']}-{add_sku}" if variants_subdict['sku'] else f"{base_product.name}-{add_sku}"
                elif variants_subdict['productItems'][0]['sku']:
                    sku = f"{variants_subdict['productItems'][0]['sku']}-{add_sku}"

                combinations[i].update(base_additional)
                combinations[i]['price'] = variants_subdict['productItems'][0]['formattedPrice']
                if variants_subdict['productItems'][0]['inventory']['status'] == 'out_of_stock':
                    continue
                variants.append(self.get_variant_details(self.url, sku, combinations[i], base_images))
            base_product.variants = []
            base_product.variants = copy.deepcopy(variants)
            return base_product
        variants = []
        known_skus = []
        for i in range(len(combinations)):
            add_sku = "-".join(v for _,v in sorted(combinations[i].items(),key=lambda x:x[0][1]))
            if not variants_subdict['productItems'][i]['sku']:
                sku = f"{variants_subdict['sku']}-{add_sku}" if variants_subdict['sku'] else f"{base_product.name}-{add_sku}"
            elif variants_subdict['productItems'][i]['sku']:
                sku = f"{variants_subdict['productItems'][i]['sku']}-{add_sku}"

            combinations[i].update(base_additional)
            combinations[i]['price'] = variants_subdict['productItems'][i]['formattedPrice']
            if variants_subdict['productItems'][i]['inventory']['status'] == 'out_of_stock':
                continue
            variants.append(self.get_variant_details(self.url, sku, combinations[i], base_images))
        base_product.variants = []
        base_product.variants = copy.deepcopy(variants)

        return base_product

    def get_variant_details(self, link, sku, additional, image_url):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'
        variant_nt.product_code = sku
        variant_nt.additional = json.dumps(additional)
        variant_nt.images = image_url
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""
        return variant_nt

def retrieve_nested_value(mapping, key_of_interest):
    mappings = [mapping]
    while mappings:
        mapping = mappings.pop()
        try:
            items = mapping.items()
        except AttributeError:
            # we didn't store a mapping earlier on so just skip that value
            continue

        for key, value in items:
            if key == key_of_interest:
                return value
            else:
                # type of the value will be checked in the next loop
                mappings.append(value)

if __name__ == '__main__':
    import scraper.http_tools

    url1 = 'https://www.trailtank.net/product-page/2005-16-polaris-iqr-440-600'
    url1 = 'https://www.trailtank.net/product-page/2005-11-arctic-cat-m-series-crossfire'
    url1 = 'https://www.trailtank.net/product-page/2017-20-arctic-cat-m6000-zr6000-xf6000-xf8000-zr8000'

    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url1, use_selenium=True)

    xe = TrailtankExtractor(ht)
    xe.run(url1, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@data-hook='sku']",
                   "product_code": "substring-after(//div[@data-hook='sku']/text(),': ')"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@data-hook='product-title']/text()", "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@data-hook='breadcrumbs']/a[2]/text()",
                   "kwargs": ""
               }, "description": {
                   "rules": "noNewLines strip cleanStyle cleanTables", "xpath": "//pre[@data-hook='description']",
                   "kwargs": {
                       "multiline": True
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//div[@class='slick-track']/div[1]//img[@data-hook='product-image']/@src,'/v1')",
                   "kwargs": ""
               }, "image_file_name_2": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//div[@class='slick-track']/div[2]//img[@data-hook='product-image']/@src,'/v1')",
                   "kwargs": ""
               }, "image_file_name_3": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//div[@class='slick-track']/div[3]//img[@data-hook='product-image']/@src,'/v1')",
                   "kwargs": ""
               }, "image_file_name_4": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//div[@class='slick-track']/div[4]//img[@data-hook='product-image']/@src,'/v1')",
                   "kwargs": ""
               }, "image_file_name_5": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//div[@class='slick-track']/div[5]//img[@data-hook='product-image']/@src,'/v1')",
                   "kwargs": ""
               }
           }, "additional_selectors": {
               "price": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//span[@data-hook='formatted-primary-price']"
               }
           }
           }
           , 'test_site')