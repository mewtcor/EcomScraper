"""
This module contains the application settings.
"""
import logging
import os

from tornado.options import define, options, Error

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC_ROOT = os.path.join(ROOT, 'static')
TEMPLATE_ROOT = os.path.join(ROOT, 'templates')

# Tornado command-line parsing.
# http://www.tornadoweb.org/en/stable/options.html
try:
    define("port", default=8080, help="run on the given port", type=int)
    define("debug", default=False, help="debug mode")
    options.parse_command_line()
except Error as ex:
    print(ex)


# Settings for tornado.web.Application
settings = dict(
    template_path=TEMPLATE_ROOT,
    static_path=STATIC_ROOT,
    # TODO: Enable it back before production.
    # xsrf_cookies=True,
    cookie_secret="uPdXMNxHih5627ByFi4J2IAO7uA5iRjbNFV4ko97",
    login_url="/login",
    debug=options.debug,
    compress_response=True  # Enable GZIP compression
)

if options.debug:
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)
    logging.debug('The application is starting in DEBUG mode.')
    # disable log messages
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("momoko").setLevel(logging.WARNING)
