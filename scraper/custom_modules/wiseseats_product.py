import collections
import json
import time

import lxml.html.clean as clean
import re

from scraper.products_extractor import ProductsExtractor


class WiseseatsProductExtractor(ProductsExtractor):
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
        base_product = self.create_product_object()
        # base_product_code = base_product.variants[0].product_code
        base_product_code = cur_webdriver.find_elements_by_xpath("//script[contains(.,'sku') and contains(.,'var meta = ')]")[0].get_attribute("innerHTML")
        base_product_code = json.loads(base_product_code.split('meta = ')[2].split(';')[0])
        product_codes = [item['sku'] for item in base_product_code['product']['variants']]

        if not product_codes:
            base_product.variants[0].product_code = base_product.name
        else:
            if product_codes[0] == "" or product_codes[0]== None:
                for i in range(len(product_codes)):
                    product_codes[i] = re.findall(r'\w*\d\w?[-\w]*', base_product.name)[0]
            base_product.variants[0].product_code = product_codes[0]

        option_elemnts = cur_webdriver.find_elements_by_xpath(
            "//select[@class='single-option-selector single-option-selector-product-template product-form__input']/option")
        variants = []
        for option_elem in option_elemnts:
            option_elem.click()
            time.sleep(3)
            img_elems = cur_webdriver.find_elements_by_xpath(
                "//a[@class='text-link product-single__thumbnail product-single__thumbnail--product-template active-thumb']")
            if img_elems:
                img_url = img_elems[0].get_attribute('href')
            else:
                img_elems = cur_webdriver.find_elements_by_xpath("//meta[@itemprop='image']")
                if img_elems:
                    img_url = img_elems[0].get_attribute('content')
                    img_url = img_url.replace('//', 'https://')

            variants.append({"color": option_elem.text, "image": img_url})

        if variants:
            base_product.variants = []
            if variants[0]["color"].split('-')[0].split(' ')[-1] == product_codes[0]:
                for variant in variants:
                    variant_sku = variant["color"].split('-')[0].split(' ')[-1] + '_' + variant["color"].split('-')[1].split(' ')[0]
                    additional = {"option": variant["color"]}
                    base_product.variants.append(
                        self.get_variant_details(url, variant_sku, additional, variant["image"]))
            else:

                for i in range(len(variants)):
                    color_number = variants[i]["color"].split('-')[1].replace('-', '') if '-' in variants[i]["color"] else variants[i][
                        "color"].replace('"', '').replace(' ', '_')
                    variant_sku = f"{product_codes[i]}"
                    additional = {"option": variants[i]["color"]}
                    base_product.variants.append(self.get_variant_details(url, variant_sku, additional, variants[i]["image"]))

        return base_product

    def get_variant_details(self, link, sku, additional, image_url):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = link
        variant_nt.option_type = 'S'  # This is not platform agnostic
        variant_nt.product_code = sku
        variant_nt.additional = json.dumps(additional)

        variant_nt.images = [image_url]

        # TODO: Implement variant name extracting.
        if not isinstance(variant_nt.name, str):
            variant_nt.name = ""

        return variant_nt


if __name__ == '__main__':
    import scraper.http_tools

    url1 = 'https://wiseseats.com/collections/premier-pontoon-furniture/products/3009-premier-pontoon-arm-rest-left-radius?variant=32062709399617'
    url2 = 'https://wiseseats.com/collections/marine-accessories/products/101-the-plank-boat-trailer-walkway'
    url3 = 'https://wiseseats.com/collections/fold-down-seats/products/wise-3058-husky-pro-big-man-fishing-seat'
    url4 = 'https://wiseseats.com/collections/pontoon-accessories/products/3070-710-pontoon-party-platter'
    url5 = 'https://wiseseats.com/collections/bucket-seats/products/3125-tellico-premium-bucket-chair-recliner'
    url6 = 'https://wiseseats.com/collections/rod-tenders/products/6013-side-mount-bracket-for-wise-rod-tender'
    url7 = 'https://wiseseats.com/collections/captains-chairs/products/8wd007-6-710-deluxe-pilot-chair-cushions-w-adjustable-pedestal-seat-slide-mount'
    url8 = 'https://wiseseats.com/collections/material-handling-seats/products/wise-industrial-wm1268-1-yale-style-universal-molded-seat-assembly'
    url9 = 'https://wiseseats.com/collections/new-items-for-2020/products/genesis-luxury-helm'
    url10= 'https://wiseseats.com/collections/rod-tenders/products/6040-wise-rod-tender-w-flush-mount-twin-pack'
    ht = scraper.http_tools.HttpTools()
    ps, _, _ = ht.get_page_html(url10, use_selenium=True)

    xe = WiseseatsProductExtractor(ht)
    xe.run(url10, ps,
           {
               "variant_settings": {
                   "rules": "noHtml noNewLines strip", "xpath": "//script[contains(.,'sku') and position()=1]",
                   "kwargs": {
                       "regex": "-.*"
                   }, "product_code": "substring-before(substring-after(./text(),'sku\":\"'),'\"')"
               }, "product_selectors": {
               "name": [{
                   "rules": "noHtml noNewLines strip", "xpath": "//h1[@class='product-single__title']/text()",
                   "kwargs": ""
               }], "category1": {
                   "rules": "noHtml noNewLines strip",
                   "xpath": "substring-after(//div[@class='text-center return-link-wrapper']/a,'Back to ')",
                   "kwargs": ""
               }, "description": [{
                   "rules": "noHtml noNewLines strip", "xpath": "//meta[@name='description']/@content", "kwargs": ""
               }], "image_file_name_1": {
                   "rules": "noHtml noNewLines strip replaceSrc",
                   "xpath": "//div[@class='grid__item product-single__photos medium-up--one-half']/div[position()=1]//img[position()=1]/@src",
                   "kwargs": {
                       "new": "1024x1024", "old": "300x300"
                   }
               }, "image_file_name_2": {
                   "rules": "noHtml noNewLines strip replaceSrc",
                   "xpath": "//div[@class='grid__item product-single__photos medium-up--one-half']/div[position()=2]//img[position()=1]/@src",
                   "kwargs": {
                       "new": "1024x1024", "old": "300x300"
                   }
               }, "image_file_name_3": {
                   "rules": "noHtml noNewLines strip replaceSrc",
                   "xpath": "//div[@class='grid__item product-single__photos medium-up--one-half']/div[position()=3]//img[position()=1]/@src",
                   "kwargs": {
                       "new": "1024x1024", "old": "300x300"
                   }
               }, "image_file_name_4": {
                   "rules": "noHtml noNewLines strip replaceSrc",
                   "xpath": "//div[@class='grid__item product-single__photos medium-up--one-half']/div[position()=4]//img[position()=1]/@src",
                   "kwargs": {
                       "new": "1024x1024", "old": "300x300"
                   }
               }, "image_file_name_5": {
                   "rules": "noHtml noNewLines strip replaceSrc",
                   "xpath": "//div[@class='grid__item product-single__photos medium-up--one-half']/div[position()=5]//img[position()=1]/@src",
                   "kwargs": {
                       "new": "1024x1024", "old": "300x300"
                   }
               }
           }, "additional_selectors": {
               "variant_name": {
                   "index": 0, "rules": "noHtml noNewLines strip", "xpath": ""
               }
           }
           }
           , 'test_site')
