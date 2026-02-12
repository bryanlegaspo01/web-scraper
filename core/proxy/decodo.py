"""Decodo Proxy Integration"""
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class ProxyConfig:
    host: str
    port: int
    username: str
    password: str

    @property
    def server(self) -> str:
        return f"{self.host}:{self.port}"


class DecodoProxy:
    """Decodo Proxy Service Integration"""
    
    DEFAULT_HOST = "us.decodo.com"
    DEFAULT_PORT = 10001
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        
    def get_config(self) -> ProxyConfig:
        """Get the proxy configuration object"""
        return ProxyConfig(
            host=self.config.get("host", self.DEFAULT_HOST),
            port=int(self.config.get("port", self.DEFAULT_PORT)),
            username=self.config.get("username", ""),
            password=self.config.get("password", "")
        )

    def get_playwright_proxy(self) -> Dict[str, str]:
        """Format proxy config for Playwright"""
        config = self.get_config()
        if not config.username or not config.password:
            return {}
            
        return {
            "server": f"http://{config.server}",
            "username": config.username,
            "password": config.password
        }
