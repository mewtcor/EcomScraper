"""
EcomScraper is used to scrape information from a pre existing list of URLS. EcomScraper follows a simple pattern.

1. Load URL text into an element tree
2. Apply XPATH selectors to obtain the desired information from the tree and store as variables
3. Apply basic formatting rules to the selector variables
4. Capture relevant images using src values extracted from the tree

"""

import collections
import json
import re
import sys
import urllib.parse
import xml.parsers.expat
import importlib
import htmlmin as htmlmin
import lxml.html
import lxml.html.clean as clean
from bs4 import BeautifulSoup
from scraper import logger
import scraper.custom_modules.owlee_product_extractor
from scraper.custom_modules.pferd_product_extractor import PfreadProductExtractor
from scraper.custom_modules.saftechinc_product import SaftechincProductsExtractor
from scraper.custom_modules.northasg_product_extractor import NorthasgProductsExtractor
from scraper.custom_modules.gentex_product import GentexProductsExtractor
from scraper.custom_modules.os1st_product import Os1stProductsExtractor


#run custom modules
def start_extract(url, page_html, json_cfg, website_name, custom_module=None, http_tools=None):
    custom_module = custom_module or json_cfg.get('custom_module')
    product_extrcator = ProductsExtractor()

    if custom_module == 'WebscraperProductExtractor':
        from scraper.custom_modules.webscraper_product import WebscraperProductExtractor
        product_extrcator = WebscraperProductExtractor(http_tools)

    if custom_module == 'owlee_product_extractor':
        product_extrcator = scraper.custom_modules.owlee_product_extractor.OwleeProductExtractor(http_tools)

    if custom_module == 'PfreadProductExtractor':
        product_extrcator = PfreadProductExtractor(http_tools)

    if custom_module == 'saftechinc_product':
        product_extrcator = SaftechincProductsExtractor()

    if custom_module == 'northasg_product':
        product_extrcator = NorthasgProductsExtractor(http_tools)

    if custom_module == 'GentexProductsExtractor':
        product_extrcator = GentexProductsExtractor(http_tools)

    if custom_module == 'Os1stProductsExtractor':
        product_extrcator = Os1stProductsExtractor(http_tools)

    if custom_module == 'FuelbeltProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.fuelbelt_product',
                                                      'scraper/custom_modules/fuelbelt_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.FuelbeltProductExtractor(http_tools)

    if custom_module == 'VespolProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.vespol_product_extractor',
                                                      'scraper/custom_modules/vespol_product_extractor.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.VespolProductExtractor()

    if custom_module == 'OxtoolsProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.oxtools_product_extractor',
                                                      'scraper/custom_modules/oxtools_product_extractor.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.OxtoolsProductExtractor(http_tools)

    if custom_module == 'BalegaProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.balega_product_extractor',
                                                      'scraper/custom_modules/balega_product_extractor.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.BalegaProductExtractor(http_tools)

    if custom_module == 'LaurajanelleProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.laurajanelle_product',
                                                      'scraper/custom_modules/laurajanelle_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.LaurajanelleProductExtractor(http_tools)

    if custom_module == 'XooparProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.xoopar_product_extractor',
                                                      'scraper/custom_modules/xoopar_product_extractor.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.XooparProductExtractor(http_tools)

    if custom_module == 'GreenstapwareProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.greenstapware_product',
                                                      'scraper/custom_modules/greenstapware_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.GreenstapwareProductExtractor(http_tools)

    if custom_module == 'UnitedProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.united_product',
                                                      'scraper/custom_modules/united_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.UnitedProductExtractor(http_tools)

    if custom_module == 'BatesfootProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.batesfoot_product',
                                                      'scraper/custom_modules/batesfoot_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.BatesfootProductExtractor(http_tools)

    if custom_module == 'DannerProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.danner_product',
                                                      'scraper/custom_modules/danner_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.DannerProductExtractor(http_tools)

    if custom_module == 'DrivemedicalProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.drivemedical_product',
                                                      'scraper/custom_modules/drivemedical_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.DrivemedicalProductExtractor(http_tools)

    if custom_module == 'HoneywellProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.honeywell_sensors_product',
                                                      'scraper/custom_modules/honeywell_sensors_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.HoneywellProductExtractor(http_tools)

    if custom_module == 'KoandailyProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.koandaily_product',
                                                      'scraper/custom_modules/koandaily_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.KoandailyProductExtractor(http_tools)

    if custom_module == 'WhitelineModProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.whitelinemod_product',
                                                      'scraper/custom_modules/whitelinemod_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.WhitelineModProductExtractor(http_tools)

    if custom_module == 'CaneLineProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.cane_line_product',
                                                      'scraper/custom_modules/cane_line_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.CaneLineProductExtractor(http_tools)

    if custom_module == 'WiseseatsProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.wiseseats_product',
                                                      'scraper/custom_modules/wiseseats_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.WiseseatsProductExtractor(http_tools)

    if custom_module == 'ClarkemfgProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.clarkemfg_product',
                                                      'scraper/custom_modules/clarkemfg_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.ClarkemfgProductExtractor(http_tools)

    if custom_module == 'AcerbisusaProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.acerbisusa_product',
                                                      'scraper/custom_modules/acerbisusa_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.AcerbisusaProductExtractor(http_tools)

    if custom_module == 'BeefeaterProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.beefeater_product',
                                                      'scraper/custom_modules/beefeater_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.BeefeaterProductExtractor(http_tools)

    if custom_module == 'SuryaProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.surya_product',
                                                      'scraper/custom_modules/surya_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.SuryaProductExtractor(http_tools)

    if custom_module == 'WilliamsSonomaHomeProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.williams_sonoma_home_product',
                                                      'scraper/custom_modules/williams_sonoma_home_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.WilliamsSonomaHomeProduct(http_tools)

    if custom_module == 'TrailtankExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.trailtank_product',
                                                      'scraper/custom_modules/trailtank_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.TrailtankExtractor(http_tools)

    if custom_module == 'BerneProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.berne_direct_product',
                                                      'scraper/custom_modules/berne_direct_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.BerneProductExtractor(http_tools)

    if custom_module == 'EastmanstringsProductExtractor':
        spec = importlib.util.spec_from_file_location('scraper.custom_modules.eastmanstrings_product',
                                                      'scraper/custom_modules/eastmanstrings_product.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        product_extrcator = module.EastmanstringsProductExtractor(http_tools)

    return product_extrcator.run(url, page_html, json_cfg, website_name)


class ProductsExtractor:

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        return self.create_product_object()

    def build_tree(self):
        try:
            return lxml.html.fromstring(self.page_html, base_url=self.url)
        except Exception as e:
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, f'Problem building element tree. URL:{self.url}', self.website_name)
            raise e

    def create_product_object(self):
        product_named_tuple = collections.namedtuple('product', 'name, description, category1, category2,'
                                                                ' supplier_name, url, variants')

        product_named_tuple.name = self.__apply_many_selectors(self.json_cfg['product_selectors']['name'])

        product_named_tuple.description = self.__apply_many_selectors(self.json_cfg['product_selectors']['description'])

        product_named_tuple.category1 = self.__apply_many_selectors(self.json_cfg['product_selectors']['category1'])

        if self.json_cfg.get('product_selectors').get('category2'):
            product_named_tuple.category2 = self.__apply_many_selectors(self.json_cfg['product_selectors']['category2'])
        else:
            product_named_tuple.category2 = None

        if 'supplier_name' in self.json_cfg['product_selectors']:
            product_named_tuple.supplier_name = self.json_cfg['product_selectors']['supplier_name']

        product_named_tuple.url = self.url

        product_named_tuple.variants = self.create_variant_objects()

        return product_named_tuple

    def __apply_many_selectors(self, product_field_configs):
        selector_result = ''

        #TODO:deprecated
        #one config
        if type(product_field_configs) == dict:
            return self.selector(product_field_configs['xpath'], product_field_configs['rules'], **product_field_configs['kwargs'] or {})

        #array product field configs
        results = ''
        for filed_config in product_field_configs:
            selector_result = self.selector(filed_config['xpath'], filed_config['rules'], **filed_config['kwargs'] or {})

            if selector_result:
                results += selector_result + '\n'

        return results

    def selector(self, sel, rules, **kwargs):
        try:
            index = int(kwargs.get('index', 0))
        except ValueError:
            index = 0

        input_tree = kwargs.get('input_tree', None)
        regex = kwargs.get('regex', None)
        multiline = kwargs.get('multiline', None)

        if input_tree is None:
            tree = self.tree
        else:
            tree = input_tree

        try:

            element = tree.xpath(sel)

            if not multiline and not isinstance(element, lxml.etree._ElementUnicodeResult):
                element = element[index]

            logger.log_to_console(logger.DEBUG, 'PRODUCT_EXTRACTOR', -1, f'Raw xpath "{sel}": {element}', self.website_name)

            if multiline:
                output_string = ''
                for elem in element:
                    output_string += self.__create_output_item(elem, rules)
            else:
                output_string = self.__create_output_item(element, rules)

            if regex:
                regex = re.compile(regex, re.UNICODE)
                output_string = re.sub(regex, '', output_string)

            return output_string

        except Exception as e:
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, f'Selector {sel} hit nothing. Check Validity. '
                                                                         f'Url: {self.url}',
                                  self.website_name)
            return ""

    def clean_product_code(self, code):
        code = str(code)
        return ''.join(e for e in code if e.isalnum() or e == '-' or e == '/')

    def clean_additional_name(self, name):
        return ''.join(e for e in name if e.isdigit() or e == '-' or e == '_' or e.isalpha())

    def __create_output_item(self, selector_object, rules):

        if not (type(selector_object) == lxml.etree._ElementUnicodeResult):
            selector_object = cssselector_to_text(selector_object)

        if 'cleanProductCode' in rules:
            selector_object = self.clean_product_code(selector_object)

        if 'cleanTags' in rules:
            selector_object = self.cleaner.clean_html(selector_object)
            selector_object = prettify_description(selector_object)

        if 'noNewLines' in rules:
            selector_object = selector_object.replace('\n', '').replace('\r', '').replace('\r\n', '')
            selector_object = re.sub('\s+', ' ', selector_object).strip()

        if 'strip' in rules:
            selector_object = selector_object.strip()

        if 'cleanStyle' in rules:
            selector_object = re.sub('style="([^"]*)"', '', selector_object).replace(' >', '>')

        if 'cleanTables' in rules:
            selector_object = re.sub('<table.+?<\/table>', '', selector_object).replace(' >', '>')

        return str(selector_object)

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

        if self.json_cfg.get('variant_settings'):
            return_list = []
            # Use to select wrapper for each element E.G Product card
            variant_list = self.__variant_selector(self.json_cfg['variant_settings']['xpath'])
            for variant in variant_list:
                return_list.append(get_variant_details(self.url, variant))
            return return_list
        else:
            return [get_variant_details(self.url)]

    def create_variant_images(self, link):
        # TODO: Handle multiple
        images = []
        image_count = 1
        while image_count <= 5:
            if f'image_file_name_{image_count}' in self.json_cfg['product_selectors']:
                image_src = self.__image_capture(self.json_cfg['product_selectors'][f'image_file_name_{image_count}'],
                             path="{0.scheme}://{0.netloc}/".format(urllib.parse.urlsplit(link)))
                if image_src:
                    images.append(str(image_src))

            else:
                break

            image_count += 1

        return images

    def __image_capture(self, image_cfg, index=0, path=''):
        image_selector = image_cfg['xpath']
        element = self.tree.xpath(image_selector)
        if not len(element):
            return ""

        if isinstance(element, list):
            img_url = element[index]
        else:
            img_url = str(element)

        if not str(img_url).startswith("http"):
            img_src = urllib.parse.urljoin(path, img_url)
        else:
            img_src = img_url

        if 'replaceSrc' in image_cfg['rules']:
            kwargs = image_cfg['kwargs']
            img_src = img_src.replace(kwargs.get('old'), kwargs.get('new'))

        if 'removeUrlParams' in image_cfg['rules']:
            img_src = img_src.split('?')[0]

        return img_src

    def __variant_selector(self, sel):

        try:
            return self.tree.xpath(sel)
        except Exception as e:
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, f'Selector {sel} hit nothing. Check Validity.',
                                  self.website_name)
            return None


