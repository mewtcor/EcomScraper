import collections
import time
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
import selenium.common.exceptions


class Os1stProductsExtractor:
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def __build_tree(self):
        try:
            return lxml.html.fromstring(self.page_html, base_url=self.url)
        except Exception as e:
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, f'Problem building element tree. URL:{self.url}', self.website_name)
            raise e

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.__build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        return self.__create_product_object()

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
            logger.log_to_console(logger.ERROR, 'PRODUCT_EXTRACTOR', -1, 'Selector hit nothing. Check Validity',
                                  self.website_name)
            return ""

    def __create_output_item(self, selector_object, rules):

        if not (type(selector_object) == lxml.etree._ElementUnicodeResult):
            selector_object = cssselector_to_text(selector_object)

        if 'cleanProductCode' in rules:
            selector_object = ''.join(e for e in selector_object if e.isalnum())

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

        def get_variant_details(link, variant_tree=None, specific_product_code_xpath=None):
            variant_nt = collections.namedtuple('variants', 'option_type, product_code, additional, url, images, name')
            variant_nt.url = link
            variant_nt.option_type = 'S'  # This is not platform agnostic

            if self.json_cfg.get('variant_settings') and self.json_cfg.get('variant_settings').get('product_code'):
                rules = self.json_cfg['variant_settings']['rules']
                rules += ' cleanProductCode'

                if specific_product_code_xpath:
                    variant_nt.product_code = self.__selector(specific_product_code_xpath,
                                                   rules,
                                                   input_tree=variant_tree,
                                                   **self.json_cfg['variant_settings'].get('kwargs', {}) or {})
                else:
                    variant_nt.product_code = self.__selector(self.json_cfg['variant_settings']['product_code'],
                                                              rules,
                                                              input_tree=variant_tree,
                                                              **self.json_cfg['variant_settings'].get('kwargs',
                                                                                                      {}) or {})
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

        return_list = []

        # custom
        def get_combinations(option_set_rows: list, combinations=[], row_index=0, combination_row=[]):
            option_set_row = option_set_rows[row_index]
            for i in range(len(option_set_row)):
                combination_row.append(option_set_row[i])
                if row_index < len(option_set_rows) - 1:
                    get_combinations(option_set_rows, combinations, row_index + 1, combination_row)
                else:
                    combinations.append(combination_row.copy())
                combination_row.pop()

            return combinations

        def set_combination(combination, current_webdriver):
            option_sets_div = current_webdriver.find_elements_by_xpath("//div[@class='option-selectors']/div")
            if option_sets_div:
                for index_option_set, option_set_div in enumerate(option_sets_div):
                    try:
                        select = option_set_div.find_element_by_tag_name('ul')
                        options = select.find_elements_by_tag_name('li')
                    except selenium.common.exceptions.NoSuchElementException:
                        select = option_set_div.find_element_by_tag_name('select')
                        options = select.find_elements_by_tag_name('option')
                    for index_option, option in enumerate(options):
                        if index_option == combination[index_option_set]:
                            option.click()
                            time.sleep(3)

        variant_div = self.http_tools.dynamic_scraper.current_webdriver.find_elements_by_xpath("//div[@class='option-selectors']/div")
        if variant_div:
            variant_rows = []
            for variant_div in variant_div:
                try:
                    select = variant_div.find_element_by_tag_name('ul')
                    options = select.find_elements_by_tag_name('li')
                except selenium.common.exceptions.NoSuchElementException:
                    select = variant_div.find_element_by_tag_name('select')
                    options = select.find_elements_by_tag_name('option')

                option_rows = []
                for index, option in enumerate(options):
                    option_rows.append(index)
                variant_rows.append(option_rows)

            combinations = get_combinations(variant_rows)

            time.sleep(10)
            adv = self.http_tools.dynamic_scraper.current_webdriver.find_elements_by_class_name('ctct-X')
            if adv:
                adv[0].click()

            for combination in combinations:
                print(f'Use combination {combination}')
                set_combination(combination, self.http_tools.dynamic_scraper.current_webdriver)
                self.page_html = self.http_tools.dynamic_scraper.current_webdriver.page_source
                self.tree = self.__build_tree()
                return_list.append(get_variant_details(self.url))
                print(f'find SKU: {self.http_tools.dynamic_scraper.current_webdriver.find_elements_by_class_name("sku__value")[0].text}')
        else:
            return_list= [get_variant_details(self.url)]

        return return_list

    def __create_variant_images(self, link):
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

