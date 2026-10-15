import collections
import traceback
import psycopg2
from psycopg2.extras import wait_select, RealDictCursor
import json
import scraper
from scraper.auth import get_auth_cookies
from scraper import logger, links_extractor, products_extractor, config
from scraper.http_tools import HttpTools
from scraper.products_extractor import start_extract

brand_configuration_nt = collections.namedtuple('brand_configuration',
                                                'brand_url, link_config, product_config, custom_categories, custom_products, '
                                                'dynamic_content, selenium_driver, max_broken_errors, max_get_url_attempts, '
                                                'dynamic_params'
                                                )
pending_link_nt = collections.namedtuple('pending_link', 'url, url_type_id, run_id, configuration, website_id')


def run_dispatcher(http_tools, website_id):
    # Getting a list of websites that should be scraped (by DateTime value of the "next_scrape" attribute)
    # and creating Scrape Runs for them.
    def stage_one(website_id):
        if website_id:
            cur.execute('''SELECT website_id, name FROM scraper.t_website WHERE website_id=%s AND failure IS NULL
                        AND website_id NOT IN (SELECT website_id FROM scraper.t_scrape_run WHERE finished IS NULL)''', [website_id])
        else:
            cur.execute("""SELECT website_id, name
                        FROM scraper.t_website
                        WHERE next_scrape<=now() AND failure IS NULL
                        AND website_id NOT IN (SELECT website_id FROM scraper.t_scrape_run WHERE finished IS NULL)""")
        websites_data = cur.fetchall()
        # logger.log_to_console(logger.DEBUG,
        #                       'DISPATCHER',
        #                       -1,
        #                       f'Stage one tasks: {websites_data}')
        for website_data in websites_data:
            try:
                if config.DEBUG_PAUSE:
                    break

                website_name = website_data['name']
                configuration = get_website_configuration(website_data["website_id"])
                if not configuration:
                    logger.log_to_console(logger.DEBUG,
                                          'DISPATCHER',
                                          -1,
                                          f'Configuration for website ID={website_data.get("website_id")} is missing.', website_name)
                    continue

                robots_file = http_tools.retrieve_robots_file(configuration.brand_url)

                auth_cookies = None
                if 'auth' in configuration.link_config:
                    logger.log_to_console(logger.DEBUG,
                                          'DISPATCHER',
                                          -1,
                                          'Get auth cookies', website_name)
                    auth_cookies = get_auth_cookies(configuration.link_config['auth'], configuration.selenium_driver)
                    logger.log_to_console(logger.DEBUG,
                                          'DISPATCHER',
                                          -1,
                                          f'Save auth cookies:{auth_cookies}', website_name)

                run_id = create_scrape_run(website_data["website_id"], robots_file, auth_cookies)
                put_initial_url(configuration, run_id)
                logger.log_to_console(logger.DEBUG,
                                      'DISPATCHER',
                                      run_id,
                                      'Added initial url', website_name)
                conn.commit()
            except Exception as ex:
                put_website_failure(traceback.format_exc(), website_data["website_id"])
                raise ex

    # Getting one unprocessed URL for each active Scrape Run and processing it.
    def stage_two(website_id):
        if website_id:
            cur.execute("""SELECT sr.run_id, lw.url, lw.url_type_id, sr.website_id, sr.robots, lw.record_id, 
                                        ws.name as website_name, sr.cookies
                                        FROM scraper.t_scrape_run sr,
                                        LATERAL (SELECT lw.record_id,lw.url, lw.url_type_id
                                                 FROM scraper.t_links_work lw
                                                 WHERE lw.run_id = sr.run_id AND lw.retrieved IS NULL AND lw.failures < (select max_get_url_attempts 
                                                                                 from t_config 
                                                                                 where website_id=sr.website_id) LIMIT 1) AS lw,
                                        scraper.t_config c
                                        INNER JOIN scraper.t_website AS ws ON c.website_id = ws.website_id
                                        WHERE finished IS NULL
                                        AND (SELECT count(*)
                                                            FROM t_links_work tlw
                                                            WHERE tlw.failures>=(select max_get_url_attempts 
                                                                                 from t_config 
                                                                                 where website_id=sr.website_id) 
                                                                                 and tlw.run_id=sr.run_id) < (select max_broken_errors 
                                                                                                              from t_config 
                                                                                                              where website_id=sr.website_id)
                                        AND c.website_id = sr.website_id
                                        AND COALESCE ((SELECT max(retrieved)
                                                                    FROM scraper.t_links_work lwo
                                                                    WHERE lwo.run_id = sr.run_id)-c.cooldown::INTERVAL,CURRENT_TIMESTAMP)<=CURRENT_TIMESTAMP
                                        AND ws.failure IS NULL AND ws.website_id=%s""", [website_id])
        else:
            cur.execute("""SELECT sr.run_id, lw.url, lw.url_type_id, sr.website_id, sr.robots, lw.record_id, 
                            ws.name as website_name, sr.cookies
                            FROM scraper.t_scrape_run sr,
                            LATERAL (SELECT lw.record_id,lw.url, lw.url_type_id
                                     FROM scraper.t_links_work lw
                                     WHERE lw.run_id = sr.run_id AND lw.retrieved IS NULL AND lw.failures < (select max_get_url_attempts 
                                                                                                             from t_config 
                                                                                                             where website_id=sr.website_id) LIMIT 1) AS lw,
                            scraper.t_config c
                            INNER JOIN scraper.t_website AS ws ON c.website_id = ws.website_id
                            WHERE finished IS NULL
                            AND (SELECT count(*)
                                                            FROM t_links_work tlw
                                                            WHERE tlw.failures>=(select max_get_url_attempts 
                                                                                 from t_config 
                                                                                 where website_id=sr.website_id) 
                                                                                 and tlw.run_id=sr.run_id) < (select max_broken_errors 
                                                                                                              from t_config 
                                                                                                              where website_id=sr.website_id)
                            AND c.website_id = sr.website_id
                            AND COALESCE ((SELECT max(retrieved)
                                                        FROM scraper.t_links_work lwo
                                                        WHERE lwo.run_id = sr.run_id)-c.cooldown::INTERVAL,CURRENT_TIMESTAMP)<=CURRENT_TIMESTAMP
                            AND ws.failure IS NULL""")

        data = cur.fetchall()

        # if not data:
        #     logger.log_to_console(logger.DEBUG,
        #                           'DISPATCHER',
        #                           -1,
        #                           f'Stage two tasks: {len(data)}')
        for url_data in data:
            max_broken_errors = 3
            try:
                if config.DEBUG_PAUSE:
                    break

                record_id = url_data['record_id']
                url = url_data["url"]
                url_type_id = url_data["url_type_id"]
                run_id = url_data["run_id"]
                website_id = url_data["website_id"]
                robots = url_data["robots"]
                website_name = url_data["website_name"]
                cookies = url_data['cookies']
                configuration = get_website_configuration(website_id)
                logger.log_to_console(logger.INFO, 'DISPATCHER', run_id,
                                      f'Processing Link: {url}, id {record_id}, type {url_type_id},', website_name)

                max_broken_errors = configuration.max_broken_errors

                try:
                    wait_until_load_element = None
                    if url_type_id == 0 and 'wait_until_load_element' in configuration.link_config:
                        wait_until_load_element = configuration.link_config['wait_until_load_element']

                    if url_type_id == 1 and 'wait_until_load_element' in configuration.product_config:
                        wait_until_load_element = configuration.product_config['wait_until_load_element']


                    page_source, res, server_answer = http_tools.get_page_html(url,
                                                                               use_selenium=configuration.dynamic_content,
                                                                               selenium_driver=configuration.selenium_driver,
                                                                               cookies=cookies,
                                                                               wait_until_load_element=wait_until_load_element,
                                                                               max_get_url_attempts=configuration.max_get_url_attempts,
                                                                               dynamic_params=configuration.dynamic_params)
                    logger.log_to_console(logger.INFO, 'DISPATCHER', run_id, f'page source len = {len(page_source)}')
                    logger.log_to_db(acur, run_id, url, res, server_answer)
                except Exception as http_get_ex:
                    url_type_id = -1  # Error, URL is invalid
                    logger.log_to_console(logger.ERROR, 'DISPATCHER', run_id,
                                          f'Error opening link: {url}, type {http_get_ex}', website_name)

                if url_type_id == -1:
                    raise Exception('Could not get page source')

                if url_type_id == 0:  # Catalogue Page
                    page_links = links_extractor.get_links_from_page(url,
                                                                     page_source,
                                                                     configuration.link_config,
                                                                     run_id,
                                                                     robots,
                                                                     website_name,
                                                                     http_tools,
                                                                     configuration.custom_categories)

                    count_products = 0
                    count_categories = 0
                    for link in page_links:
                        logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id,
                                              f'Find link {link[1]}({link[0]}), adding to database...', website_name)
                        add_link_database(link, run_id, website_name)

                        if link[0] == 1:
                            count_products += 1
                        if link[0] == 0:
                            count_categories += 1

                    logger.set_log_result(acur, run_id, url, '-', count_categories, count_products)
                    logger.log_to_console(logger.INFO, 'DISPATCHER', run_id,
                                          f'Find {len(page_links)} links, added to database', website_name)

                elif url_type_id == 1:  # Product Page
                    logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id, f'Product Page To Scrape: {url}', website_name)

                    product_extractor_config_json = configuration.product_config
                    if not product_extractor_config_json:
                        logger.log_to_console(logger.ERROR,
                                              'DISPATCHER',
                                              run_id,
                                              f'Products config is empty! Current configuration: {configuration}', website_name)
                        continue

                    current_product = start_extract(url, page_source, product_extractor_config_json, website_name,
                                                    configuration.custom_products, http_tools)

                    def add_product(product):
                        if product.name:
                            logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id,
                                                  f'Add product {product.name} to database', website_name)
                            logger.set_log_result(acur, run_id, url, product.name, 0, 0)
                            add_product_database(product, website_id, run_id, website_name)
                        else:
                            logger.log_to_console(logger.ERROR, 'DISPATCHER', run_id,
                                                  f'Empty product name for url: {url}', website_name)

                    if isinstance(current_product, list):
                        for product in current_product:
                            add_product(product)
                    else:
                        add_product(current_product)


                cur.execute('UPDATE scraper.t_links_work SET retrieved=now() '
                            'WHERE url=%s AND url_type_id=%s AND run_id=%s', (url, url_type_id, run_id))
                conn.commit()
            except Exception as ex:
                inc_links_work_fail_counter(record_id, traceback.format_exc())
                try_scrape_run_fail_count(run_id)
                raise ex


    def stage_three(website_id):
        if website_id:
            cur.execute(
                '''SELECT DISTINCT lw1.run_id, sr.website_id,
                    (SELECT name FROM scraper.t_website as ws WHERE ws.website_id=sr.website_id) as website_name,
                    (SELECT scrape_interval FROM scraper.t_website as ws WHERE ws.website_id=sr.website_id) as scrape_interval
                    FROM scraper.t_links_work lw1
                    INNER JOIN scraper.t_scrape_run sr ON lw1.run_id = sr.run_id
                    WHERE NOT EXISTS (SELECT * FROM scraper.t_links_work lw2 WHERE lw1.run_id=lw2.run_id AND 
                    lw2.retrieved IS NULL AND lw2.failures<(select max_get_url_attempts 
                                                                                 from t_config 
                                                                                 where website_id=sr.website_id))
                    AND sr.finished IS NULL AND sr.website_id=%s''', [website_id])
        else:
            cur.execute(
                '''SELECT DISTINCT lw1.run_id, sr.website_id,
                    (SELECT name FROM scraper.t_website as ws WHERE ws.website_id=sr.website_id) as website_name,
                    (SELECT scrape_interval FROM scraper.t_website as ws WHERE ws.website_id=sr.website_id) as scrape_interval
                    FROM scraper.t_links_work lw1
                    INNER JOIN scraper.t_scrape_run sr ON lw1.run_id = sr.run_id
                    WHERE NOT EXISTS (SELECT * FROM scraper.t_links_work lw2 WHERE lw1.run_id=lw2.run_id AND 
                    lw2.retrieved IS NULL AND lw2.failures<(select max_get_url_attempts 
                                                                                 from t_config 
                                                                                 where website_id=sr.website_id))
                    AND sr.finished IS NULL''')
        for run in cur.fetchall():
            if config.DEBUG_PAUSE:
                break

            website_name = run.get('website_name')
            if not run.get('run_id'):
                logger.log_to_console(logger.ERROR, 'DISPATCHER', -1, 'Error getting run_id.', website_name)
                break
            if not fill_links_and_scrape_result(run['run_id'], website_name):
                raise RuntimeError('Product merge failed; scrape run remains unfinished')
            if config.CLEAR_WORK_TABLES:
                clear_all_work_tables(run['run_id'], website_name)
            set_run_finished(run['run_id'], website_name)
            set_scrape_interval(run['website_id'], website_name, run['scrape_interval'])
            conn.commit()
            logger.log_to_db(acur, run['run_id'], 'Scrape run is finished', '')

    db_init()
    try:
        stage_one(website_id)
        stage_two(website_id)
        stage_three(website_id)
    finally:
        conn.close()
        try:
            wait_select(aconn)
        finally:
            aconn.close()