def cssselector_to_text(selector_object):
    selector_object = str(lxml.html.tostring(selector_object, encoding='utf-8'), encoding='utf-8')
    return convert_ascii(selector_object)

def convert_ascii(s):
    pattern = "&#\d{1,};"
    match_list = re.findall(pattern, s)
    match_list = list(set(match_list))

    for matches in match_list:
        print(f"Replacing {matches}", file=sys.stderr, end=" ")
        replace_value = un_escape(matches)
        print(f"With {replace_value}", file=sys.stderr)

        s = s.replace(matches, replace_value)

    return s


def un_escape(s):
    """Copied from http://wiki.python.org/moin/EscapingXml"""

    char_list = []

    p = xml.parsers.expat.ParserCreate("utf-8")
    p.buffer_text = True
    p.CharacterDataHandler = char_list.append

    # parse the data wrapped in a dummy element
    # (needed so the "document" is well-formed)
    p.Parse("<e>", 0)
    p.Parse(s, 0)
    p.Parse("</e>", 1)

    # join the extracted strings and return
    es = ""
    return es.join(char_list)


def prettify_string(string):
    if string is None or not (string.strip()):
        return ""

    rez = string.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    rez = rez.replace('™', '').replace('®', '').replace('—', '-')
    return rez


def prettify_description(html_code):
    if not html_code:
        return ''

    if 'iframe' in html_code:
        pass

    soup = BeautifulSoup(html_code, "html.parser")

    # Removing unwanted tags but saving their content
    for e in soup.find_all(True):
        if e.name in ['style', 'div', 'span']:  # 'a' ?
            e.replaceWithChildren()

    # Removing all attributes and all unwanted tags
    for e in soup.find_all(True):
        e.attrs = {}

        if e.name not in ['p', 'b', 'em', 'i', 'h1', 'h2', 'h3', 'h4', 'li', 'ul', 'ol', 'sup', 'sub', 'strong', 'br', 'hr']:
            e.replaceWith('')


    rez = soup.prettify()
    rez = prettify_string(htmlmin.minify(rez, remove_comments=True, remove_empty_space=True))
    return rez

