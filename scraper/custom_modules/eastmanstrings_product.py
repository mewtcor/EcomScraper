import collections
import json
import time

import lxml.html.clean as clean
import re

from scraper.products_extractor import ProductsExtractor


class EastmanstringsProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        self.cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver

        products = []
        products_elems = self.cur_webdriver.find_elements_by_xpath('//section/div/div/div/h4')
        for products_elem in products_elems:
            #products_elem.click()

            self.cur_webdriver.execute_script("arguments[0].click();", products_elem)

            time.sleep(2)

            self.page_html = self.cur_webdriver.page_source
            self.tree = self.build_tree()

            base_product = self.create_product_object()
            products.append(base_product)

            time.sleep(2)

        return products

    def create_variant_objects(self):
        def get_variant_details(link, variant_tree=None):
            variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
            variant_nt.url = link
            variant_nt.option_type = 'S'  # This is not platform agnostic

            if self.json_cfg.get('variant_settings') and self.json_cfg.get('variant_settings').get('product_code'):
                rules = self.json_cfg['variant_settings']['rules']

                variant_nt.product_code = self.selector(self.json_cfg['variant_settings']['product_code'],
                                                        rules,
                                                        input_tree=variant_tree,
                                                        **self.json_cfg['variant_settings'].get('kwargs', {}) or {})
            else:
                variant_nt.product_code = None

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

        color_elems = self.cur_webdriver.find_elements_by_xpath('//li[@data-color]')
        if color_elems:
            variants = []
            for color_elem in color_elems:
                color_elem.click()
                time.sleep(2)
                self.page_html = self.cur_webdriver.page_source
                self.tree = self.build_tree()
                variant = get_variant_details(self.url)
                color_name_elem = self.cur_webdriver.find_element_by_xpath("//section//strong/..")
                color_name = color_name_elem.text.replace('Color: ', '')
                variant.product_code += f' - {color_name}'
                variant.additional = json.dumps({"color": color_name})
                variants.append(variant)
            return variants
        else:
            return [get_variant_details(self.url)]


if __name__ == '__main__':
    import scraper.http_tools

    url1 = 'https://www.eastmanstrings.com/violin/cases'

    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url1, use_selenium=True)

    xe =  EastmanstringsProductExtractor(ht)
    xe.run(url1, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip cleanProductCode", "xpath": ".",
                   "product_code": "//section[@data-active=\"true\"]//h2/a/text()"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//section[@data-active=\"true\"]//h2/a/text()",
                   "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//title/text()", "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                   "xpath": "//section[@data-active=\"true\"]//p", "kwargs": {
                       "multiline": True
                   }
               }, "supplier_name": "eastmanstrings", "image_file_name_1": {
                   "rules": "noNewLines strip", "xpath": "//section[@data-active=\"true\"]/div/div/img/@src",
                   "kwargs": ""
               }, "image_file_name_2": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//section[@data-active='true']/div/div[2]/div[2]/img/@src,'?')",
                   "kwargs": ""
               }, "image_file_name_3": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//section[@data-active='true']/div/div[2]/div[3]//img/@src,'?')",
                   "kwargs": ""
               }, "image_file_name_4": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//section[@data-active='true']/div/div[2]/div[4]//img/@src,'?')",
                   "kwargs": ""
               }, "image_file_name_5": {
                   "rules": "noNewLines strip",
                   "xpath": "substring-before(//section[@data-active='true']/div/div[5]/div[2]/img/@src,'?')",
                   "kwargs": "{'old': 'h=130', 'new': 'h=570'}"
               }
           }, "additional_selectors": {
               "specs": {
                   "index": "0", "rules": "noNewLines strip", "xpath": "//main[@id='main']/section[1]/div/section//ul"
               },
               "color": {"index": "1", "rules": "noNewLines strip", "xpath": "//section//strong/.."}
           }
           }
           , 'test_site')
