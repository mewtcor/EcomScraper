from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import copy


class UnitedProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def create_variant_objects(self):

        def get_variant_details(link, size, color, variant_tree=None):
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

            variant_nt.product_code += size + color

            variant_nt.product_code = self.clean_product_code(variant_nt.product_code)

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
                variant_nt_additional_fields["size"] = size
                variant_nt_additional_fields["color"] = color
                variant_nt.additional = json.dumps(variant_nt_additional_fields)

            variant_nt.images = self.create_variant_images(link)

            # TODO: Implement variant name extracting.
            if not isinstance(variant_nt.name, str):
                variant_nt.name = ""

            return variant_nt

        sizes = list(filter(None, self.tree.xpath("//div[@class='united-attributes'][1]/span[2]")[0].text.replace('\xa0', '').split(' ')))
        colors = [e.text for e in self.tree.xpath("//div[@class='united-attributes'][2]/span[2]/a")]

        return_list = []
        for size in sizes:
            for color in colors:
                variant = get_variant_details(self.url, size, color)
                return_list.append(variant)

        return return_list


if __name__ == '__main__':
    import scraper.http_tools

    url = 'https://unitedjoinforces.com/products/fortiflame-base-layers/fortiflame-base-layer-i/fortiflame-layer-i-short-sleeve-t-shirt/'
    ht = scraper.http_tools.HttpTools()
    ps, _,_ = ht.get_page_html(url, use_selenium=False)

    xe = UnitedProductExtractor(ht)
    xe.run(url, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//span[@class='sku']",
                   "product_code": "//span[@class='sku']/text()"
               }, "product_selectors": {
               "name": {
                   "rules": "noHtml noNewLines strip",
                   "xpath": "//h1[@class='product_title entry-title balance-text']/br/following-sibling::text() | //h1[@class='product_title entry-title balance-text']/text()[not(//h1[@class='product_title entry-title balance-text']/br/following-sibling::text())]",
                   "kwargs": ""
               }, "category1": {
                   "rules": "noHtml noNewLines strip", "xpath": "//nav[@class='woocommerce-breadcrumb']/a[1]/text()",
                   "kwargs": ""
               }, "category2": {
                   "rules": "noHtml noNewLines strip", "xpath": "//nav[@class='woocommerce-breadcrumb']/a[2]/text()",
                   "kwargs": ""
               }, "description": {
                   "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                   "xpath": "//div[@class='product_meta']/preceding-sibling::*", "kwargs": {
                       "multiline": True
                   }
               }, "image_file_name_1": {
                   "rules": "noNewLines strip",
                   "xpath": "//figure[@class='woocommerce-product-gallery__wrapper']/div[1]/a/img/@src", "kwargs": ""
               }, "image_file_name_2": {
                   "rules": "noNewLines strip",
                   "xpath": "//figure[@class='woocommerce-product-gallery__wrapper']/div[2]/a/img/@src", "kwargs": ""
               }, "image_file_name_3": {
                   "rules": "noNewLines strip",
                   "xpath": "//figure[@class='woocommerce-product-gallery__wrapper']/div[3]/a/img/@src", "kwargs": ""
               }, "image_file_name_4": {
                   "rules": "noNewLines strip",
                   "xpath": "//figure[@class='woocommerce-product-gallery__wrapper']/div[4]/a/img/@src", "kwargs": ""
               }, "image_file_name_5": {
                   "rules": "noNewLines strip",
                   "xpath": "//figure[@class='woocommerce-product-gallery__wrapper']/div[5]/a/img/@src", "kwargs": ""
               }
           }, "additional_selectors": {
               "price": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//span[@class='woocommerce-Price-amount amount']/text()"
               }, "category_3": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//nav[@class='woocommerce-breadcrumb']/a[3]/text()"
               }, "category_4": {
                   "index": "0", "rules": "noHtml noNewLines strip",
                   "xpath": "//nav[@class='woocommerce-breadcrumb']/a[4]/text()"
               }
           }
           }
    , 'test_site')
