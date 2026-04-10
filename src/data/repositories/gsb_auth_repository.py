"""
Data Repository: GsbAuthRepository

GSB WiFi Portal için AuthRepository implementasyonu.
Helper sınıfları kullanarak temiz, tek sorumluluğa sahip yapı.
"""
import os
import time
from typing import Callable, Optional

import requests

from src.core.constants import AppConstants, DEBUG
from src.data.infrastructure.gsb_http_client import GsbHttpClient
from src.data.infrastructure.jsf_parser import JsfParser
from src.domain.entities.connection_status import ConnectionStatus
from src.domain.entities.user import User
from src.domain.repositories.auth_repository import AuthRepository


class GsbAuthRepository(AuthRepository):
    """
    GSB WiFi Portal için AuthRepository implementasyonu.
    
    Dependency'ler:
    - GsbHttpClient: HTTP işlemleri
    - JsfParser: HTML parsing
    """
    
    def __init__(self, http_client: Optional[GsbHttpClient] = None):
        self._http = http_client or GsbHttpClient()
        self._log_callback: Optional[Callable[[str], None]] = None
        self._running = False
    
    def set_log_callback(self, callback: Optional[Callable[[str], None]]) -> None:
        self._log_callback = callback
        self._http.set_log_callback(callback)
    
    def stop(self) -> None:
        self._running = False
    
    def _log(self, message: str) -> None:
        """Log mesajı gönderir"""
        print(f"[*] {message}")
        if self._log_callback:
            self._log_callback(f"[*] {message}\n")
    
    def _save_debug_html(self, content: str, filename: str) -> None:
        """Debug modunda HTML kaydeder"""
        if not DEBUG:
            return
        try:
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            if not os.path.exists(desktop):
                desktop = os.path.join(os.path.expanduser("~"), "Documents")
            path = os.path.join(desktop, filename)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self._log(f"DEBUG: {path}")
        except Exception as e:
            self._log(f"DEBUG kaydedilemedi: {e}")
    
    # === PRIVATE HELPERS ===
    
    def _build_ajax_payload(self, button_id: str, view_state: str) -> dict:
        """JSF AJAX payload oluşturur - Tarayıcı davranışına uygun"""
        form_id = JsfParser.extract_form_id(button_id)
        return {
            'javax.faces.partial.ajax': 'true',
            'javax.faces.source': button_id,
            'javax.faces.partial.execute': '@all',
            # NOT: javax.faces.partial.render gönderilmiyor (tarayıcı da göndermiyor)
            button_id: button_id,
            form_id: form_id,
            'javax.faces.ViewState': view_state
        }
    
    def _handle_max_devices(self, html_content: str) -> bool:
        """Maksimum cihaz limitini yönetir"""
        try:
            view_state = JsfParser.extract_view_state(html_content)
            if not view_state:
                self._log("ViewState bulunamadı (Max Device)")
                return False

            button_id = "j_idt20:0:j_idt28:j_idt29"
            if button_id not in html_content:
                found_id = JsfParser.find_ui_button_id(html_content)
                if found_id:
                    button_id = found_id

            payload = self._build_ajax_payload(button_id, view_state)
            
            self._log("Cihaz limiti - oturum sonlandırılıyor...")
            response = self._http.post_ajax(AppConstants.MAX_DEVICE_POST_URL, payload)
            
            if response.status_code == 200:
                self._log("Eski oturum sonlandırıldı")
                self._http.clear_cookies()
                return True
            return True

        except requests.exceptions.ConnectionError:
            self._log("Bağlantı hatası: GSB ağı erişilemez")
            return False
        except Exception as e:
            self._log(f"Max device hatası: {e}")
            return False
    
    def _trigger_start_button(self, html_content: str):
        """Dashboard'daki Start butonunu tetikler"""
        target_id = "servisUpdateForm:j_idt136"
        button_id = None
        
        if target_id in html_content:
            button_id = target_id
        else:
            button_id = JsfParser.find_button_id(
                html_content, 
                ["Start", "Başlat", "ui-icon-play"]
            )
        
        if not button_id:
            self._save_debug_html(html_content, "debug_no_start.html")
            return False

        view_state = JsfParser.extract_view_state(html_content)
        if not view_state:
            return False

        payload = self._build_ajax_payload(button_id, view_state)

        try:
            response = self._http.post_ajax(
                AppConstants.DASHBOARD_URL, 
                payload, 
                referer=AppConstants.DASHBOARD_URL
            )
            
            if AppConstants.MAX_DEVICE_URL in response.text:
                return "MAX_DEVICE"
            
            return response.status_code == 200
                
        except Exception as e:
            self._log(f"Start hatası: {e}")
            return False
    
    def _wait_for_login_page(self, timeout: int = AppConstants.WAIT_FOR_LOGIN_TIMEOUT) -> bool:
        """Login sayfasının hazır olmasını bekler"""
        self._log("Login sayfası bekleniyor...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if not self._running:
                return False
            try:
                response = self._http.get(AppConstants.LOGIN_URL, timeout=10)
                
                if AppConstants.MAX_DEVICE_URL in response.url:
                    time.sleep(1)
                    continue
                
                if "j_username" in response.text:
                    self._log("Login sayfası hazır")
                    return True
                
                time.sleep(1)
            except Exception as e:
                self._log(f"Bekleme hatası: {e}")
                time.sleep(1)
                
        self._log("Timeout: Login sayfası yüklenemedi")
        return False
    
    # === PUBLIC INTERFACE ===
    
    def login(self, user: User) -> bool:
        """Kullanıcı girişi yapar"""
        if not user.is_valid:
            self._log("Hata: Kullanıcı bilgileri eksik")
            return False
        
        self._running = True
        self._log("Giriş öncesi oturum kontrol ediliyor...")
        self.logout()
        
        self._log(f"Giriş: {user.username}")
        
        try:
            # Mevcut oturum kontrolü
            try:
                response = self._http.get(AppConstants.DASHBOARD_URL, timeout=10)
                if JsfParser.contains_success_indicators(response.text, ["End Session", "Kalan Kota"]):
                    self._log("Oturum zaten açık")
                    self._trigger_start_button(response.text)
                    return True
            except Exception:
                pass

            # Login POST
            form_data = {'j_username': user.username, 'j_password': user.password}
            self._log("Login isteği gönderiliyor...")
            response = self._http.post(AppConstants.LOGIN_URL, data=form_data)
            
            # Max device check
            if AppConstants.MAX_DEVICE_URL in response.url or AppConstants.MAX_DEVICE_URL in response.text:
                self._log("Cihaz limiti tespit edildi")
                if self._handle_max_devices(response.text):
                    if self._wait_for_login_page():
                        if not self._running:
                            return False
                        return self.login(user)
                return False
            
            # Login failed?
            if JsfParser.contains_login_form(response.text):
                if "Hatali kullanici" in response.text:
                    self._log("Giriş Başarısız: Bilgiler hatalı")
                    return False
                
                result = self._trigger_start_button(response.text)
                if result == "MAX_DEVICE":
                    if self._handle_max_devices(response.text):
                        if not self._running:
                            return False
                        return self.login(user)
                elif result:
                    self._log("Start tetiklendi, giriş kabul edildi")
                    return True
                return False

            # Success?
            if JsfParser.contains_success_indicators(response.text, AppConstants.SUCCESS_INDICATORS):
                self._log("Giriş başarılı")
                self._trigger_start_button(response.text)
                return True
                
            return False

        except requests.exceptions.ConnectionError:
            self._log("Bağlantı hatası: İnternet yok")
            return False
        except Exception as e:
            self._log(f"Kritik hata: {e}")
            return False
        finally:
            self._running = False
    
    def logout(self) -> bool:
        """
        Oturumu sonlandırır.
        
        Strateji (3 aşamalı):
        1. AJAX POST - Sunucu tarafında session invalidate tetikle
        2. /logout GET - Redirect zincirini takip et
        3. Cookie temizle - Yerel session temizle
        """
        self._log("Çıkış başlatılıyor...")
        try:
            # 1. Dashboard'a eriş ve ViewState al
            try:
                response = self._http.get(AppConstants.DASHBOARD_URL, timeout=10)
            except requests.exceptions.ConnectionError:
                self._log("GSB ağına bağlı değil")
                return False

            # Oturum zaten kapalı mı?
            if "j_username" in response.text:
                self._log("Oturum zaten kapalı")
                self._http.clear_cookies()
                return True
            
            html = response.text
            view_state = JsfParser.extract_view_state(html)
            
            # 2. AJAX POST - End Session butonu simülasyonu
            if view_state:
                button_id = "servisUpdateForm:j_idt140"
                if button_id not in html:
                    found_id = JsfParser.find_button_id(html, ["End Session", "End", "Bitir"])
                    if found_id:
                        button_id = found_id
                
                payload = self._build_ajax_payload(button_id, view_state)
                self._log("AJAX çıkış isteği gönderiliyor...")
                
                try:
                    self._http.post_ajax(
                        AppConstants.DASHBOARD_URL, 
                        payload, 
                        referer=AppConstants.DASHBOARD_URL
                    )
                except Exception as e:
                    self._log(f"AJAX hatası (devam ediliyor): {e}")
            
            # 3. /logout endpoint'e git - bu redirect zincirini tetikler
            self._log("Logout endpoint'e gidiliyor...")
            logout_success = False
            try:
                logout_response = self._http.get(AppConstants.LOGOUT_URL, timeout=10)
                self._log(f"Redirect: {logout_response.url}")
                
                # cikisSon veya login sayfasına redirect = BAŞARI
                if "cikisSon" in logout_response.url or "login" in logout_response.url:
                    logout_success = True
                elif "Exiting" in logout_response.text or "j_username" in logout_response.text:
                    logout_success = True
                    
            except Exception as e:
                self._log(f"Logout GET hatası: {e}")
            
            # 4. Cookie'leri temizle
            self._http.clear_cookies()
            
            # 5. Sonuç
            if logout_success:
                self._log("Çıkış başarılı!")
                return True
            else:
                self._log("Çıkış tamamlandı (cookie temizlendi)")
                return True  # Cookie temizlendi, yerel olarak çıkış yapıldı

        except Exception as e:
            self._log(f"Çıkış hatası: {e}")
            return False
    
    def check_status(self) -> ConnectionStatus:
        """Bağlantı durumunu kontrol eder"""
        try:
            response = self._http.get(AppConstants.DASHBOARD_URL, timeout=AppConstants.SHORT_TIMEOUT)
            
            if "j_username" in response.text:
                return ConnectionStatus.OFFLINE
            
            if JsfParser.contains_success_indicators(response.text, AppConstants.DASHBOARD_INDICATORS):
                return ConnectionStatus.ONLINE
            
            return ConnectionStatus.UNKNOWN
            
        except requests.exceptions.ConnectionError:
            return ConnectionStatus.OFFLINE
        except Exception:
            return ConnectionStatus.UNKNOWN
