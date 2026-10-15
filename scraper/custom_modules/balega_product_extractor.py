from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time


class BalegaProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        time.sleep(3)
        check_element = cur_webdriver.find_elements_by_class_name('sizeSelector-input-group')
        if check_element:
            size_elements = cur_webdriver.find_elements_by_xpath("//div[@class='sizeSelector-input-group']/label")

            base_product = self.create_product_object()
            base_product.variants = []

            for size_element in size_elements:
                size = size_element.text
                size_element.click()
                time.sleep(3)
                sku_elem = cur_webdriver.find_element_by_xpath("//span[@name='sku']")
                sku = sku_elem.text
                additional = {'size': size}
                base_product.variants.append(self.get_variant_details(url, sku, additional))

            return base_product
        else:
            return self.create_product_object()

    def get_variant_details(self, link, sku, additional):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'  # This is not platform agnostic
        variant_nt.product_code = sku
        variant_nt.additional = json.dumps(additional)

        variant_nt.images = self.create_variant_images(link)

        # TODO: Implement variant name extracting.
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""

        return variant_nt