"""
This module implements functions for EcomScraper's REST API. These functions are used in HTTP requests handlers
in handlers.py
"""
import json
from datetime import datetime
import logging
import traceback
from scraper import config
from scraper.http_tools import HttpTools


class DateTimeEncoder(json.JSONEncoder):
    """Workaround for exporting timestamp to JSON."""

    def default(self, obj):
        if isinstance(obj, datetime):
            # return obj.strftime("%d %B %Y, %H:%M:%S")
            return obj.isoformat()

        return json.JSONEncoder.default(self, obj)


def json_encode(value):
    return json.dumps(value, cls=DateTimeEncoder).replace("</", "<\\/").replace('"[NULL]"', 'null')


def set_config_pause(pause_value):
    config.DEBUG_PAUSE = True if pause_value == '1' else False


def get_webpage_html(url, use_selenium=False):
    """
    The function gets HTML code for the webpage at given URL.
    """
    try:
        http_tools = HttpTools()
        (response, a, status) = http_tools.get_page_html(url, use_selenium)
    except Exception as error:
        response = json.dumps({'error': str(error)})
        status = 500
        logging.error(f'web: {str(error)} \n{traceback.format_exc()}')
    return response, status


def api_request(fn):
    def api_wrapper(*args, **kwargs):
        try:
            result = yield from fn(*args, **kwargs)
            response = json_encode({'data': result})
            status = 200
        except Exception as error:
            logging.error(f'web: {str(error)} \n{traceback.format_exc()}')
            response = json_encode({'error': str(error)})
            status = 500

        return response, status
    return api_wrapper


def run_state(run):
    """Expose a run's stored lifecycle (t_scrape_run.status: running, failed, finished, canceled)
    as `state`. A run can be canceled until it is closed (`finished` set)."""
    run['state'] = run['status']
    run['can_cancel'] = not run['finished']
    return run


def link_state(link):
    """Link lifecycle: queued -> processed | failed (t_links_work.retrieved / failures)."""
    link['state'] = 'failed' if link['failures'] else 'processed' if link['retrieved'] else 'queued'
    return link


@api_request
def api_scrape_runs(db, run_id=None, active=None, summary=False):
    if run_id:
        result = {}
        cursor = yield db.execute("""
                                SELECT tsr.run_id, tsr.started, tsr.finished, tsr.status, tw.name AS website_name, tw.url AS website_url, ts.name as supplier_name, tw.failure,
                                      (SELECT count(*) FROM scraper.t_links_work WHERE run_id=tsr.run_id AND retrieved ISNULL) links_to_do,
                                      (SELECT count(*) FROM scraper.t_links_work WHERE run_id=tsr.run_id AND retrieved NOTNULL ) links_done,
                                      (SELECT count(*) FROM scraper.t_links_work WHERE url_type_id=1 AND run_id=tsr.run_id AND retrieved ISNULL) products_to_do,
                                      (SELECT count(*) FROM scraper.t_links_work WHERE url_type_id=1 AND run_id=tsr.run_id AND retrieved NOTNULL ) products_done,
                                      (SELECT count(*) FROM scraper.t_products_work WHERE run_id=tsr.run_id) products_collected
                                FROM scraper.t_scrape_run tsr
                                 LEFT JOIN scraper.t_website tw ON tsr.website_id = tw.website_id
                                 LEFT JOIN scraper.t_supplier ts ON tw.supplier_id = ts.supplier_id
                                WHERE tsr.run_id=%s""", [run_id])
        result['run'] = [run_state(r) for r in cursor.fetchall()]

        if summary:
            cursor = yield db.execute('''SELECT url, failures, last_error, last_update
                                         FROM scraper.t_links_work
                                         WHERE run_id=%s AND failures>0 AND last_error IS NOT NULL
                                         ORDER BY last_update DESC NULLS LAST LIMIT 3''', [run_id])
            result['errors'] = cursor.fetchall()
            cursor = yield db.execute('''SELECT datetime, url, answer_code, result
                                         FROM t_run_log
                                         WHERE run_id=%s
                                         ORDER BY datetime DESC, record_id DESC LIMIT 6''', [run_id])
            result['activity'] = cursor.fetchall()
            return result

        cursor = yield db.execute(f"""
                                      SELECT record_id as id, datetime, url, answer_code, result
                                      FROM t_run_log
                                      WHERE run_id=%s
                                      ORDER BY datetime DESC;""", [run_id])
        result['logs'] = cursor.fetchall()



        cursor = yield db.execute(f"""
                                       SELECT record_id as id, url, retrieved, failures, last_error, last_update, tut.name as url_type
                                       FROM t_links_work tlw
                                       INNER JOIN t_url_type tut ON tut.url_type_id=tlw.url_type_id
                                       WHERE run_id=%s
                                       ORDER BY last_update DESC;""", [run_id])
        result['links'] = [link_state(r) for r in cursor.fetchall()]

        return result


    else:
        filter = ''
        if active != None:
            if active:
                filter = 'WHERE tsr.finished ISNULL'
            else:
                filter = 'WHERE tsr.finished NOTNULL'
        cursor = yield db.execute(f"""SELECT tsr.run_id, tsr.started, tsr.finished, tsr.status, tw.name AS website_name, tw.url AS website_url, ts.name as supplier_name, tw.failure,
                                      (SELECT count(*) FROM scraper.t_links_work WHERE run_id=tsr.run_id AND retrieved ISNULL) links_to_do,
                                      (SELECT count(*) FROM scraper.t_links_work WHERE run_id=tsr.run_id AND retrieved NOTNULL ) links_done,
                                      (SELECT count(*) FROM scraper.t_links_work WHERE url_type_id=1 AND run_id=tsr.run_id AND retrieved ISNULL) products_to_do,
                                      (SELECT count(*) FROM scraper.t_links_work WHERE url_type_id=1 AND run_id=tsr.run_id AND retrieved NOTNULL ) products_done
                                     FROM scraper.t_scrape_run tsr
                                      LEFT JOIN scraper.t_website tw ON tsr.website_id = tw.website_id 
                                      LEFT JOIN scraper.t_supplier ts ON tw.supplier_id = ts.supplier_id 
                                      {filter};""")

        return [run_state(r) for r in cursor.fetchall()]


