"""
Mapping URLs to Handlers.
"""
from handlers import *
from pathlib import Path

url_patterns = [
    (r'/ui-static/(.*)', tornado.web.StaticFileHandler,
     {'path': str(Path(__file__).resolve().parent / 'react' / 'build' / 'static')}),

    (r'/', IndexPageHandler),
    (r'/api/v1/runs/?(\w*)/?', ScrapeRunsApiHandler),
    (r'/api/v1/logs/?(\w*)/?', LogsApiHandler),
    (r'/api/v1/terminal-logs/', TerminalLogsApiHandler),
    (r'/api/v1/links/?(\w*)/?', LinksApiHandler),
    (r'/api/v1/suppliers/', SuppliersApiHandler),
    (r'/api/v1/websites/', WebsitesApiHandler),
    (r'/api/v1/data/?(\w*)/?', DataApiHandler),
    (r'/api/v1/variants/?(\w*)/?', VariantsApiHandler),
    (r'/api/v1/config/?(\w*)/?', ConfigApiHandler),
    (r'/api/v1/settings/?(\w*)/?', SettingsApiHandler),
    (r'/api/v1/status/?(\w*)/?', StatusApiHandler),
    (r'/api/v1/process/', ProcessApiHandler),
    (r'/api/v1/selector-picker/', SelectorPickerApiHandler),
    (r'/api/v1/csv/?(\d*)/?', GetScrapingResultsHandler),

]
