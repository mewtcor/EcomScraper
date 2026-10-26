import csv
import io
import os
import re
import traceback
from urllib.parse import urlparse
from tornado import gen, iostream
import tornado.websocket
from tornado.escape import json_decode
from tornado.ioloop import PeriodicCallback
import tempfile
from rest_api.methods import *
from scraper.links_extractor import get_links_from_page
from scraper.products_extractor import start_extract
from scraper.logger import get_recent_logs
from scraper.selector_picker import MAX_PAGE_BYTES, preview_xpath, validate_page_url


class BaseHandler(tornado.web.RequestHandler):

    def data_received(self, chunk):
        pass

    def get_current_user(self):
        if self.get_secure_cookie("user"):
            return True


class IndexPageHandler(BaseHandler):

    def get(self):
        self.set_secure_cookie("user", "admin", httponly=True, samesite='Strict')
        self.xsrf_token
        self.render("index.html")



class RestApiHandler(BaseHandler):

    @property
    def db(self):
        return self.application.db

    def set_default_headers(self):
        self.set_header('Content-Type', 'application/json')




class ScrapeRunsApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self, run_id):
        active = None
        status = self.get_argument("status", None, True)
        if status == 'finished':
            active = False
        if status == 'active':
            active = True

        response, status = yield from api_scrape_runs(self.db, run_id, active,
                                                    summary=self.get_argument('summary', '0') == '1')
        self.set_status(status)
        self.finish(response)

    @gen.coroutine
    @tornado.web.authenticated
    def post(self, run_id):
        data = json_decode(self.request.body)

        if run_id and 'cancel' in data:
            response, status = yield from api_scrape_run_cancel(self.db, run_id)

        else:
            if not 'website_id' in data:
                status = 500
                response = json_encode({'error': 'Required argument is missing or empty: website_id'})
            else:
                website_id = data['website_id']
                response, status = yield from api_start_scrape(self.db, website_id)

        self.set_status(status)
        self.finish(response)


class LogsApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self, run_id):
        #'2018-08-02 15:03:28'
        fromts = self.get_argument("fromts", None, True)
        if fromts:
            fromts = datetime.strptime(fromts, "%Y-%m-%dT%H:%M:%S")

        response, status = yield from api_get_logs(self.db, run_id, fromts)
        self.set_status(status)
        self.finish(response)


class TerminalLogsApiHandler(RestApiHandler):
    @tornado.web.authenticated
    def get(self):
        self.finish(json_encode({'data': get_recent_logs()}))


class LinksApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self, run_id):
        #'2018-08-02 15:03:28'
        fromts = self.get_argument("fromts", None, True)
        if fromts:
            fromts = datetime.strptime(fromts, "%Y-%m-%dT%H:%M:%S")

        response, status = yield from api_get_links(self.db, run_id, fromts)
        self.set_status(status)
        self.finish(response)


class SuppliersApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self):
        response, status = yield from api_suppliers(self.db)
        self.set_status(status)
        self.finish(response)

    @gen.coroutine
    @tornado.web.authenticated
    def post(self):
        data = json_decode(self.request.body)
        if not 'supplier_name' in data:
            status = 500
            response = json_encode({'error': 'Required argument is missing or empty: supplier_name'})
        else:
            response, status = yield from api_add_supplier(self.db, data['supplier_name'])

        self.set_status(status)
        self.finish(response)


class WebsitesApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self):
        response, status = yield from api_suppliers(self.db)
        self.set_status(status)
        self.finish(response)

    @gen.coroutine
    @tornado.web.authenticated
    def post(self):
        data = json_decode(self.request.body)
        error = False

        if not 'website_name' in data:
            status = 500
            response = json_encode({'error': 'Required argument is missing or empty: website_name'})
            error = True

        if not 'supplier_id' in data:
            status = 500
            response = json_encode({'error': 'Required argument is missing or empty: supplier_id'})
            error = True

        if not 'url' in data:
            status = 500
            response = json_encode({'error': 'Required argument is missing or empty: url'})
            error = True

        if not error:
            response, status = yield from api_add_website(self.db, data['website_name'], data['supplier_id'], data['url'])

        self.set_status(status)
        self.finish(response)


class ConfigApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self, website_id):
        response, status = yield from api_get_config(self.db, website_id)
        self.set_status(status)
        self.finish(response)

    @gen.coroutine
    @tornado.web.authenticated
    def post(self, website_id):
        def nonblank(value):
            return isinstance(value, str) and bool(value.strip())

        def valid_links(links):
            if not isinstance(links, dict):
                return False
            for kind in ('categories', 'products'):
                section = links.get(kind)
                if not isinstance(section, dict):
                    return False
                xpaths = section.get('xpaths')
                regexps = section.get('regexps')
                if not isinstance(xpaths, list) or not all(isinstance(path, str) for path in xpaths):
                    return False
                if kind == 'products' and not any(nonblank(path) for path in xpaths):
                    return False
                if not isinstance(regexps, list):
                    return False
                for regexp in regexps:
                    if kind == 'categories' and isinstance(regexp, list) and len(regexp) == 2 and isinstance(regexp[1], str):
                        regexp = regexp[0]
                    if not isinstance(regexp, str):
                        return False
            return True

        def configured(value):
            if isinstance(value, dict):
                return nonblank(value.get('xpath'))
            if isinstance(value, list):
                return any(configured(item) for item in value)
            return False

        try:
            data = json_decode(self.request.body)
            config_links = json_decode(data['config_links'])
            config_products = json_decode(data['config_products'])
            links = json_decode(config_links)
            products = json_decode(config_products)
            initial_url = data['initial_url']
            dynamic_content = data['dynamic_content']
        except (KeyError, TypeError, ValueError):
            self.set_status(400)
            self.finish(json_encode({'error': 'Config is not valid'}))
            return

        selectors = products.get('product_selectors') if isinstance(products, dict) else None
        variants = products.get('variant_settings') if isinstance(products, dict) else None
        if not (valid_links(links) and isinstance(selectors, dict) and
                isinstance(variants, dict) and nonblank(variants.get('product_code')) and
                any(configured(selectors.get(field)) for field in
                    ('name', 'category1', 'category2', 'category3', 'description', 'image_file_name_1'))):
            self.set_status(400)
            self.finish(json_encode({'error': 'Config needs a product URL XPath, a product code, and a name, category, description, or image selector'}))
            return

        response, status = yield from api_set_config(self.db, website_id, initial_url, config_links,
                                                      config_products, dynamic_content)
        self.set_status(status)
        self.finish(response)


class DataApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self, website_id):
        response, status = yield from api_data(self.db, website_id)
        self.set_status(status)
        self.finish(response)


class VariantsApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self, variant_id):
        response, status = yield from api_variant(self.db, variant_id)
        self.set_status(status)
        self.finish(response)

    @gen.coroutine
    @tornado.web.authenticated
    def post(self, variant_id):
        data = json_decode(self.request.body)
        if variant_id:
            response, status = yield from api_update_variant(self.db, variant_id, data['product_code'], data['additional'],
                                                             data['name'], data['url'], data['description'],
                                                             data['category1'], data['category2'], data.get('category3'), data['images'])
        else:
            response, status = yield from api_add_variant(self.db, data['website_id'], data['product_code'],
                                                             data['additional'],
                                                             data['name'], data['url'], data['description'],
                                                             data['category1'], data['category2'], data.get('category3'), data['images'])
        self.set_status(status)
        self.finish(response)

    @gen.coroutine
    @tornado.web.authenticated
    def delete(self, variant_id):
        response, status = yield from api_delete_variant(self.db, variant_id)
        self.set_status(status)
        self.finish(response)


class SelectorPickerApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def post(self):
        try:
            data = json_decode(self.request.body)
            if data.get('action') == 'fetch':
                url = data['url']
                dynamic = data.get('dynamic_content', False)
                if not isinstance(dynamic, bool):
                    raise ValueError('Dynamic must be true or false')

                def fetch_page():
                    validate_page_url(url)
                    http_tools = HttpTools()
                    try:
                        page_html, _, _ = http_tools.get_page_html(
                            url, use_selenium=dynamic, max_get_url_attempts=1, max_page_bytes=MAX_PAGE_BYTES)
                        return page_html
                    finally:
                        http_tools.close()

                page_html = yield tornado.ioloop.IOLoop.current().run_in_executor(None, fetch_page)
                result = {'url': url, 'html': page_html, 'dynamic_content': dynamic}
            elif data.get('action') == 'validate':
                page_html = data['html']
                if not isinstance(page_html, str) or len(page_html.encode('utf-8')) > MAX_PAGE_BYTES:
                    raise ValueError('Page is too large for the selector picker')
                result = preview_xpath(page_html, data['xpath'])
            else:
                raise ValueError('Unknown selector picker action')
        except (KeyError, TypeError, ValueError) as error:
            self.set_status(400)
            self.finish({'error': str(error)})
            return
        except Exception:
            self.set_status(502)
            self.finish({'error': 'Could not load the page. Check its URL and try again.'})
            return
        self.finish({'data': result})


class ProcessApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def post(self):
        data = json_decode(self.request.body)
        url = data['current_url']

        if not url:
            self.set_status(400)
            return self.finish({'data': [{'failure': "Invalid current_url"}]})

        try:
            def process_page():
                http_tools = HttpTools()
                try:
                    page_html, _, status = http_tools.get_page_html(
                        url, use_selenium=bool(data.get('dynamic_content', False)), max_get_url_attempts=1)
                    links_config = json_decode(data['config_links'])
                    products_config = json_decode(data['config_products'])
                    links = get_links_from_page(url, page_html, links_config, 0)
                    patterns = [pattern for pattern in links_config.get('products', {}).get('regexps', [])
                                if pattern.strip()]
                    if patterns and not any(re.search(pattern, url) for pattern in patterns):
                        products_config.pop('custom_module', None)
                    product = start_extract(url, page_html, products_config, '-', http_tools=http_tools)
                    return links, product, status
                finally:
                    http_tools.close()

            links, product, status = yield tornado.ioloop.IOLoop.current().run_in_executor(None, process_page)
        except:
            self.set_status(400)
            return self.finish({'data': [{'failure': traceback.format_exc()}]})


        links = [{'type': link[0], 'url': link[1]} for link in links]

        variants = []
        for v in product.variants:
            variants.append({
                "product_code": v.product_code,
                "additional": v.additional
            })

        images = getattr(product, 'images', None)
        if images is None:
            images = list(dict.fromkeys(image for variant in product.variants for image in variant.images))

        products = [{"name": product.name,
               "description": product.description,
               "url": product.url,
               "category_1": product.category1,
               "category_2": product.category2,
               "category_3": getattr(product, 'category3', None),
               "images": images,
               "additional": getattr(product, 'additional', None) or {}
               }]


        response = {'data': [{'links': links, 'products': products, "variants": variants}]}

        self.set_status(status)
        self.finish(response)


