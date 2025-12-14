import requests
import re
import time
import os
from urllib.parse import urlparse

class AuthService:
    def __init__(self, log_callback=None):
        self.session = requests.Session()
        self.log_callback = log_callback
        
        # URLs
        self.base_url = "https://wifi.gsb.gov.tr"
        self.login_url = "https://wifi.gsb.gov.tr/login/j_spring_security_check"
        self.dashboard_url = "https://wifi.gsb.gov.tr/index.html"
        self.redirect_limit_url = "maksimumCihazHakkiDolu.html"
        self.redirect_limit_post_url = "https://wifi.gsb.gov.tr/maksimumCihazHakkiDolu.html"
        
        self.running = False

    def log(self, message):
        print(f"[*] {message}")
        if self.log_callback:
            self.log_callback(f"[*] {message}\n")

    def _get_debug_path(self, filename):
        """Returns a safe path (Desktop) for saving debug files."""
        try:
            # Masaüstü yolunu bul
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            if not os.path.exists(desktop):
                # Fallback to Documents
                desktop = os.path.join(os.path.expanduser("~"), "Documents")
            
            return os.path.join(desktop, filename)
        except Exception:
            return filename

    def save_debug_html(self, content, filename="debug_last_response.html"):
        try:
            full_path = self._get_debug_path(filename)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            self.log(f"DEBUG: Sayfa kaydedildi: {full_path}")
        except Exception as e:
            self.log(f"DEBUG: HTML kaydedilemedi ({filename}): {e}")

    def _logged_post(self, url, data, headers=None, timeout=15):
        """Wrapper for post requests to log detailed info."""
        self.log(f"--- HTTP POST ISTIFI ---")
        self.log(f"URL: {url}")
        
        # Log data (hide password)
        log_data = data.copy() if isinstance(data, dict) else data
        if isinstance(log_data, dict) and 'j_password' in log_data:
            log_data['j_password'] = '***'
        self.log(f"DATA: {log_data}")
        
        if headers:
            # Simplified header log
            self.log(f"HEADERS: {headers.get('Referer', 'No-Referer')} | {headers.get('User-Agent', '')[:30]}...")
            
        self.log("------------------------")
        
        try:
            return self.session.post(url, data=data, headers=headers, timeout=timeout)
        except Exception as e:
            self.log(f"POST isteği gönderilirken hata: {e}")
            raise e

    def stop(self):
        self.running = False

    def wait_for_login_page(self, timeout=30):
        self.log("Giriş sayfasının hazırlanması bekleniyor...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if not self.running: return False
            try:
                response = self.session.get(self.login_url, timeout=10)
                
                if self.redirect_limit_url in response.url or self.redirect_limit_url in response.text:
                    time.sleep(1)
                    continue
                
                if "j_username" in response.text or "Giriş Yap" in response.text:
                    self.log("Giriş sayfası hazır.")
                    return True
                
                time.sleep(1)
            except requests.exceptions.RequestException as e:
                self.log(f"Bekleme sırasında ağ hatası: {e}")
                time.sleep(1)
            except Exception as e:
                self.log(f"Bekleme sırasında hata: {e}")
                time.sleep(1)
                
        self.log("Zaman aşımı! Giriş sayfası yüklenemedi.")
        return False

    def _extract_view_state(self, content):
        view_state_match = re.search(r'name="javax\.faces\.ViewState".*?value="([^"]+)"', content)
        if not view_state_match:
            view_state_match = re.search(r'id="[^"]*javax\.faces\.ViewState.*?value="([^"]+)"', content)
        
        return view_state_match.group(1) if view_state_match else None

    def _find_button_id(self, html_content, keywords, fallback_id=None):
        try:
            for keyword in keywords:
                pattern = f'<button[^>]+id="([^"]+)"[^>]*>.*{keyword}.*?</button>'
                matches = re.findall(pattern, html_content, re.IGNORECASE | re.DOTALL)
                if matches:
                    self.log(f"DEBUG: Buton bulundu (Keyword: {keyword}): {matches[0]}")
                    return matches[0]
            return fallback_id
        except Exception:
            return fallback_id

    def handle_max_devices(self, html_content):
        try:
            view_state = self._extract_view_state(html_content)
            if not view_state:
                self.log("Sayfa içinde ViewState bulunamadı (Max Device Handling).")
                return False

            button_id = "j_idt20:0:j_idt28:j_idt29"
            if button_id not in html_content:
                match = re.search(r'<button[^>]+id="([^"]+)"[^>]+class="[^"]*ui-button[^"]*"', html_content)
                if match:
                    button_id = match.group(1)

            form_id = button_id.rsplit(':', 1)[0]

            payload = {
                'javax.faces.partial.ajax': 'true',
                'javax.faces.source': button_id,
                'javax.faces.partial.execute': '@all',
                'javax.faces.partial.render': '@all',
                button_id: button_id,
                form_id: form_id,
                'javax.faces.ViewState': view_state
            }

            headers = {
                'Faces-Request': 'partial/ajax',
                'X-Requested-With': 'XMLHttpRequest',
                'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'
            }
            
            self.log("Cihaz limiti oturum sonlandırma isteği...")
            response = self._logged_post(self.redirect_limit_post_url, data=payload, headers=headers)
            
            if response.status_code == 200:
                self.log("Oturum sonlandırma başarılı.")
                self.session.cookies.clear()
                return True
            return True

        except requests.exceptions.ConnectionError:
            self.log("Bağlantı Hatası: GSB ağı erişilemez.")
            return False
        except Exception as e:
            self.log(f"Cihaz sınırı hatası: {e}")
            return False

    def trigger_start_button(self, html_content):
        self.log("DEBUG: 'Start' butonu aksiyonu başlatılıyor...")
        
        target_id = "servisUpdateForm:j_idt136"
        button_id = None
        
        if target_id in html_content:
             self.log(f"DEBUG: Hedef ID ({target_id}) sayfada bulundu.")
             button_id = target_id
        else:
             self.log(f"DEBUG: Hedef ID ({target_id}) bulunamadı, alternatif aranıyor...")
             button_id = self._find_button_id(html_content, ["Start", "Başlat", "ui-icon-play"], None)
        
        if not button_id:
            self.log("DEBUG: Start butonu tespit edilemedi.")
            self.save_debug_html(html_content, "debug_no_start_btn.html")
            return False

        self.log(f"DEBUG: Tetiklenecek Buton: {button_id}")
        
        view_state = self._extract_view_state(html_content)
        if not view_state:
            self.log("DEBUG: ViewState eksik.")
            return False

        form_id = button_id.split(':')[0] if ':' in button_id else "servisUpdateForm"

        payload = {
            'javax.faces.partial.ajax': 'true',
            'javax.faces.source': button_id,
            'javax.faces.partial.execute': '@all',
            'javax.faces.partial.render': '@all',
            button_id: button_id,
            form_id: form_id,
            'javax.faces.ViewState': view_state
        }
        
        headers = {
            'Faces-Request': 'partial/ajax',
            'X-Requested-With': 'XMLHttpRequest',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'Origin': self.base_url,
            'Referer': self.dashboard_url
        }

        try:
            response = self._logged_post(self.dashboard_url, data=payload, headers=headers)
            
            if self.redirect_limit_url in response.text or "maksimum" in response.text.lower():
                self.log("Uyarı: Start işlemi Cihaz Limitine takıldı.")
                return "MAX_DEVICE"
            
            if response.status_code == 200:
                self.log("Start komutu başarıyla işlendi (200 OK).")
                return True
            else:
                self.log(f"Start komutu başarısız (Kod: {response.status_code}).")
                self.save_debug_html(response.text, "debug_start_error.html")
                return False
                
        except Exception as e:
            self.log(f"Start aksiyon hatası: {e}")
            return False

    def login(self, username, password):
        self.running = True
        self.log(f"Giriş Başlatılıyor: {username}")
        
        try:
            # 0. Session Init
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })
            
            try:
                response_init = self.session.get(self.dashboard_url, timeout=10)
                if "End Session" in response_init.text or "Kalan Kota" in response_init.text:
                    self.log("Oturum zaten açık.")
                    self.trigger_start_button(response_init.text)
                    return True
            except Exception as e:
                self.log(f"Ön kontrol pas geçildi: {e}")

            # B. Standard Login
            form_data = {
                'j_username': username,
                'j_password': password
            }
            
            self.log("Login POST isteği gönderiliyor...")
            response = self._logged_post(self.login_url, data=form_data)
            
            if self.redirect_limit_url in response.url or self.redirect_limit_url in response.text:
                self.log("Maksimum cihaz sınırı tespit edildi.")
                if self.handle_max_devices(response.text):
                    if self.wait_for_login_page():
                        self.log("Tekrar deneniyor...")
                        if not self.running: return False
                        return self.login(username, password)
                    else:
                        self.log("Giriş sayfasına dönülemedi.")
                        return False
            
            self.log(f"Sunucu Yanıtı: {response.status_code}")
            
            # 1. Failed?
            if "j_username" in response.text and "j_password" in response.text:
                 if "Hatali kullanici adi" in response.text:
                    self.log("Giriş Başarısız: Bilgiler hatalı.")
                    return False
                 else:
                     self.log("Giriş Başarısız: Hala giriş ekranındayız.")
                     
                     self.log("DEBUG: Start butonu (Fallback) deneniyor...")
                     self.save_debug_html(response.text, "debug_failed_login.html")
                     
                     result = self.trigger_start_button(response.text)
                     
                     if result == "MAX_DEVICE":
                         self.log("Start -> Cihaz Limiti hatası. Yeniden deneniyor...")
                         if self.handle_max_devices(response.text):
                             if not self.running: return False
                             return self.login(username, password)
                     elif result:
                         self.log("Start butonu başarıyla tetiklendi. Giriş kabul edildi.")
                         return True
                     
                     return False

            # 2. Success?
            success_indicators = ["End Session", "Kalan Kota", "Hoşgeldiniz", "Last Login", "Start Date", "Total Quota"]
            is_logged_in = any(indicator in response.text for indicator in success_indicators) or response.status_code == 200
            
            if is_logged_in:
                self.log("Giriş doğrulandı. İnternet durumu kontrol ediliyor...")
                self.trigger_start_button(response.text)
                return True
                
            return False

        except requests.exceptions.ConnectionError:
            self.log("Bağlantı Hatası: İnternet yok.")
            return False
        except Exception as e:
            self.log(f"Kritik Hata: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            self.running = False

    def logout_dashboard(self):
        self.log("Çıkış başlatılıyor (v4.0 wait-logic)...")
        try:
            try:
                response_dash = self.session.get(self.dashboard_url, timeout=10)
            except requests.exceptions.ConnectionError:
                self.log("Hata: GSB ağına bağlı değilsiniz.")
                return False

            html_content = response_dash.text
            view_state = self._extract_view_state(html_content)
            
            if not view_state:
                self.log("Çıkış için ViewState bulunamadı (Oturum zaten kapalı olabilir).")
                self.session.cookies.clear()
                return True

            # 1. IDENTIFY TARGET BUTTON
            button_id = "servisUpdateForm:j_idt140"
            
            if button_id not in html_content:
                self.log(f"Uyarı: Hedef ID ({button_id}) sayfada bulunamadı! Yine de denenecek.")
                alt_id = self._find_button_id(html_content, ["End Session", "End", "Bitir"], None)
                if alt_id:
                    button_id = alt_id

            form_id = button_id.split(':')[0] if ':' in button_id else "servisUpdateForm"
            
            payload = {
                'javax.faces.partial.ajax': 'true',
                'javax.faces.source': button_id,
                'javax.faces.partial.execute': '@all',
                'javax.faces.partial.render': '@all',
                button_id: button_id,
                form_id: form_id,
                'javax.faces.ViewState': view_state
            }
             
            headers = {
                'Faces-Request': 'partial/ajax',
                'X-Requested-With': 'XMLHttpRequest',
                'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
                'Origin': self.base_url,
                'Referer': self.dashboard_url
            }

            self.log("Çıkış isteği gönderiliyor...")
            self._logged_post(self.dashboard_url, data=payload, headers=headers)
            
            # 2. SMART VERIFICATION LOOP (10 Saniye)
            self.log("Çıkışın tamamlanması için bekleniyor (Smart Wait)...")
            
            start_time = time.time()
            success = False
            
            while time.time() - start_time < 10:
                try:
                    verify_resp = self.session.get(self.dashboard_url, timeout=5)
                    
                    # Başarılı çıkış belirtileri:
                    # - Login formunun gelmesi ("j_username" inputunun olması)
                    # - "End Session" butonunun ARTIK OLMAMASI
                    
                    if "j_username" in verify_resp.text or "Giriş Yap" in verify_resp.text:
                        self.log("BAŞARILI: Giriş ekranı tespit edildi.")
                        success = True
                        break
                    
                    if "End Session" not in verify_resp.text:
                        # Eğer End Session gitti ama login form gelmediyse, belki Exiting sayfasındayızdır.
                        # Biraz daha bekleyelim veya başarılı kabul edelim.
                        # Amaç butonun gitmesi olduğu için bunu da başarı sayabiliriz ama emin olmak için döngüye devam da edebiliriz.
                        # Şimdilik: Buton gittiyse büyük ihtimalle çıkış sürecindedir.
                        self.log("Bilgi: 'End Session' butonu kayboldu. (Çıkış sürecinde)")
                        success = True
                        break
                        
                    self.log("Bekleniyor... (Oturum hala aktif görünüyor)")
                    time.sleep(1.5)
                    
                except Exception as e:
                    self.log(f"Kontrol sırasında hata: {e}")
                    time.sleep(1)

            self.session.cookies.clear()
            self.log("Yerel oturum temizlendi.")
            
            if success:
                return True
            else:
                self.log("HATA: 10 saniye beklendi ancak çıkış doğrulanamadı.")
                try:
                     # Son durumu kaydet
                     final_check = self.session.get(self.dashboard_url)
                     self.save_debug_html(final_check.text, "debug_logout_timeout.html")
                except: pass
                return False

        except Exception as e:
            self.log(f"Çıkış işlem hatası: {e}")
            return False

    def check_connection_status(self):
        """
        Lightweight check to see if we are logged in or not.
        Returns: "ONLINE", "OFFLINE", or "UNKNOWN"
        """
        try:
            # Short timeout, we just want a quick peek
            response = self.session.get(self.dashboard_url, timeout=5)
            
            # 1. Login Formu Var mı? (j_username inputu)
            if "j_username" in response.text:
                return "OFFLINE"
            
            # 2. Login olmuş mu? (End Session, Kalan Kota vs.)
            # VEYA Start/Stop butonları var mı? (Bunlar varsa dashboard'dayız demektir)
            indicators = ["End Session", "Kalan Kota", "Hoşgeldiniz", "Start", "Başlat", "Stop", "Durdur"]
            if any(x in response.text for x in indicators):
                return "ONLINE"
            
            # Emin olamadık
            return "UNKNOWN"
            
        except requests.exceptions.ConnectionError:
            return "OFFLINE" # Wi-Fi bağlı değil veya internet yok
        except Exception:
            return "UNKNOWN"

