from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time


class XooparProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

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

        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        colors = cur_webdriver.find_elements_by_xpath("//div[@class='details']/a")
        if colors:
            return_list = []
            for index, color in enumerate(colors):
                colors = cur_webdriver.find_elements_by_xpath("//div[@class='details']/a")
                additional_product_code = colors[index].get_attribute('href').split('/')[-1]
                colors[index].click()
                time.sleep(3)

                self.page_html = cur_webdriver.page_source
                self.tree = self.build_tree()

                variant = get_variant_details(self.url, None)
                variant.product_code += additional_product_code
                return_list.append(variant)

            return return_list
        else:
            if self.json_cfg.get('variant_settings'):
                return_list = []
                # Use to select wrapper for each element E.G Product card
                variant_list = self.__variant_selector(self.json_cfg['variant_settings']['xpath'])
                for variant in variant_list:
                    return_list.append(get_variant_details(self.url, variant))
                return return_list
            else:
                return [get_variant_details(self.url)]