def db_init():
    global cur
    global acur
    global conn
    global aconn
    conn = psycopg2.connect(config.DATABASE_URL, cursor_factory=RealDictCursor)
    conn.autocommit = True  # TODO: Set to false
    cur = conn.cursor()
    cur.execute("SET search_path TO scraper")
    aconn = psycopg2.connect(config.DATABASE_URL, async_=1)
    wait_select(aconn)
    acur = aconn.cursor()
    acur.execute("SET search_path TO scraper")


# STAGE ONE #

def get_website_configuration(website_id):
    cur.execute("""SELECT ws.name as website_name, sc.initial_url,sc.config_links,sc.config_products,
                    sc.custom_categories,sc.custom_products,sc.dynamic_content, sc.selenium_driver, 
                    sc.max_broken_errors, sc.max_get_url_attempts, sc.dynamic_params
                   FROM scraper.t_config as sc, scraper.t_website as ws
                   WHERE sc.website_id=ws.website_id AND sc.website_id=%s""", [website_id])

    config_data = cur.fetchone()
    if not config_data:
        return None

    # Getting Supplier name if it is not set in the config
    if not config_data.get('config_products').get('product_selectors').get('supplier_name'):
        cur.execute("""SELECT ts."name"
                         FROM scraper.t_supplier ts
                    LEFT JOIN scraper.t_website tw ON ts.supplier_id=tw.supplier_id
                        WHERE website_id=%s""", [website_id])
        res = cur.fetchall()
        supplier_name= res[0]['name']


        config_data['config_products']['product_selectors']['supplier_name'] = supplier_name

    website_name = config_data.get('website_name')

    logger.log_to_console(logger.DEBUG, 'DISPATCHER', -1, 'Fetching Brand Configuration: ' + str(config_data), website_name)
    return brand_configuration_nt(brand_url=config_data.get("initial_url"),
                                  link_config=config_data.get("config_links"),
                                  product_config=config_data.get("config_products"),
                                  custom_categories=config_data.get("custom_categories"),
                                  custom_products=config_data.get("custom_products"),
                                  dynamic_content=config_data.get("dynamic_content"),
                                  selenium_driver=config_data.get('selenium_driver'),
                                  max_broken_errors=config_data.get('max_broken_errors'),
                                  max_get_url_attempts=config_data.get('max_get_url_attempts'),
                                  dynamic_params=config_data.get('dynamic_params'),)



