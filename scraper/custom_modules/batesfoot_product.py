from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time


class BatesfootProductExtractor(ProductsExtractor):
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
        base_product.variants = []

        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        time.sleep(3)

        adv_buttons = cur_webdriver.find_elements_by_xpath("//button[@class='optanon-alert-box-close banner-close-button']")
        if adv_buttons:
            try:
                adv_buttons[0].click()
            except Exception as ex:
                pass

        variations_color = cur_webdriver.find_elements_by_xpath("//div[@class='variations-color variation-item']")
        variations_color[0].click()
        time.sleep(2)
        colors_lis = cur_webdriver.find_elements_by_xpath("//ul[contains(@class, 'Color')]/li")
        for index, _ in enumerate(colors_lis):
            colors_lis = cur_webdriver.find_elements_by_xpath("//ul[contains(@class, 'Color')]/li")
            color = colors_lis[index].find_elements_by_xpath("./a")[0].get_attribute('title')
            colors_lis[index].click()
            time.sleep(2)

            self.page_html = cur_webdriver.page_source
            self.tree = self.build_tree()

            check = cur_webdriver.find_elements_by_xpath("//div[@class='variations-color variation-item']/div/a")[
                0].get_attribute('aria-expanded')
            if check == 'true':
                variations_color = cur_webdriver.find_elements_by_xpath("//div[@class='variations-color variation-item']")
                variations_color[0].click()
                time.sleep(2)

            sku = cur_webdriver.find_elements_by_xpath("//h1[@itemprop='name']")[0].get_attribute('data-stock-number')

            width_lis = cur_webdriver.find_elements_by_xpath("//ul[@class='sizewidthdropdown']/li[2]//ul/li")

            variations_other = cur_webdriver.find_elements_by_xpath("//div[@class='variations-other variation-item']")
            variations_other[0].click()

            time.sleep(2)
            if not width_lis:
                sizes_lis = cur_webdriver.find_elements_by_xpath("//ul[@class='sizewidthdropdown']/li[1]//ul/li")

                for sizes_li in sizes_lis:
                    size = sizes_li.text

                    base_product.variants.append(self.get_variant_details(url, sku, size, color))

            for width_index, _ in enumerate(width_lis):
                width_lis = cur_webdriver.find_elements_by_xpath("//ul[@class='sizewidthdropdown']/li[2]//ul/li/label/span")
                width = width_lis[width_index].text
                width_lis[width_index].click()
                time.sleep(2)
                sizes_lis = cur_webdriver.find_elements_by_xpath("//ul[@class='sizewidthdropdown']/li[1]//ul/li")

                for sizes_li in sizes_lis:
                    size = f'{sizes_li.text}-{width}'

                    base_product.variants.append(self.get_variant_details(url, sku, size, color))

            variations_other = cur_webdriver.find_elements_by_xpath("//div[@class='variations-other variation-item']")
            variations_other[0].click()

            variations_color = cur_webdriver.find_elements_by_xpath("//div[@class='variations-color variation-item']")
            variations_color[0].click()

        return base_product

    def get_variant_details(self, link, sku, size, color, variant_tree=None):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'  # This is not platform agnostic


        variant_nt.product_code = self.clean_product_code(sku + color + size)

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
            variant_nt_additional_fields["color"] = color
            variant_nt_additional_fields["size"] = size
            variant_nt.additional = json.dumps(variant_nt_additional_fields)

        variant_nt.images = self.create_variant_images(link)

        # TODO: Implement variant name extracting.
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""

        return variant_nt


if __name__ == '__main__':
    import scraper.http_tools

    #url = 'https://www.batesfootwear.com/US/en/short-sleeve-baselayer/35974M.html'
    #url = 'https://www.batesfootwear.com/US/en/gx-8-side-zip-boot-with-gore-tex%C2%AE/20134M.html'
    #url = 'https://www.batesfootwear.com/US/en/shock-fx/28822M.html'
    url = 'https://www.batesfootwear.com/US/en/phaser/20370M.html?dwvar_20370M_color=E08813'
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url, use_selenium=True)

    xe = BatesfootProductExtractor(ht)
    xe.run(url, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@itemprop='name']",
                   "product_code": "//h1[@itemprop='name']/@data-stock-number"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@itemprop='name']/text()", "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@id='main']/ol/li[1]/a//span/text()",
                   "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@id='main']/ol/li[2]/a//span/text()",
                   "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                   "xpath": "//div[@id='pdp-drawer-description-content']", "kwargs": {
                       "multiline": True
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'flex-viewport')]//ul[contains(@class,'slides')]/li[1]//img[@itemprop='image']/@data-zoom-image",
                   "kwargs": ""
               }, "image_file_name_2": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'flex-viewport')]//ul[contains(@class,'slides')]/li[2]//img[@itemprop='image']/@data-zoom-image",
                   "kwargs": ""
               }, "image_file_name_3": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'flex-viewport')]//ul[contains(@class,'slides')]/li[3]//img[@itemprop='image']/@data-zoom-image",
                   "kwargs": ""
               }, "image_file_name_4": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'flex-viewport')]//ul[contains(@class,'slides')]/li[4]//img[@itemprop='image']/@data-zoom-image",
                   "kwargs": ""
               }, "image_file_name_5": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'flex-viewport')]//ul[contains(@class,'slides')]/li[5]//img[@itemprop='image']/@data-zoom-image",
                   "kwargs": ""
               }
           }, "additional_selectors": {
               "price": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//span[@class='price-sales bfx-sale-price']/text()"
               }, "category_3": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='main']/ol/li[3]/a//span/text()"
               }, "category_4": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[@id='main']/ol/li[4]/a//span/text()"
               }
           }
           }
           , 'test_site')
