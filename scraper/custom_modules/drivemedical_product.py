from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time


class DrivemedicalProductExtractor(ProductsExtractor):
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

        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        time.sleep(3)

        variations = cur_webdriver.find_elements_by_xpath("//div[@class='variant-selector']//ul")
        if len(variations) == 2:
            colors = variations[0].find_elements_by_xpath("./li/a")
            base_product.variants = []
            for index, _ in enumerate(colors):
                buttons = cur_webdriver.find_elements_by_xpath('//button[@data-id=\'priority1\']')
                if buttons:
                    buttons[0].click()
                    time.sleep(2)

                colors = variations[0].find_elements_by_xpath("./li/a")
                color = colors[index].text

                colors[index].click()
                time.sleep(2)

                sku = cur_webdriver.find_elements_by_xpath("//input[contains(@name,'baseProductId')]")[0].get_attribute('value')

                variations = cur_webdriver.find_elements_by_xpath("//div[@class='variant-selector']//ul")
                if len(variations) == 2:
                    description_parent = variations[1]
                    descriptions = description_parent.find_elements_by_xpath("./li/a")
                    for index, _ in enumerate(descriptions):
                        descriptions = description_parent.find_elements_by_xpath("./li/a")
                        buttons = cur_webdriver.find_elements_by_xpath('//button[@data-id=\'priority2\']')
                        if buttons:
                            buttons[0].click()
                            time.sleep(2)

                        description = descriptions[index].text
                        if ',' in description:
                            description = description.split(',')[1]
                        descriptions[index].click()
                        time.sleep(2)

                        self.page_html = cur_webdriver.page_source
                        self.tree = self.build_tree()


                        sku = cur_webdriver.find_elements_by_xpath("//input[contains(@name,'baseProductId')]")[0].get_attribute('value')

                        base_product.variants.append(self.get_variant_details(url, sku, color, description))
                else:
                    base_product.variants.append(self.get_variant_details(url, sku, '', color))

        elif len(variations) == 1:
            description_parent = variations[0]

            descriptions = description_parent.find_elements_by_xpath("./li/a")
            if descriptions:
                base_product.variants = []
                for index, _ in enumerate(descriptions):
                    buttons = cur_webdriver.find_elements_by_xpath('//button[@data-id=\'priority1\']')
                    if buttons:
                        buttons[0].click()
                        time.sleep(2)

                    descriptions = cur_webdriver.find_elements_by_xpath("//div[@class='variant-selector']//ul/li/a")
                    description = descriptions[index].text
                    if ',' in description:
                        description = description.split(',')[1]
                    descriptions[index].click()
                    time.sleep(2)

                    self.page_html = cur_webdriver.page_source
                    self.tree = self.build_tree()

                    sku = cur_webdriver.find_elements_by_xpath("//input[contains(@name,'baseProductId')]")[0].get_attribute('value')
                    color = ''

                    base_product.variants.append(self.get_variant_details(url, sku, color, description))

        return base_product

    def get_variant_details(self, link, sku, color, description, variant_tree=None):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'  # This is not platform agnostic


        variant_nt.product_code = self.clean_product_code(sku)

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
            if color:
                variant_nt_additional_fields["color"] = color
            variant_nt_additional_fields["description"] = description
            variant_nt.additional = json.dumps(variant_nt_additional_fields)

        variant_nt.images = self.create_variant_images(link)

        # TODO: Implement variant name extracting.
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""

        return variant_nt


if __name__ == '__main__':
    import scraper.http_tools

    url = 'https://www.drivemedical.com/us/en/products/sleep/cpap-masks/nasalfit-deluxe-ez-cpap-mask/p/100NDEL'
    #url = 'https://www.drivemedical.com/us/en/products/bathroom-safety/bath-lifts/bellavita-auto-bath-lifter/p/445-1'
    #url = 'https://www.drivemedical.com/us/en/products/mobility/mobility-accessories/bariatric-walker-tray/p/3934-1'
    url3 = 'https://www.drivemedical.com/us/en/products/mobility/crutches/airgo-procare-ic-aluminum-crutches/p/3728-1'
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url, use_selenium=True)

    xe = DrivemedicalProductExtractor(ht)
    xe.run(url, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//input[contains(@name,'baseProductId')]",
                   "product_code": "//input[contains(@name,'baseProductId')]/@value"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip", "xpath": "//div[@class='product-details page-title']/h1/text()",
                   "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "", "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "", "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                   "xpath": "//div[contains(@class,'variant-selector')]//span[@class='filter-option pull-left']/text()",
                   "kwargs": {
                       "multiline": True
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'owl-wrapper-outer')]//div[contains(@class,'owl-wrapper')]/div[1]//img[@class='lazyOwl ribbon-img']/@data-zooming",
                   "kwargs": ""
               }, "image_file_name_2": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'owl-wrapper-outer')]//div[contains(@class,'owl-wrapper')]/div[2]//img[@class='lazyOwl ribbon-img']/@data-zooming",
                   "kwargs": ""
               }, "image_file_name_3": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'owl-wrapper-outer')]//div[contains(@class,'owl-wrapper')]/div[3]//img[@class='lazyOwl ribbon-img']/@data-zooming",
                   "kwargs": ""
               }, "image_file_name_4": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'owl-wrapper-outer')]//div[contains(@class,'owl-wrapper')]/div[4]//img[@class='lazyOwl ribbon-img']/@data-zooming",
                   "kwargs": ""
               }, "image_file_name_5": {
                   "rules": "noNewLines strip",
                   "xpath": "//div[contains(@class,'owl-wrapper-outer')]//div[contains(@class,'owl-wrapper')]/div[5]//img[@class='lazyOwl ribbon-img']/@data-zooming",
                   "kwargs": ""
               }
           }, "additional_selectors": {
               "variant_description": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//div[contains(@class,'variant-selector')]//span[@class='filter-option pull-left']/text()"
               }
           }
           }
           , 'test_site')