def create_scrape_run(website_id, robots_file, cookies=None):
    cur.execute('''INSERT INTO scraper.t_scrape_run (website_id, robots, cookies) 
                   SELECT %s, %s, %s
                   WHERE
                       NOT EXISTS (
                           SELECT website_id FROM scraper.t_scrape_run WHERE website_id = %s and finished ISNULL
                       )
                   RETURNING run_id;''', [website_id, robots_file, json.dumps(cookies), website_id])

    run_id = cur.fetchone()['run_id']
    logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id, f'Created Scrape Run: {str(run_id)}')
    return run_id


def put_initial_url(configuration, run_id):
    cur.execute("INSERT INTO scraper.t_links_work (url, url_type_id, run_id) "
                "VALUES (%s, 0, %s)", (configuration.brand_url, run_id))
    logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id,
                          'Put Initial Url: ' + str(configuration.brand_url))


def put_website_failure(exception_message, website_id):
    cur.execute(f"UPDATE scraper.t_website SET failure=%s WHERE website_id=%s", [exception_message, website_id])


# END STAGE ONE #

# STAGE TWO #

def add_link_database(link, run_id, website_name):
    try:
        cur.execute('''INSERT INTO scraper.t_links_work (url, url_type_id, run_id) 
                       SELECT %s, %s, %s
                       WHERE
                        NOT EXISTS (
                            SELECT run_id FROM scraper.t_links_work WHERE run_id = %s and url=%s);''',
                            (link[1], link[0], run_id, run_id, link[1]))
        logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id,
                              f'Added Link To Database: {str(link)}', website_name)
        # logger.log_to_db(acur, run_id, link[1], 'Added Link To Database')
    except psycopg2.IntegrityError as e:
        # logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id,
        #                       'Unable To Add Duplicate Link To Database: ' + str(link))
        pass  # Too much flood from this log entry.


