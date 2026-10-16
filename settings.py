"""
This module contains the application settings.
"""
import logging
import os

from tornado.options import define, options, Error

ROOT = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_ROOT = os.path.join(ROOT, 'react', 'build')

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
    xsrf_cookies=True,
    xsrf_cookie_kwargs=dict(samesite='Strict'),
    login_url="/",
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
