"""Base parser class"""

from abc import ABC, abstractmethod


class BaseParser(ABC):
    """Base class for HTML parsers"""

    @abstractmethod
    def parse(self, html):
        """Parse HTML to normalized dict"""
        pass