@api_request
def api_get_logs(db, run_id, fromts=None):
    if fromts:
        cursor = yield db.execute(f"""
                                      SELECT record_id as id, datetime, url, answer_code, result
                                      FROM t_run_log
                                      WHERE run_id=%s and datetime > %s 
                                      ORDER BY datetime DESC;""", [run_id, fromts])
    else:
        cursor = yield db.execute(f"""
                                      SELECT record_id as id, datetime, url, answer_code, result
                                      FROM t_run_log
                                      WHERE run_id=%s 
                                      ORDER BY datetime DESC;""", [run_id])
    return cursor.fetchall()


@api_request
def api_get_links(db, run_id, fromts=None):
    if fromts:
        cursor = yield db.execute(f"""
                                   SELECT record_id as id, url, retrieved, failures, last_error, last_update, tut.name as url_type
                                   FROM t_links_work tlw
                                   INNER JOIN t_url_type tut ON tut.url_type_id=tlw.url_type_id
                                   WHERE run_id=%s and last_update > %s
                                   ORDER BY last_update DESC;""", [run_id, fromts])
    else:
        cursor = yield db.execute(f"""
                                       SELECT record_id as id, url, retrieved, failures, last_error, last_update, tut.name as url_type
                                       FROM t_links_work tlw
                                       INNER JOIN t_url_type tut ON tut.url_type_id=tlw.url_type_id
                                       WHERE run_id=%s
                                       ORDER BY last_update DESC;""", [run_id])
    return [link_state(r) for r in cursor.fetchall()]


@api_request
def api_scrape_run_cancel(db, run_id=None):
    if not run_id:
        raise Exception('Need run_id')

    cursor = yield db.execute('''
                               UPDATE scraper.t_scrape_run SET finished=now(), status='canceled'
                               WHERE run_id=%s AND finished IS NULL;
                               UPDATE scraper.t_website SET failure='canceled'
                               WHERE (SELECT count(*) FROM t_scrape_run WHERE run_id=%s and t_website.website_id=t_scrape_run.website_id) > 0;
                              ''', [run_id, run_id])
    return {'status': 'ok'}


