"""Custom exceptions"""


class ScraperException(Exception):
    """Base scraper exception"""

    pass


class ProxyException(ScraperException):
    """Proxy-related errors"""

    pass


class ParserException(ScraperException):
    """Parsing errors"""

    pass
