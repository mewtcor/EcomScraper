import collections
import itertools
import json
import re
from urllib.parse import urljoin

from scraper import logger
from scraper.products_extractor import ProductsExtractor

Variant = collections.namedtuple('variants', 'option_type product_code additional url images name')

# The site has no SKU field; a code is only shown as the start of a title ("FT236 Competition Glass ...").
TITLE_CODE = re.compile(r'^([A-Z]{1,5}-?\d[A-Za-z0-9\-./]*)(?=[\s™®]|$)')
# Products and package options without a code get tmppcode1, tmppcode2, ... in the order they are scraped.
# ponytail: restarts at 1 with each process, so a code is not stable between scrapes; the snapshot is replaced each time.
temp_codes = itertools.count(1)

PACKAGE_CARDS = ('//span[@id="package-options"]/ancestor::div[contains(@class,"container")][1]'
                 '//div[contains(@class,"card-body")][.//h4[contains(@class,"option-title")]]')
PRODUCT_DOCUMENTS = ('//div[@role="complementary"][.//h2[normalize-space()="Product Documents"]]'
                     '//a[contains(@href,"/assets/")]')


class FirstTeamIncProductExtractor(ProductsExtractor):
    """firstteaminc.com: SvelteKit pages; codes are only in titles, options are package cards further down the page."""

    def create_product_object(self):
        canonical = (self.tree.xpath('//link[@rel="canonical"]/@href') or [self.url])[0]
        if canonical.rstrip('/') != self.url.split('?')[0].rstrip('/'):
            # The same product is listed under several categories; only its canonical page is saved.
            logger.log_to_console(logger.INFO, 'PRODUCT_EXTRACTOR', -1,
                                  f'Skipped {self.url}, canonical page is {canonical}', self.website_name)
            return []
        product = super().create_product_object()
        product.images = self.gallery_images()
        product.additional = self.documents(self.tree.xpath(PRODUCT_DOCUMENTS))
        crumbs = self.tree.xpath('//nav[contains(@class,"breadcrumbs")]//li/a[@href!="/"]')
        if len(crumbs) < 2:
            raise ValueError(f'Missing breadcrumb categories: {self.url}')
        # The top menu names categories differently from the breadcrumbs ("Basketball" and "Backboards").
        product.category1, product.category2 = (self.menu_name(crumb) for crumb in crumbs[:2])
        product.category3 = ' '.join(crumbs[2].text_content().split()) if len(crumbs) > 2 else ''
        return product

    def menu_name(self, crumb):
        link = self.tree.xpath('//header//a[@href=$href]', href=crumb.get('href'))
        return ' '.join((link[0] if link else crumb).text_content().split())

    def asset_url(self, src):
        return urljoin(self.url, src).split('?')[0] + '?key=product-photo'

    def gallery_images(self):
        sources = self.tree.xpath('//button[contains(@class,"product-image-container") '
                                  'or contains(@class,"gallery-thumb-btn")]//img/@src')
        return list(dict.fromkeys(self.asset_url(src) for src in sources if '/assets/' in src))

    def documents(self, links):
        """Every document is its own value, keyed by its caption: 'Written Specifications' -> written_specifications."""
        found = {}
        for link in links:
            key = re.sub(r'[^a-z0-9]+', '_', ' '.join(link.text_content().split()).lower()).strip('_')
            if key:
                found.setdefault(key, urljoin(self.url, link.get('href')))
        return found

    def videos(self):
        ids = self.tree.xpath('//div[contains(@class,"video-card-horizontal")]//img/@src')
        ids = dict.fromkeys(match.group(1) for src in ids if (match := re.search(r'/vi/([\w-]+)/', src)))
        return {f'video{number}': f'https://www.youtube.com/watch?v={video_id}'
                for number, video_id in enumerate(ids, 1)}

    def code_or_temp(self, title):
        match = TITLE_CODE.match(title)
        if match:
            return match.group(1)
        code = f'tmppcode{next(temp_codes)}'
        logger.log_to_console(logger.INFO, 'PRODUCT_EXTRACTOR', -1,
                              f'No code shown for "{title}" at {self.url}; temporary code {code}', self.website_name)
        return code

    def create_variant_objects(self):
        title = self.selector('//main//h1/text()', 'noNewLines strip')
        if not title:
            raise ValueError(f'Missing product title: {self.url}')
        stock = self.selector('string(//main//div[@role="alert"][contains(@class,"alert-success") '
                              'or contains(@class,"alert-warning")][1])', 'noNewLines strip')
        shared = {'features': self.selector('//div[@id="features"]//ul', 'cleanTags noNewLines strip'),
                  'stock': stock,
                  **self.videos()}
        cards = self.tree.xpath(PACKAGE_CARDS)

        variants = []
        if TITLE_CODE.match(title) or not cards:
            # The product itself is sold unless it is only a family of packages that have no code of their own.
            variants.append(Variant('S', self.code_or_temp(title), json.dumps(shared), self.url,
                                    [], ''))
        for card in cards:
            name = ' '.join(card.xpath('.//h4[contains(@class,"option-title")]')[0].text_content().split())
            additional = dict(shared, variant_name=name)
            description = self.selector('.//div[contains(@class,"features-badge")]', 'cleanTags noNewLines strip',
                                        input_tree=card)
            if description:
                additional['variant_description'] = description
            additional.update(self.documents(card.xpath('.//div[contains(@class,"actions-column")]'
                                                        '//a[contains(@href,"/assets/")]')))
            images = [self.asset_url(src) for src in card.xpath('.//img/@src')[:1] if '/assets/' in src]
            if images:
                additional['variant_image1'] = images[0]
            variants.append(Variant('S', self.code_or_temp(name), json.dumps(additional), self.url,
                                    [], name))

        # The same code twice on one page can't be told apart; flag it and save neither.
        counts = collections.Counter(variant.product_code for variant in variants)
        for code in [code for code, count in counts.items() if count > 1]:
            logger.log_to_console(logger.WARNING, 'PRODUCT_EXTRACTOR', -1,
                                  f'Code {code} is on {counts[code]} variants at {self.url}; skipped, needs a decision.',
                                  self.website_name)
        return [variant for variant in variants if counts[variant.product_code] == 1]
