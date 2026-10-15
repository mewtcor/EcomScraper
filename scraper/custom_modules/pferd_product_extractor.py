
import collections
import json
import re
import sys
import urllib.parse
import xml.parsers.expat

import htmlmin as htmlmin
import lxml.html
import lxml.html.clean as clean
from bs4 import BeautifulSoup
from scraper import logger
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.select import Select
import time
import selenium.common.exceptions


class PfreadProductExtractor:
    def __init__(self, http_tools):
        self.http_tools = http_tools


    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.__build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        #custom

        products = []
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--window-size=1920x1080")
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument(
            "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/74.0.3729.169 Safari/537.36")

        cur_webdriver = webdriver.Chrome(executable_path="bin/chromedriver", chrome_options=chrome_options,
                                         service_args=["--verbose", "--log-path=/tmp/chromedriver.log"])
        cur_webdriver.get(url)
        variant_elements = cur_webdriver.find_elements_by_class_name('_itmspec_opt')
        if variant_elements:
            wheel_size_element = Select(variant_elements[0])
            wheel_sizes = [option.text for option in wheel_size_element.options[1:]]
            for wheel_size in wheel_sizes:
                variant_elements = cur_webdriver.find_elements_by_class_name('_itmspec_opt')
                wheel_size_element = Select(variant_elements[0])

                try:
                    wheel_size_element.select_by_visible_text(wheel_size)
                except selenium.common.exceptions.NoSuchElementException:
                    continue

                time.sleep(15)

                self.page_html = cur_webdriver.page_source
                self.tree = self.__build_tree()
                product = self.__create_product_object()
                products.append(product)

                variant_elements = cur_webdriver.find_elements_by_class_name('_itmspec_opt')
                if len(variant_elements) > 1:
                    thickness_element = Select(variant_elements[1])
                    thickneses = [option.text for option in thickness_element.options]
                    for thickness in thickneses:
                        variant_elements = cur_webdriver.find_elements_by_class_name('_itmspec_opt')
                        thickness_element = Select(variant_elements[1])

                        try:
                            thickness_element.select_by_visible_text(thickness)
                        except selenium.common.exceptions.NoSuchElementException:
                            continue

                        time.sleep(15)

                        self.page_html = cur_webdriver.page_source
                        self.tree = self.__build_tree()
                        product = self.__create_product_object()
                        products.append(product)
        else:
            self.page_html = cur_webdriver.page_source
            self.tree = self.__build_tree()
            product = self.__create_product_object()
            products.append(product)

        return products

    def __build_tree(self):
        try:
            return lxml.html.fromstring(self.page_html, base_url=self.url)
        except Exception as e:
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, f'Problem building element tree. URL:{self.url}', self.website_name)
            raise e

    def __create_product_object(self):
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

        product_named_tuple.variants = self.__create_variant_objects()

        return product_named_tuple

    def __apply_many_selectors(self, product_field_configs):
        selector_result = ''

        #TODO:deprecated
        #one config
        if type(product_field_configs) == dict:
            return self.__selector(product_field_configs['xpath'], product_field_configs['rules'], **product_field_configs['kwargs'] or {})

        #array product field configs
        results = ''
        for filed_config in product_field_configs:
            selector_result = self.__selector(filed_config['xpath'],filed_config['rules'], **filed_config['kwargs'] or {})

            if selector_result:
                results += selector_result + '\n'

        return results

    def __selector(self, sel, rules, **kwargs):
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
            if not multiline:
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
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, 'Selector hit nothing. Check Validity',
                                  self.website_name)
            return ""

    def __create_output_item(self, selector_object, rules):

        if not (type(selector_object) == lxml.etree._ElementUnicodeResult):
            selector_object = cssselector_to_text(selector_object)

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

    def __create_variant_objects(self):

        def get_variant_details(link, variant_tree=None):
            variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
            variant_nt.url = link
            variant_nt.option_type = 'S'  # This is not platform agnostic

            if self.json_cfg.get('variant_settings') and self.json_cfg.get('variant_settings').get('product_code'):
                variant_nt.product_code = self.__selector(self.json_cfg['variant_settings']['product_code'],
                                                   self.json_cfg['variant_settings']['rules'],
                                                   input_tree=variant_tree,
                                                   **self.json_cfg['variant_settings'].get('kwargs', {}) or {})
            else:
                variant_nt.product_code = None

            if variant_nt.product_code:
                pass

            # TODO: Proper formatting of json
            variant_nt_additional_fields = {}
            for additional_selector in self.json_cfg.get('additional_selectors', {}):
                variant_nt_additional_fields[additional_selector] = self.__selector(
                    self.json_cfg['additional_selectors'][additional_selector]['xpath'],
                    self.json_cfg['additional_selectors'][additional_selector]['rules'],
                    input_tree=variant_tree,
                    index=self.json_cfg['additional_selectors'][additional_selector]['index'],
                    **self.json_cfg['additional_selectors'][additional_selector].get('kwargs', {}) or {})

            if not variant_nt_additional_fields:
                variant_nt.additional = None
            else:
                variant_nt.additional = json.dumps(variant_nt_additional_fields)

            variant_nt.images = self.__create_variant_images(link)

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

    def __create_variant_images(self, link):
        # TODO: Handle multiple
        return [self.__image_capture(self.json_cfg['product_selectors']['image_file_name_1'],
                             path="{0.scheme}://{0.netloc}/".format(urllib.parse.urlsplit(link)))]

    def __image_capture(self, image_cfg, index=0, path=''):
        image_selector = image_cfg['xpath']
        element = self.tree.xpath(image_selector)
        if not len(element):
            return ""

        img_url = element[index]
        if not str(img_url).startswith("http"):
            img_src = urllib.parse.urljoin(path, img_url)
        else:
            img_src = img_url

        if 'replaceSrc' in image_cfg['rules']:
            kwargs = image_cfg['kwargs']
            img_src = img_src.replace(kwargs.get('old'), kwargs.get('new'))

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

