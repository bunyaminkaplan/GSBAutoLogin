"""
GSBAutoLogin - Merkezi Sabitler Modülü

Tüm uygulama genelinde kullanılan sabitler burada tanımlanır.
Magic string/number kullanımını önlemek için bu modülü import edin.
"""
import os


class AppConstants:
    """Uygulama geneli sabitler"""
    
    # GSB WiFi Portal URLs
    BASE_URL = "https://wifi.gsb.gov.tr"
    LOGIN_URL = f"{BASE_URL}/login/j_spring_security_check"
    DASHBOARD_URL = f"{BASE_URL}/index.html"
    LOGOUT_URL = f"{BASE_URL}/logout"  # Doğrudan logout endpoint
    MAX_DEVICE_URL = "maksimumCihazHakkiDolu.html"
    MAX_DEVICE_POST_URL = f"{BASE_URL}/maksimumCihazHakkiDolu.html"
    
    # Timeouts (seconds)
    DEFAULT_TIMEOUT = 15
    SHORT_TIMEOUT = 5
    WAIT_FOR_LOGIN_TIMEOUT = 30
    LOGOUT_VERIFY_TIMEOUT = 10
    
    # Keyring
    SERVICE_NAME = "GSBWifiAutologin"
    
    # User Agent
    USER_AGENT = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
    
    # Success Indicators (Login verification)
    SUCCESS_INDICATORS = [
        "End Session", 
        "Kalan Kota", 
        "Hoşgeldiniz", 
        "Last Login", 
        "Start Date", 
        "Total Quota"
    ]
    
    # Dashboard Indicators (Connection check)
    DASHBOARD_INDICATORS = [
        "End Session", 
        "Kalan Kota", 
        "Hoşgeldiniz", 
        "Start", 
        "Başlat", 
        "Stop", 
        "Durdur"
    ]


class UIConstants:
    """UI ile ilgili sabitler"""
    
    # Colors
    COLOR_SUCCESS = "#2CC985"
    COLOR_SUCCESS_HOVER = "#26ad72"
    COLOR_ERROR = "#FF4B4B"
    COLOR_ERROR_HOVER = "#d63e3e"
    COLOR_WARNING = "orange"
    COLOR_NEUTRAL = "gray"
    
    # Window dimensions
    MAIN_WINDOW_WIDTH = 400
    MAIN_WINDOW_HEIGHT = 620
    LOG_WINDOW_WIDTH = 500
    LOG_WINDOW_HEIGHT = 400
    
    # Widget dimensions
    INPUT_WIDTH = 280
    INPUT_HEIGHT = 40
    BUTTON_WIDTH = 280
    BUTTON_HEIGHT = 45
    
    # Fonts
    TITLE_FONT_SIZE = 26
    BUTTON_FONT_SIZE = 15
    STATUS_FONT_SIZE = 12
    LOG_FONT_SIZE = 12
    LOG_FONT_FAMILY = "Courier"


# Debug Mode - Environment variable'dan kontrol edilir
# Kullanım: GSB_DEBUG=true python main.py
DEBUG = os.getenv("GSB_DEBUG", "false").lower() == "true"
