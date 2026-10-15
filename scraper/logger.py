import logging

from psycopg2.extras import wait_select

#TEST3
# List of syslog severity levels
CRITICAL = 50
FATAL = CRITICAL
ERROR = 40
WARNING = 30
WARN = WARNING
INFO = 20
DEBUG = 10


FORMAT = '[%(levelname)s %(asctime)s %(module)s] %(message)s'
logging.basicConfig(format=FORMAT, datefmt='%d.%m.%Y %H:%M:%S')


# Pass log message through Python's print() function. Such logs are collected by Heroku's Logplex.
# Log format: [Severity] [Module name] [Scrape run number] [Entry text]
# A real life example of this function is below, in the exception handler in add_log_entry_to_db()
def log_to_console(severity, module, scrape_run, text='', website_name=''):
    log_text = f'{module}, [{website_name}], {scrape_run}, {text}' if website_name else f'{module}, {scrape_run}, {text}'
    if severity == CRITICAL:
        logging.critical(log_text)
    elif severity == ERROR:
        logging.error(log_text)
    elif severity == WARNING:
        logging.warning(log_text)
    elif severity == INFO:
        logging.info(log_text)
    elif severity == DEBUG:
        logging.debug(log_text)
    else:
        print(log_text)

        # print(SeverityLevel(severity).name, module, scrape_run, text)


# Add log entry into the Postgres database. Database connection (pool) is handled by instance of DBManager class that
# should be passed from Dispatcher module as a reference: db_manager_instance = DBManager()
# [http://stackoverflow.com/questions/13487976/are-classes-in-python-3-passed-by-reference]
def log_to_db(acur, run_id, url, server_answer='', answer_code=None):
    wait_select(acur.connection)
    if answer_code:
        acur.execute('INSERT INTO scraper.t_run_log (run_id, url, server_answer, answer_code) VALUES (%s, %s, %s, %s);',
                     (run_id, url, server_answer, answer_code))
    else:
        acur.execute('INSERT INTO scraper.t_run_log (run_id, url, server_answer) VALUES (%s, %s, %s);',
                     (run_id, url, server_answer))


def set_log_result(acur, run_id, url, product_name, category_links_count, product_link_count):
    wait_select(acur.connection)

    result = f'Product found: {product_name} Categories links found: {category_links_count}, ' \
             f'Product links found: {product_link_count}'
    acur.execute('UPDATE scraper.t_run_log SET result=%s WHERE run_id=%s and url=%s', (result, run_id, url))