@api_request
def api_start_scrape(db, website_id):
    cursor = yield db.execute("""SELECT
        (SELECT max(run_id) FROM scraper.t_scrape_run sr WHERE sr.website_id=tw.website_id AND finished IS NULL) AS run_id
        FROM scraper.t_website tw
        WHERE tw.website_id=%s;""", [website_id])
    active_run_id = cursor.fetchone().get('run_id')

    if active_run_id:
        raise Exception(f'Cannot create a scrape_run because previous scrape run for this website (run_id={active_run_id}) has not finished yet.')

    else:
        #finished failures scrape_runs
        cursor = yield db.execute("""UPDATE t_scrape_run sr SET finished=now(), status='failed'
                                     WHERE (SELECT count(*)
                                            FROM t_links_work lw
                                            WHERE lw.failures>=3 and lw.run_id=sr.run_id) >= 3 and website_id=%s""", [website_id])


        cursor = yield db.execute("""UPDATE scraper.t_website
                        SET next_scrape=now(), failure=NULL
                        WHERE website_id=%s
                        RETURNING *;""", [website_id])
        return cursor.fetchone()


@api_request
def api_suppliers(db):
    suppliers = {}

    cursor = yield db.execute('''
                            SELECT ts.supplier_id, ts.name as supplier_name, tw.name as website_name, tw.website_id
                            FROM scraper.t_supplier as ts
                            LEFT JOIN scraper.t_website tw ON tw.supplier_id=ts.supplier_id
                          ''')

    for supplier_row in cursor.fetchall():
        if supplier_row['supplier_id'] == 81:
            print(1)
        if supplier_row['supplier_name'] in suppliers:
            suppliers[supplier_row['supplier_name']]['websites'].append({'website_name': supplier_row['website_name'],
                                                                      'website_id': supplier_row['website_id']})
        else:
            suppliers[supplier_row['supplier_name']] = {'supplier_id': supplier_row['supplier_id'], 'websites': []}
            if supplier_row['website_name']:
                suppliers[supplier_row['supplier_name']]['websites'] = [{'website_name': supplier_row['website_name'],
                                                                      'website_id': supplier_row['website_id']}]
    return suppliers



@api_request
def api_add_supplier(db, supplier_name):
    cursor = yield db.execute('''SELECT count(*) as count
                                 FROM scraper.t_supplier
                                 WHERE name=%s''', [supplier_name])
    count_suppliers = cursor.fetchone()['count']
    if count_suppliers == 0:
        cursor = yield db.execute('INSERT INTO scraper.t_supplier (name)  '
                                  'VALUES (%s) '
                                  'RETURNING supplier_id;', [supplier_name])
        return cursor.fetchone()
    else:
        raise Exception(f'Supplier with name {supplier_name} already exists')



@api_request
def api_add_website(db, website_name, supplier_id, url):
    cursor = yield db.execute('''SELECT count(*) as count
                                 FROM scraper.t_website
                                 WHERE name=%s''', [website_name])
    count_websites = cursor.fetchone()['count']
    if count_websites == 0:
        cursor = yield db.execute('INSERT INTO scraper.t_website (name, supplier_id, url, scrape_interval)  '
                                  'VALUES (%s, %s, %s, %s) '
                                  'RETURNING website_id;', [website_name, supplier_id, url, 0])

        result = cursor.fetchone()
        website_id = result['website_id']

        cursor = yield db.execute(
            'INSERT INTO scraper.t_config '
            '(initial_url, website_id, custom_products, config_links, config_products) '
            'VALUES (%s,%s,%s,%s,%s) '
            'RETURNING website_id;',
            [url, website_id, '', json_encode({}), json_encode({})])

        return result

    else:
        raise Exception(f'Website with name {website_name} already exists')

@api_request
def api_get_config(db, website_id):
    cursor = yield db.execute('''
                               SELECT initial_url, config_links, config_products, dynamic_content
                               FROM t_config
                               WHERE website_id=%s
                              ''', [website_id])
    return cursor.fetchall()


@api_request
def api_set_config(db, website_id, initial_url, config_links, config_products, dynamic):
    cursor = yield db.execute('''
                               UPDATE t_config SET initial_url=%s, config_links=%s, 
                               config_products=%s, dynamic_content=%s
                               WHERE website_id=%s
                              ''', [initial_url, config_links, config_products, dynamic, website_id])
    return {'status': 'ok'}


