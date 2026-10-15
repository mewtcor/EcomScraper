import collections
import json
import time
import copy

import lxml.html.clean as clean

from scraper.products_extractor import ProductsExtractor


class ClarkemfgProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        base_product = self.create_product_object()
        sku = base_product.variants[0].product_code
        base_additions = json.loads(base_product.variants[0].additional)
        base_images = base_product.variants[0].images

        varaints = []
        second_option_name = 'style'
        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        tr_elements = cur_webdriver.find_elements_by_xpath("//table[@class='variations']//tr")

        second_name_elems = cur_webdriver.find_elements_by_xpath("//table[@class='variations']//tr[position()=2]/td[position()=1]/label")
        if second_name_elems:
            second_option_name = second_name_elems[0].text.lower()

        for tr_element in tr_elements:
            option_elements = tr_element.find_elements_by_xpath("./td/select/option")[1:]
            options = []
            for option_element in option_elements:
                options.append(option_element.get_attribute('value'))

            varaints.append(options)

        if varaints:
            base_product.variants = []

            skus = []
            options = []
            colors = varaints[0]
            if len(varaints) > 1:
                options = varaints[1]
            for color in colors:
                if options:
                    for option in options:
                        additional = copy.deepcopy(base_additions)
                        additional[second_option_name] = option
                        additional["color"] = color
                        skus.append({"sku": f'{sku}-{option}-{color}', "additional": additional})
                else:
                    additional = copy.deepcopy(base_additions)
                    additional["color"] = color
                    skus.append({"sku": f'{sku}-{color}', "additional": additional})

            for sku in skus:
                base_product.variants.append(self.get_variant_details(url, sku["sku"], sku["additional"], base_images))

        return base_product

    def get_variant_details(self, link, sku, additional, images):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'  # This is not platform agnostic
        variant_nt.product_code = sku
        variant_nt.additional = json.dumps(additional)

        variant_nt.images = images

        # TODO: Implement variant name extracting.
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""

        return variant_nt


if __name__ == '__main__':
    import scraper.http_tools

    url1 = 'https://clarkemfg.com/catalog/honda/xr-xl/xr650l-1988-2010-and-xr600r-1988-2000-4-0-gal/'
    url2 = 'https://clarkemfg.com/catalog/can-am/can-am-stock-replica-tank-1973-1977-all-models/'
    url3 = 'https://clarkemfg.com/catalog/motorcycle-accessories-upgrades/hardware-kits/hardware-kit-for-ktm-11468/'
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url1, use_selenium=True)

    xe = ClarkemfgProductExtractor(ht)
    xe.run(url1, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//span[@class='sku']", "product_code": "./text()"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@class='product_title entry-title']/text()",
                   "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//span[@class='posted_in']/a[1]/text()", "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "//span[@class='posted_in']/a[2]/text()", "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables", "xpath": "//div[@id='tab-description']",
                   "kwargs": {
                       "multiline": True
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip",
                   "xpath": "//figure[@class='woocommerce-product-gallery__wrapper']//a/img/@src", "kwargs": ""
               }
           }, "additional_selectors": {
               "price": {
                   "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//p[@class='price']/span/text()"
               }, "weight": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//th[@class='woocommerce-product-attributes-item__label'][text()='Weight']/following-sibling::td/text()"
               }, "summary": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@class='woocommerce-product-details__short-description']/p[1]/text()"
               }, "dimensions": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//th[@class='woocommerce-product-attributes-item__label'][text()='Dimensions']/following-sibling::td/text()"
               }
           }
           }
           , 'test_site')
