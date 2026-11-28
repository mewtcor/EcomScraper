"""
This module contains:
Application class (http://www.tornadoweb.org/en/stable/web.html#application-configuration)
a DispatcherAsync class for asynchronous execution of Dispatcher,
and main() method that executes the webserver.
"""
import logging
import os
import re
import sys
import socket
import traceback
import secrets

from concurrent.futures import ThreadPoolExecutor

from rest_api.database import Database
import tornado.concurrent
import tornado.httpserver
import tornado.ioloop
import tornado.routing
import tornado.web
from psycopg2.extras import RealDictCursor
from tornado.options import options

from scraper.dispatcher import run_dispatcher, config
from scraper.http_tools import HttpTools
from settings import settings
from urls import url_patterns


class DispatcherAsync(object):
    """
    This class is needed to periodically execute blocking function "scraper.dispatcher.run_dispatcher" without blocking
    the whole server.
    The function "run_dispatcher_async()" is used as a periodic callback.
    http://www.tornadoweb.org/en/stable/ioloop.html#tornado.ioloop.PeriodicCallback
    """
    __instance = None
    __dispatcher_is_running = False
    __http_tools = None

    def __new__(cls, *args, **kwargs):
        if cls.__instance is None:
            cls.__instance = super(DispatcherAsync, cls).__new__(cls)
        return cls.__instance

    def __init__(self, http_tools, website_id=None):
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.io_loop = tornado.ioloop.IOLoop.current()
        self.__http_tools = http_tools
        self.website_id = website_id

    @tornado.concurrent.run_on_executor
    def run_dispatcher_async(self):
        if self.__dispatcher_is_running or config.DEBUG_PAUSE:
            # Too much flood from this log entry.
            # logging.debug('Previous instance of the Dispatcher is still working. Skipping execution.')
            return
        else:
            self.__dispatcher_is_running = True

            try:
                run_dispatcher(self.__http_tools, self.website_id)
            except Exception as disp_err:
                logging.error(f'An error has occurred during executing Dispatcher: \n{str(disp_err)}\n{traceback.format_exc()}')
            finally:
                self.__dispatcher_is_running = False


def build_allowed_hosts_pattern(extra_hosts=None):
    """Build a HostMatches regex for localhost, 127.0.0.1, and optional comma-separated ALLOWED_HOSTS."""
    if extra_hosts is None:
        extra_hosts = os.environ.get('ALLOWED_HOSTS', '')
    hosts = ['localhost', '127.0.0.1']
    for raw_host in extra_hosts.split(','):
        host = raw_host.strip()
        if host and host not in hosts:
            hosts.append(host)
    return '(' + '|'.join(re.escape(host) for host in hosts) + ')'


class EcomScraperApplication(tornado.web.Application):
    """
    Tornado Web Application that defines the web server
    """
    def __init__(self, allowed_hosts=None):
        self.db = None

        app_settings = {**settings, 'cookie_secret': secrets.token_bytes(32)}
        host_pattern = build_allowed_hosts_pattern(allowed_hosts)
        allowed_routes = [(tornado.routing.HostMatches(host_pattern), url_patterns)]
        tornado.web.Application.__init__(self, allowed_routes, **app_settings)
        logging.debug('Application instance has been created.')

    def __del__(self):
        if self.db:
            self.db.close()
            logging.debug('DB connection has been closed.')
        logging.debug('Application instance has been destroyed.')


def main():
    """
    Entry point to the application. Initializes the DB connection, Web server and periodic execution of the Dispatcher.
    """

    website_id = None
    if len(sys.argv) > 3:
        website_id = sys.argv[3].split('=')[1]

    try:
        tornado_app = None
        try:
            tornado_app = EcomScraperApplication()
        except Exception as ex:
            logging.error(ex)
            quit()

        main_loop = tornado.ioloop.IOLoop.instance()

        db_url = config.DATABASE_URL
        if not db_url:
            raise Exception('DATABASE_URL not found.')

        if not config.USER_AGENT:
            raise Exception('USER_AGENT not found.')

        # Establishing one global async DB connection across all handlers
        logging.info('Connecting to the DB...')
        try:
            tornado_app.db = Database(db_url)

            main_loop.run_sync(tornado_app.db.connect)

        except Exception as db_conn_exception:
            raise Exception('Unable to connect to the configured database') from db_conn_exception

        # Setting up periodical execution of the Dispatcher (every 10 seconds by default, <1 means DISABLED)
        http_tools = HttpTools()

        dispatcher = DispatcherAsync(http_tools, website_id=website_id)

        if config.DISPATCHER_RUN_INTERVAL < 1:
            logging.debug(
                f'DISPATCHER_RUN_INTERVAL = {config.DISPATCHER_RUN_INTERVAL},'
                f' automatic execution of Dispatcher is disabled!')
        else:
            tornado.ioloop.PeriodicCallback(dispatcher.run_dispatcher_async,
                                            config.DISPATCHER_RUN_INTERVAL * 1000).start()

        # Running HTTP server
        http_server = tornado.httpserver.HTTPServer(tornado_app)
        http_server.listen(options.port, address='127.0.0.1')

        # TODO: Change THIS to more correct code to get the IP of the Tornado Web Server for all OS
        print(f"UI ready: http://127.0.0.1:{options.port}", flush=True)

        main_loop.start()

    except KeyboardInterrupt:
        logging.info('Tornado has been stopped by user.')
    except Exception as ex:
        logging.error(f'Unable to start Tornado Web Server: {ex}')


if __name__ == '__main__':
    logging.info("Executing Tornado Web Server...")
    main()
