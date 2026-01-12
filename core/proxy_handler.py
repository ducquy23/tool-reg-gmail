"""
Proxy handler for registration tasks.
"""
import random
import time
from typing import Optional, List, Dict


class ProxyHandler:
    """Handles proxy operations for registration tasks."""
    
    def __init__(self):
        self.proxy_list = []
        self.failed_proxies = set()
    
    def add_proxy(self, proxy_string: str):
        """Add a proxy to the list. Format: host:port or user:pass@host:port"""
        if proxy_string and proxy_string.strip():
            self.proxy_list.append(proxy_string.strip())
    
    def load_proxies_from_list(self, proxies: List[str]):
        """Load multiple proxies from a list."""
        for proxy in proxies:
            self.add_proxy(proxy)
    
    def get_random_proxy(self) -> Optional[str]:
        """Get a random proxy from the list."""
        if not self.proxy_list:
            return None
        
        available = [p for p in self.proxy_list if p not in self.failed_proxies]
        if not available:
            # Reset failed list if all proxies failed
            self.failed_proxies.clear()
            available = self.proxy_list
        
        return random.choice(available) if available else None
    
    def test_proxy(self, proxy_string: str) -> Dict[str, any]:
        """
        Test if a proxy is working.
        Returns dict with 'success', 'latency', 'error'
        """
        # Simulate proxy test
        time.sleep(random.uniform(0.1, 0.5))
        
        # Simulate 10% failure rate
        if random.random() < 0.1:
            self.failed_proxies.add(proxy_string)
            return {
                "success": False,
                "latency": None,
                "error": "Connection timeout"
            }
        
        latency = random.uniform(50, 500)  # ms
        return {
            "success": True,
            "latency": latency,
            "error": None
        }
    
    def use_proxy(self, proxy_string: str) -> Dict[str, any]:
        """
        Use a proxy for a request.
        Returns dict with 'success', 'error'
        """
        if not proxy_string:
            return {"success": True, "error": None}
        
        # Test proxy first
        test_result = self.test_proxy(proxy_string)
        if not test_result["success"]:
            return {
                "success": False,
                "error": test_result["error"]
            }
        
        # Simulate using proxy
        time.sleep(random.uniform(0.2, 0.8))
        
        # Simulate occasional proxy failures during use
        if random.random() < 0.05:  # 5% failure rate
            self.failed_proxies.add(proxy_string)
            return {
                "success": False,
                "error": "Proxy connection lost"
            }
        
        return {"success": True, "error": None}
    
    def mark_proxy_failed(self, proxy_string: str):
        """Mark a proxy as failed."""
        self.failed_proxies.add(proxy_string)
    
    def reset_failed_proxies(self):
        """Reset the failed proxies list."""
        self.failed_proxies.clear()
