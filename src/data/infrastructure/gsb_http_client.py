"""
Data Infrastructure: GsbHttpClient

GSB WiFi Portal için HTTP istemcisi.
Tüm HTTP işlemlerini kapsüller, tek sorumluluk.
"""
import requests
from typing import Callable, Dict, Optional

from src.core.constants import AppConstants


class GsbHttpClient:
    """
    GSB WiFi Portal için HTTP istemcisi.
    
    Sorumluluklar:
    - Session yönetimi
    - HTTP GET/POST istekleri
    - Header yönetimi
    - Timeout yönetimi
    """
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': AppConstants.USER_AGENT
        })
        self._log_callback: Optional[Callable[[str], None]] = None
    
    def set_log_callback(self, callback: Optional[Callable[[str], None]]) -> None:
        """Log callback'i set eder"""
        self._log_callback = callback
    
    def _log(self, message: str) -> None:
        """Log mesajı gönderir"""
        print(f"[HTTP] {message}")
        if self._log_callback:
            self._log_callback(f"[HTTP] {message}\n")
    
    def get(self, url: str, timeout: int = AppConstants.DEFAULT_TIMEOUT) -> requests.Response:
        """HTTP GET isteği gönderir"""
        return self.session.get(url, timeout=timeout)
    
    def post(
        self, 
        url: str, 
        data: Dict, 
        headers: Optional[Dict] = None,
        timeout: int = AppConstants.DEFAULT_TIMEOUT
    ) -> requests.Response:
        """HTTP POST isteği gönderir"""
        return self.session.post(url, data=data, headers=headers, timeout=timeout)
    
    def post_ajax(self, url: str, data: Dict, referer: Optional[str] = None) -> requests.Response:
        """JSF AJAX POST isteği gönderir - Tarayıcı davranışını taklit eder"""
        headers = {
            'Accept': 'application/xml, text/xml, */*; q=0.01',  # Kritik!
            'Faces-Request': 'partial/ajax',
            'X-Requested-With': 'XMLHttpRequest',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'Origin': AppConstants.BASE_URL
        }
        # Referer base URL olmalı (tarayıcı böyle gönderiyor)
        headers['Referer'] = referer if referer else f"{AppConstants.BASE_URL}/"
        
        return self.post(url, data=data, headers=headers)
    
    def clear_cookies(self) -> None:
        """Tüm cookie'leri temizler"""
        self.session.cookies.clear()
        self._log("Cookie'ler temizlendi")