def add_product_database(current_product, website_id, run_id, website_name):
    try:
        cur.execute(
            'INSERT INTO scraper.t_products_work (name, description, category1, category2, supplier_name, url, run_id) '
            'VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING product_work_id;',
            [
                current_product.name,
                current_product.description,
                current_product.category1,
                current_product.category2,
                current_product.supplier_name,
                current_product.url,
                run_id
            ])
        product_work_id = cur.fetchone()['product_work_id']
        logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id,
                              f'Added Base Product To Database: {current_product.name}', website_name)
    except psycopg2.IntegrityError as err:
        logger.log_to_console(logger.ERROR, 'DISPATCHER', run_id,
                              f'Error adding Base Product To Database: {current_product.name} Cause: {str(err)}',
                              website_name)
        return

    variants_count = 0
    for variant in current_product.variants:
        if not variant.product_code:
            logger.log_to_console(logger.ERROR, 'DISPATCHER', run_id,
                                  f'Empty product code for product {current_product.name}', website_name)
            continue
        try:
            cur.execute(
                'INSERT INTO scraper.t_product_variants_work (option_type, product_code, additional, run_id, variant_name, product_work_id) '
                'VALUES (%s, %s, %s, %s, %s, %s) '
                'RETURNING product_variant_work_id;',
                [
                    variant.option_type,
                    variant.product_code,
                    variant.additional,
                    run_id,
                    variant.name,
                    product_work_id,
                ])
        except psycopg2.IntegrityError as err:
            logger.log_to_console(logger.ERROR, 'DISPATCHER', run_id,
                                  f'Error adding Product Variant To Database, product code: {variant.product_code} Cause:{str(err)}',
                                  website_name)
            continue

        variants_count += 1

        product_variant_work_id = cur.fetchone().get('product_variant_work_id')
        logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id,
                              f'Added Product Variant To Database: {str(product_variant_work_id)}', website_name)
        # logger.log_to_db(acur,current_product.url, 'Added Product Variant To Database')

        if variant.images:
            for image_src in variant.images:
                try:
                    # TODO: change to for when multiple images scraping will be implemented.
                    cur.execute('INSERT INTO scraper.t_variant_images_work (product_variant_work_id, filename, run_id) '
                                'VALUES (%s, %s, %s);',
                                [
                                    product_variant_work_id,
                                    image_src,
                                    run_id
                                ])
                except psycopg2.IntegrityError as err:
                    logger.log_to_console(logger.ERROR, 'DISPATCHER', run_id,
                                          f'Error adding Product Variant Image To Database, product code: {variant.product_code} Cause:{str(err)}',
                                          website_name)
                    continue

                logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id,
                                      f'Added Product Variant Images To Database: {variant.images}', website_name)
            # logger.log_to_db(acur,current_product.url, 'Added Product Variant ImagesTo Database')  # END STAGE TWO #

    if variants_count == 0:
        #delete product without product_code
        cur.execute('DELETE FROM scraper.t_products_work WHERE product_work_id=%s', [product_work_id])
        logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id,
                              f'Delete product {current_product.name} without variants (or uniq product_code)',
                              website_name)


