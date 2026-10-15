from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time


class DannerProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def create_variant_objects(self):

        def get_variant_details(link, size=None, width=None, variant_tree=None):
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

            variant_nt.product_code += f' {width if width else ""} {size if size else ""}'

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
                if size:
                    variant_nt_additional_fields["size"] = size
                if width:
                    variant_nt_additional_fields["width"] = width
                variant_nt.additional = json.dumps(variant_nt_additional_fields)

            variant_nt.images = self.create_variant_images(link)

            # TODO: Implement variant name extracting.
            if not isinstance(variant_nt.name, str):
                variant_nt.name = ""

            return variant_nt

        width = None
        size = None
        if len(self.tree.xpath("//div[@class='field configurable required']")) == 2:
            width_elements = self.tree.xpath("//div[@class='field configurable required' and position()=1]/div/select/option")
            if width_elements:
                width = [e.text for e in width_elements[1:]]

            size_elements = self.tree.xpath("//div[@class='field configurable required' and position()=2]/div/select/option")
            if size_elements:
                size = [e.text for e in size_elements[1:]]
                size = list(filter(lambda s: not s.endswith('(Out of Stock)'), size))

        if len(self.tree.xpath("//div[@class='field configurable required']")) == 1:
            size_elements = self.tree.xpath(
                "//div[@class='field configurable required' and position()=1]/div/select/option")
            if size_elements:
                size = [e.text for e in size_elements[1:]]
                size = list(filter(lambda s: not s.endswith('(Out of Stock)'), size))

        return_list = []
        if width:
            for width in width:
                for size in size:
                    variant = get_variant_details(self.url, size, width)
                    return_list.append(variant)
        else:
            if size:
                for size in size:
                    variant = get_variant_details(self.url, size)
                    return_list.append(variant)
            else:
                return_list.append(get_variant_details(self.url))

        return return_list

if __name__ == '__main__':
    import scraper.http_tools

    #url = 'https://global.danner.com/men/hike/mountain-600-4-5-gray.html'
    #url = 'https://global.danner.com/men/footbeds/dxt-comfort-footbed.html'
    url = 'https://global.danner.com/men/footbeds/airthotic-m.html'
    http_tools = scraper.http_tools.HttpTools()

    l = DannerProductExtractor(http_tools)
    config = {
        "variant_settings": {
            "rules": "noHtml noNewLines strip", "xpath": "//select[@id='attribute592']/option[position()>1]",
            "product_code": "//td[@data-th='Style']/text()"
        }, "product_selectors": {
            "name": {
                "rules": "noHtml noNewLines strip",
                "xpath": "//div[@class='product-info-top']//h1[@class='page-title']/span/text()", "kwargs": ""
            }, "category1": {
                "rules": "noHtml noNewLines strip", "xpath": "//ul[@class='items']/li[2]/a/text()", "kwargs": ""
            }, "category2": {
                "rules": "noHtml noNewLines strip", "xpath": "//ul[@class='items']/li[3]/a/text()", "kwargs": ""
            }, "description": [{
                "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                "xpath": "//div[@class='product attribute description']", "kwargs": {
                    "multiline": True
                }
            }, {
                "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                "xpath": "//div[@class='features-callout-container']", "kwargs": {
                    "multiline": True
                }
            }], "image_file_name_1": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='slick-list']//div[@class='slick-track']/div[1]//img/@src", "kwargs": ""
            }, "image_file_name_2": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='slick-list']//div[@class='slick-track']/div[2]//img/@src", "kwargs": ""
            }, "image_file_name_3": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='slick-list']//div[@class='slick-track']/div[3]//img/@src", "kwargs": ""
            }, "image_file_name_4": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='slick-list']//div[@class='slick-track']/div[4]//img/@src", "kwargs": ""
            }, "image_file_name_5": {
                "rules": "noNewLines strip",
                "xpath": "//div[@class='slick-list']//div[@class='slick-track']/div[5]//img/@src", "kwargs": ""
            }
        }, "additional_selectors": {
            "color": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Color']/text()"
            }, "liner": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Liner']/text()"
            }, "shank": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Shank']/text()"
            }, "height": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Height']/text()"
            }, "lining": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Lining']/text()"
            }, "weight": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Weight']/text()"
            }, "footbed": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Footbed']/text()"
            }, "outsole": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Outsole']/text()"
            }, "last_type": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Last Type']/text()"
            }, "insulation": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Insulation']/text()"
            }, "recraftable": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Recraftable']/text()"
            }, "sub_heading": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//div[@class='product-info-top']//h4[@class='subtitle']/text()"
            }, "manufacturing": {
                "index": "0", "rules": "noHtml noNewLines strip", "xpath": "//td[@data-th='Manufacturing']/text()"
            }
        }
    }
    html, _, _ = http_tools.get_page_html(url, use_selenium=True)
    l.run(url, html, config, 'ws')