class GetScrapingResultsHandler(BaseHandler):
    def on_finish(self):
        if getattr(self, 'export_path', None):
            os.unlink(self.export_path)
    @property
    def db(self):
        return self.application.db

    @gen.coroutine
    def export_to_csv(self, website_id, limit, offset=0):
        cursor = yield self.db.execute(f"""
            SELECT tp.name as productName, tp.description as productDescription, tp.category1 as productCategory1,
              tp.category2 as productCategory2, tp.category3 as productCategory3,
              tp.supplier_name as moreInfoLinkDescription,
              tp.url as moreInfoLink, tpv.product_code AS supplierCode,
              (tp.additional || coalesce(tpv.additional, '{{}}'::jsonb)) as customAttributes,
              tp.images->>0 AS imagefileurl1,
              tp.images->>1 AS imagefileurl2,
              tp.images->>2 AS imagefileurl3,
              tp.images->>3 AS imagefileurl4,
              tp.images->>4 AS imagefileurl5
            FROM scraper.t_product_variants tpv
            INNER JOIN scraper.t_products tp ON tp.product_id=tpv.product_id
            WHERE {self.export_where}
            ORDER BY tpv.product_code
            LIMIT %s OFFSET %s
            """, [*self.export_params, limit, offset])

        scraping_results = cursor.fetchall()
        if not len(scraping_results):
            return

        with open(self.export_path, mode='w' if offset == 0 else 'a', encoding='utf-8', newline='') as csv_file:
            headers = list(scraping_results[0].keys())
            headers.append('imagefilename1')
            headers.append('imagefilename2')
            headers.append('imagefilename3')
            headers.append('imagefilename4')
            headers.append('imagefilename5')
            headers.append('supplier name')
            ca_headers = set()
            for res in scraping_results:
                if res["customattributes"] and isinstance(res["customattributes"], dict):
                    for key in res["customattributes"].keys():
                        ca_headers.add(key)
                else:
                    print(1)
            if ca_headers:
                headers.extend(list(ca_headers))

            writer = csv.DictWriter(csv_file, headers)
            if offset == 0:
                writer.writeheader()

            for line in scraping_results:
                dict_row = {key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
                            for key, value in line.items()}
                if isinstance(line['customattributes'], dict):
                    for key, value in line['customattributes'].items():
                        dict_row[key] = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value

                dict_row['imagefilename1'] = os.path.basename(urlparse(dict_row['imagefileurl1']).path) \
                    if dict_row['imagefileurl1'] else ''
                dict_row['imagefilename2'] = os.path.basename(urlparse(dict_row['imagefileurl2']).path) \
                    if dict_row['imagefileurl2'] else ''
                dict_row['imagefilename3'] = os.path.basename(urlparse(dict_row['imagefileurl3']).path) \
                    if dict_row['imagefileurl3'] else ''
                dict_row['imagefilename4'] = os.path.basename(urlparse(dict_row['imagefileurl4']).path) \
                    if dict_row['imagefileurl4'] else ''
                dict_row['imagefilename5'] = os.path.basename(urlparse(dict_row['imagefileurl5']).path) \
                    if dict_row['imagefileurl5'] else ''
                dict_row['supplier name'] = dict_row['moreinfolinkdescription']
                writer.writerow(dict_row)
            del scraping_results


    @gen.coroutine
    @tornado.web.authenticated
    def get(self, *args, **kwargs):
        self.set_header('Content-Type', 'text/csv; charset=utf-8')
        self.set_header('content-Disposition', 'attachment; filename=scraping_results.csv')

        if not len(args):
            return

        website_id = args[0]
        query = self.get_argument('q', '').strip().lower()
        category = self.get_argument('category', '')
        category1 = self.get_argument('category1', '')
        category2 = self.get_argument('category2', '')
        category3 = self.get_argument('category3', '')
        self.export_where = '''tp.website_id=%s
            AND (%s='' OR strpos(lower(coalesce(tp.name,'')),%s)>0 OR strpos(lower(coalesce(tpv.product_code,'')),%s)>0)
            AND (%s='' OR tp.category1=%s OR tp.category2=%s OR tp.category3=%s)
            AND (%s='' OR tp.category1=%s)
            AND (%s='' OR tp.category2=%s)
            AND (%s='' OR tp.category3=%s)'''
        self.export_params = [website_id, query, query, query, category, category, category, category,
                              category1, category1, category2, category2, category3, category3]
        cursor = yield self.db.execute(f'''
            SELECT count(*)
            FROM scraper.t_product_variants tpv
            INNER JOIN scraper.t_products tp ON tp.product_id=tpv.product_id
            WHERE {self.export_where}
        ''', self.export_params)
        products_count = cursor.fetchone()["count"]
        MAX_SIZE = 1000
        file_descriptor, self.export_path = tempfile.mkstemp(suffix='.csv')
        os.close(file_descriptor)

        yield self.export_to_csv(website_id, MAX_SIZE)
        if products_count > MAX_SIZE:
            index = MAX_SIZE
            while index < products_count:
                yield self.export_to_csv(website_id, MAX_SIZE, index)
                index += MAX_SIZE

        chunk_size = 1024 * 1024 * 1  # 1 MiB

        with open(self.export_path, 'rb') as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                try:
                    self.write(chunk)  # write the chunk to response
                    yield self.flush()  # send the chunk to client
                except iostream.StreamClosedError:
                    # this means the client has closed the connection
                    # so break the loop
                    break
                finally:
                    # deleting the chunk is very important because
                    # if many clients are downloading files at the
                    # same time, the chunks in memory will keep
                    # increasing and will eat up the RAM
                    del chunk

        # self.write(rez)
        # yield self.flush()

        self.finish()



class SettingsApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self, website_id):
        response, status = yield from api_get_settings(self.db, website_id)
        self.set_status(status)
        self.finish(response)

    @gen.coroutine
    @tornado.web.authenticated
    def post(self, website_id):
        data = json_decode(self.request.body)
        next_scrape = datetime.strptime(data['next_scrape'], "%Y-%m-%dT%H:%M:%S")
        response, status = yield from api_set_settings(self.db, website_id, data['scrape_interval'], next_scrape)
        self.set_status(status)
        self.finish(response)




class StatusApiHandler(RestApiHandler):
    @gen.coroutine
    @tornado.web.authenticated
    def get(self, website_id):
        response, status = yield from api_status(self.db, website_id)
        self.set_status(status)
        self.finish(response)