def inc_links_work_fail_counter(record_id, exception_message):
    cur.execute(f"UPDATE scraper.t_links_work SET failures=failures+1, last_error=%s WHERE record_id=%s", [exception_message, record_id])


def try_scrape_run_fail_count(run_id):
    cur.execute(f"""UPDATE t_website as ws
                   SET failure='Too many failures'
                   FROM t_scrape_run sr
                   WHERE sr.website_id=ws.website_id AND (SELECT count(*)
                   FROM t_links_work lw
                   WHERE lw.failures>=(select max_get_url_attempts 
                                       from t_config 
                                       where website_id=sr.website_id) 
                                       and lw.run_id=sr.run_id) >= (select max_broken_errors 
                                                                    from t_config 
                                                                    where website_id=sr.website_id) 
                                       AND sr.run_id=%s""", [run_id])

# STAGE THREE #

def fill_links_and_scrape_result(run_id, website_name):
    try:
        logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id, 'Start merge_work',
                              website_name)
        #cur.callproc('scraper.merge_work', [run_id])
        from pathlib import Path
        cur.execute(Path(__file__).with_name('merge.sql').read_text(), [run_id])
        logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id, 'Success merge',
                              website_name)
        return True
    except Exception as ex:
        logger.log_to_console(logger.ERROR, 'DISPATCHER', run_id,
                              f'Error Filling Links and Scrape Result Tables: {ex}', website_name)


