from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json


class VespolProductExtractor(ProductsExtractor):
    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        products = []
        rows = self.tree.findall('.//table')[0].findall('tr')
        category_name = rows[2].findall('.//strong')[0].text
        category_image_url = ''
        index = 3
        while True:
            if len(rows) <= index:
                break
            product_name_elems = rows[index].xpath('.//*[@class="producthead"]')
            if not product_name_elems:
                images = rows[index].findall('.//img')
                if images:
                    if not images[0].attrib['alt'] == 'pdf download':
                        category_image_url = f'http://www.vespol.com/{images[0].attrib["src"]}'

                index += 1
                continue

            product_name = product_name_elems[0].text
            product_description_elements = rows[index].xpath('.//*[@class="pagetext"]')
            product_description = ''
            if product_description_elements:
                product_description = product_description_elements[0].text

            index += 1

            image_url = ''
            images = rows[index].findall('.//img')
            if images:
                if not images[0].attrib['alt'] == 'pdf download':
                    image_url = f'http://www.vespol.com/{images[0].attrib["src"]}'

            variants_table = rows[index].findall('.//table')
            variants_rows = []
            if variants_table:
                variants_rows = variants_table[0].findall('.//tr')

            if not image_url and category_image_url:
                image_url = category_image_url

            if product_name:
                products.append(self.create_product_object(product_name, product_description, category_name, image_url,
                                                           variants_rows))

        return products

    def create_product_object(self, name, description, category1, image_url, variants_rows):
        product_named_tuple = collections.namedtuple('product', 'name, description, category1, category2, category3,'
                                                                ' supplier_name, url, variants')

        product_named_tuple.name = name

        product_named_tuple.description = description

        product_named_tuple.category1 = category1

        product_named_tuple.category2 = ''

        product_named_tuple.category3 = ''

        images = []
        if image_url:
            images.append(image_url)

        if 'supplier_name' in self.json_cfg['product_selectors']:
            product_named_tuple.supplier_name = self.json_cfg['product_selectors']['supplier_name']

        product_named_tuple.url = self.url

        product_named_tuple.variants = list(map(self.create_variant_object, variants_rows[1:]))
        for var in product_named_tuple.variants:
            var.images = images

        return product_named_tuple

    def create_variant_object(self, variant_row):
        variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
        variant_nt.url = self.url
        variant_nt.option_type = 'S'  # This is not platform agnostic

        variant_nt.product_code = variant_row[0].text
        variant_nt.additional = json.dumps({"size": variant_row[1].text, "unit": variant_row[2].text})

        variant_nt.images = []

        variant_nt.name = ""

        return variant_nt

if __name__ == '__main__':
    # for cat, link in a:
    #     print('"http://www.vespol.com' + link.replace('location=', '').replace('\'', '') + '",')
    ex = VespolProductExtractor()
    import requests

    url = 'http://www.vespol.com/slipjoints.htm'#'http://www.vespol.com/alcor.htm'
    ex.run(url, requests.get(url).text, {"product_selectors": {}}, 'vespol')


["\"http://www.vespol.com/alcor.htm\"", "\"http://www.vespol.com/flashguard.htm\"", "\"http://www.vespol.com/polyflash.htm\"", "\"http://www.vespol.com/vesfelt.htm\"", "\"http://www.vespol.com/zinc.htm\"", "\"http://www.vespol.com/leaddpc.htm\"", "\"http://www.vespol.com/polyproof.htm\"", "\"http://www.vespol.com/conform.htm\"", "\"http://www.vespol.com/foamjoint.htm\"", "\"http://www.vespol.com/ridgeflex.htm\"", "\"http://www.vespol.com/polyfilmandhandyrolls.htm\"", "\"http://www.vespol.com/pvcducttape.htm\"", "\"http://www.vespol.com/nities.htm\"", "\"http://www.vespol.com/slipjoints.htm\"", "\"http://www.vespol.com/reflectivefoilinsulation.htm\"", "\"http://www.vespol.com/jointsealers.htm\"", "\"http://www.vespol.com/bitupaintsandcompounds.htm\"", "\"http://www.vespol.com/mortaradditives.htm\"", "\"http://www.vespol.com/willowstimbpres.htm\"", "\"http://www.vespol.com/nonshrinkgrout.htm\"", "\"http://www.vespol.com/concretecuring.htm\"", "\"http://www.vespol.com/floorlevelcompounds.htm\""]
