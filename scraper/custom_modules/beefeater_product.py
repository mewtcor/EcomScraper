import collections
import json
import time
from selenium.webdriver.common.by import By
import lxml.html.clean as clean

from scraper.products_extractor import ProductsExtractor


class BeefeaterProductExtractor(ProductsExtractor):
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

        descr_blocks = cur_webdriver.find_element_by_xpath("//a[@href='#tab-specifications']")
        descr_blocks.click()
        descr_blocks = cur_webdriver.find_elements_by_xpath("//div[@class='spec-section']")
        description = ''
        for block in descr_blocks:
            title = block.find_element_by_tag_name('h4').get_attribute("outerHTML")
            subnote = block.find_elements_by_tag_name('li')
            descr_elem_body = ''
            for line in subnote:
                descr_elem_body += f"<tr><td>{line.find_element(By.CLASS_NAME, 'sepc-title').text}: </td><td>{line.find_element(By.CLASS_NAME, 'spec-data').text}</td></tr>\n"
            description += f'<div>\n' \
                           f'{title}\n' \
                           f'<table>{descr_elem_body}</table>' \
                           f'</div>\n'

        base_product = self.create_product_object()
        base_product.description = description

        return base_product

if __name__ == '__main__':
    import scraper.http_tools

    url1 = 'https://www.beefeaterusa.com/product/signature-premium-plus-4-burner-mobile/'
    url2 = 'https://www.beefeaterusa.com/product/5-burner-rotisserire-kit/'
    url3 = 'https://www.beefeaterusa.com/product/bugg-barbecue-cover-full-length/'
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url3, use_selenium=True)

    xe = BeefeaterProductExtractor(ht)
    xe.run(url3, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//p[@class='serial-number']",
                   "product_code": "./text()"
               }, "product_selectors": {
               "name": [{
                   "rules": "noHtml noNewLines strip", "xpath": "//h1/text()", "kwargs": ""
               }], "category1": {
                   "rules": "noHtml noNewLines strip",
                   "xpath": "substring-before(substring-after(//section[@id='product-header']/following::comment()[1],'/\">'),'<')",
                   "kwargs": ""
               }, "description": [{
                   "rules": "strip", "xpath": "//div[@class='spec-section']", "kwargs": ""
               }], "image_file_name_1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@id='sync2']/div[position()=1]/img/@src",
                   "kwargs": ""
               }, "image_file_name_2": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@id='sync2']/div[position()=2]/img/@src",
                   "kwargs": ""
               }
           }, "additional_selectors": {
               "variant_name": {
                   "index": 0, "rules": "noHtml noNewLines strip", "xpath": ""
               }
           }
           }
           , 'test_site')