def clear_all_work_tables(run_id, website_name):
    cur.execute('DELETE FROM scraper.t_links_work WHERE run_id=%s;'
                'DELETE FROM scraper.t_variant_images_work WHERE run_id=%s;'
                'DELETE FROM scraper.t_product_variants_work WHERE run_id=%s;'
                'DELETE FROM scraper.t_products_work WHERE run_id=%s;', (run_id, run_id, run_id, run_id))
    logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id, 'Cleared Work Tables ', website_name)


def set_run_finished(run_id, website_name):
    cur.execute('UPDATE scraper.t_scrape_run '
                'SET finished=now() '
                'WHERE run_id=%s', [run_id])
    logger.log_to_console(logger.DEBUG, 'DISPATCHER', run_id, f'Set Run Finished: {str(run_id)}', website_name)


def set_scrape_interval(website_id, website_name, scrape_interval):
    if scrape_interval == 0:
        cur.execute("UPDATE scraper.t_website "
                    "SET next_scrape=NULL "
                    "WHERE website_id=%s", [website_id])
    else:
        cur.execute("UPDATE scraper.t_website "
                    "SET next_scrape=now()+INTERVAL '%s' DAY "
                    "WHERE website_id=%s", [scrape_interval, website_id])

    logger.log_to_console(logger.DEBUG, 'DISPATCHER', -1, f'Scrape Interval Set For: {str(website_id)}', website_name)


if __name__ == '__main__':
    run_interval = config.DISPATCHER_RUN_INTERVAL
    logger.log_to_console(logger.DEBUG, 'DISPATCHER', -1, 'Executing dispatcher...')
    http_tools = HttpTools()
    run_dispatcher(http_tools)
    logger.log_to_console(logger.DEBUG, 'DISPATCHER', -1, 'Dispatcher has finished.')