@api_request
def api_data(db, website_id):
    if not website_id:
        return []

    cursor = yield db.execute('''
                               SELECT tpv.variant_id, tpv.product_code, tpv.additional, tp.name, tp.url,
                               tp.description, tp.category1, tp.category2, tp.category3,
                               tp.images, tp.additional AS product_additional
                               FROM scraper.t_product_variants tpv
                               INNER JOIN scraper.t_products tp ON tp.product_id=tpv.product_id
                               WHERE tpv.website_id=%s
                              ''', [website_id])
    return cursor.fetchall()

@api_request
def api_variant(db, variant_id):
    cursor = yield db.execute('''
                                   SELECT tpv.variant_id, tpv.product_code, tpv.additional, tp.name, tp.url,
                                   tp.description, tp.category1, tp.category2, tp.category3,
                                   tp.images, tp.additional AS product_additional
                                   FROM scraper.t_product_variants tpv
                                   INNER JOIN scraper.t_products tp ON tp.product_id=tpv.product_id
                                   WHERE tpv.variant_id=%s
                                  ''', [variant_id])
    return cursor.fetchall()

@api_request
def api_update_variant(db, variant_id, product_code, additional, name, url, description, category1, category2, category3, images):
    cursor = yield db.execute('''
                                  UPDATE scraper.t_product_variants SET product_code=%s, additional=%s WHERE variant_id=%s
                              ''', [product_code, additional, variant_id])

    cursor = yield db.execute('''
                                 UPDATE scraper.t_products tp SET name=%s, url=%s, description=%s, category1=%s,category2=%s,category3=%s
                                 FROM  scraper.t_product_variants tpv
                                 WHERE tpv.product_id=tp.product_id AND tpv.variant_id=%s                                                             
                             ''', [name, url, description, category1, category2, category3, variant_id])

    return {'status': 'ok'}


@api_request
def api_add_variant(db, website_id, product_code, additional, name, url, description, category1, category2, category3, images):
    cursor = yield db.execute('''
                                  INSERT INTO scraper.t_products (website_id, name, url, description, category1, category2, category3)
                                  VALUES (%s,%s,%s,%s,%s,%s,%s)
                                  RETURNING product_id;
                              ''', [website_id, name, url, description, category1, category2, category3])
    product_id = cursor.fetchone()['product_id']

    cursor = yield db.execute('''INSERT INTO  scraper.t_product_variants (product_id, website_id, product_code, additional)
                                 VALUES (%s,%s,%s,%s)
                                 RETURNING variant_id;                                                          
                             ''', [product_id, website_id, product_code, additional])

    return cursor.fetchone()


@api_request
def api_delete_variant(db, variant_id):
    cursor = yield db.execute('''
                                 DELETE FROM scraper.t_variant_images 
                                 WHERE variant_id=%s                                                             
                              ''', [variant_id])


    cursor = yield db.execute('SELECT product_id FROM scraper.t_product_variants WHERE variant_id=%s', [variant_id])
    product_id = cursor.fetchone()['product_id']

    cursor = yield db.execute('DELETE FROM scraper.t_product_variants WHERE variant_id=%s;', [variant_id])

    cursor = yield db.execute('''DELETE FROM scraper.t_products 
                                 WHERE product_id=%s AND 
                                 (SELECT count(*) FROM t_product_variants WHERE product_id=%s) = 0''', [product_id, product_id])

    return {'status': 'ok'}




@api_request
def api_get_settings(db, website_id):
    cursor = yield db.execute('''
                               SELECT scrape_interval, next_scrape
                               FROM t_website
                               WHERE website_id=%s
                              ''', [website_id])
    return cursor.fetchall()

@api_request
def api_set_settings(db, website_id, scrape_interval, next_scrape):

    cursor = yield db.execute('''
                               UPDATE t_website SET scrape_interval=%s, next_scrape=%s
                               WHERE website_id=%s
                              ''', [scrape_interval, next_scrape, website_id])
    return {'status': 'ok1'}




@api_request
def api_status(db, website_id):
    cursor = yield db.execute("SELECT count(*) AS active FROM t_scrape_run WHERE website_id=%s AND finished IS NULL", [website_id])
    return {'scrape_enabled': cursor.fetchone()['active'] == 0}
