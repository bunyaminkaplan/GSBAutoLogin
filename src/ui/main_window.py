"""
GSB Wifi Otomatik Giriş - Ana Pencere

Bu View sadece ViewModel'i dinler ve state'e göre render eder.
İş mantığı içermez, "aptal" bir View'dır.
"""
import customtkinter as ctk
from tkinter import messagebox

from src.core.constants import UIConstants
from src.presentation.viewmodels.login_view_model import LoginViewModel, LoginState, UIState
from src.domain.entities.connection_status import ConnectionStatus
from src.ui.log_window import LogWindow


class MainWindow(ctk.CTk):
    """Ana uygulama penceresi - ViewModel'e bağlı View"""
    
    def __init__(self, view_model: LoginViewModel):
        super().__init__()
        
        # ViewModel referansı
        self._vm = view_model
        
        # Configuration
        self.title("GSB Wifi Otomatik Giriş v5.0")
        self.geometry(f"{UIConstants.MAIN_WINDOW_WIDTH}x{UIConstants.MAIN_WINDOW_HEIGHT}")
        self.resizable(False, False)
        
        # Grid Configuration for Centering
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Log Window Reference
        self._log_window = None
        
        # UI Setup
        self._setup_ui()
        
        # ViewModel callbacks
        self._vm.set_on_state_changed(self._on_state_changed)
        self._vm.set_on_log(self._on_log_message)
        
        # Initial Data Load
        self._vm.load_saved_users()
        
        # Auto-Check Status (1 saniye sonra)
        self.after(1000, self._vm.check_connection_status)
    
    def _setup_ui(self):
        """UI bileşenlerini oluşturur"""
        # Main Container (Centered)
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=0, padx=20, pady=20)
        
        # === HEADER & STATUS ===
        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_frame.pack(pady=(0, 20))
        
        self.label_title = ctk.CTkLabel(
            self.header_frame, 
            text="GSB Wifi Giriş", 
            font=ctk.CTkFont(size=UIConstants.TITLE_FONT_SIZE, weight="bold")
        )
        self.label_title.pack()
        
        # Status Indicator
        self.status_container = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.status_container.pack(pady=(5, 0))
        
        self.status_dot = ctk.CTkLabel(
            self.status_container, 
            text="●", 
            font=ctk.CTkFont(size=16), 
            text_color=UIConstants.COLOR_NEUTRAL
        )
        self.status_dot.pack(side="left", padx=(0, 5))
        
        self.status_text = ctk.CTkLabel(
            self.status_container, 
            text="Kontrol ediliyor...", 
            font=ctk.CTkFont(size=UIConstants.STATUS_FONT_SIZE)
        )
        self.status_text.pack(side="left", padx=(0, 5))

        self.btn_refresh_status = ctk.CTkButton(
            self.status_container,
            text="🔄",
            width=20,
            height=20,
            fg_color="transparent",
            text_color="gray",
            hover_color=("gray90", "gray20"),
            command=self._vm.check_connection_status
        )
        self.btn_refresh_status.pack(side="left")

        # === INPUTS ===
        self.user_dropdown = ctk.CTkOptionMenu(
            self.main_frame, 
            values=["Kayıtlı Kullanıcı Yok"], 
            command=self._on_user_select,
            width=UIConstants.INPUT_WIDTH,
            height=35
        )
        self.user_dropdown.pack(pady=10)

        self.username_entry = ctk.CTkEntry(
            self.main_frame, 
            placeholder_text="T.C. Kimlik No", 
            width=UIConstants.INPUT_WIDTH, 
            height=UIConstants.INPUT_HEIGHT
        )
        self.username_entry.pack(pady=10)
        self.username_entry.bind("<KeyRelease>", self._on_credentials_changed)

        self.password_entry = ctk.CTkEntry(
            self.main_frame, 
            placeholder_text="Şifre", 
            show="*", 
            width=UIConstants.INPUT_WIDTH, 
            height=UIConstants.INPUT_HEIGHT
        )
        self.password_entry.pack(pady=10)
        self.password_entry.bind("<KeyRelease>", self._on_credentials_changed)

        # === SETTINGS ===
        self.remember_var = ctk.BooleanVar(value=True)
        self.remember_cb = ctk.CTkCheckBox(
            self.main_frame, 
            text="Beni Hatırla", 
            variable=self.remember_var
        )
        self.remember_cb.pack(pady=15)

        # === ACTIONS ===
        self.btn_login = ctk.CTkButton(
            self.main_frame, 
            text="Giriş Yap", 
            command=self._on_login_click, 
            width=UIConstants.BUTTON_WIDTH, 
            height=UIConstants.BUTTON_HEIGHT,
            text_color="white",
            fg_color=UIConstants.COLOR_SUCCESS,
            hover_color=UIConstants.COLOR_SUCCESS_HOVER,
            font=ctk.CTkFont(size=UIConstants.BUTTON_FONT_SIZE, weight="bold")
        )
        self.btn_login.pack(pady=10)

        self.btn_logout = ctk.CTkButton(
            self.main_frame, 
            text="Çıkış (End Session)", 
            command=self._on_logout_click, 
            width=UIConstants.BUTTON_WIDTH, 
            height=UIConstants.BUTTON_HEIGHT,
            state="disabled",
            fg_color=UIConstants.COLOR_ERROR,
            hover_color=UIConstants.COLOR_ERROR_HOVER,
            font=ctk.CTkFont(size=14)
        )
        self.btn_logout.pack(pady=10)

        # === LOG TOGGLE ===
        self.btn_toggle_log = ctk.CTkButton(
            self.main_frame, 
            text="📜 Logları Görüntüle", 
            command=self._open_log_window, 
            fg_color="transparent", 
            border_width=1, 
            text_color=("gray20", "gray80"),
            height=40,
            width=200
        )
        self.btn_toggle_log.pack(pady=(20, 10))
        
        # === FOOTER ===
        self.footer_label = ctk.CTkLabel(
            self.main_frame, 
            text="Hazır", 
            text_color="gray"
        )
        self.footer_label.pack(side="bottom", pady=5)
    
    # === EVENT HANDLERS (UI → ViewModel) ===
    
    def _on_user_select(self, choice: str):
        """Kullanıcı dropdown'dan seçim yaptığında"""
        self._vm.select_user(choice)
    
    def _on_credentials_changed(self, event=None):
        """Kullanıcı bilgisi değiştiğinde ViewModel'i güncelle"""
        self._vm.set_credentials(
            username=self.username_entry.get(),
            password=self.password_entry.get()
        )
    
    def _on_login_click(self):
        """Giriş butonuna tıklandığında"""
        # Önce mevcut değerleri ViewModel'e aktar
        self._vm.set_credentials(
            username=self.username_entry.get(),
            password=self.password_entry.get()
        )
        self._vm.login(remember=self.remember_var.get())
    
    def _on_logout_click(self):
        """Çıkış butonuna tıklandığında"""
        self._vm.logout()
    
    # === STATE OBSERVERS (ViewModel → UI) ===
    
    def _on_state_changed(self, state: UIState):
        """ViewModel state değiştiğinde UI'ı güncelle"""
        # Thread-safe UI güncellemesi
        self.after(0, lambda: self._render_state(state))
    
    def _render_state(self, state: UIState):
        """State'e göre UI'ı render eder"""
        # Connection Status
        self._render_connection_status(state.connection_status)
        
        # Login State
        self._render_login_state(state.login_state)
        
        # Footer
        self._render_footer(state.footer_message, state.footer_color)
        
        # Known Users
        self._render_known_users(state.known_users, state.current_username)
        
        # Credentials (sadece boşsa doldur, kullanıcı yazarken müdahale etme)
        if not self.username_entry.get() and state.current_username:
            self.username_entry.delete(0, "end")
            self.username_entry.insert(0, state.current_username)
        
        if not self.password_entry.get() and state.current_password:
            self.password_entry.delete(0, "end")
            self.password_entry.insert(0, state.current_password)
    
    def _render_connection_status(self, status: ConnectionStatus):
        """Bağlantı durumu göstergesini günceller"""
        if status == ConnectionStatus.ONLINE:
            self.status_dot.configure(text_color=UIConstants.COLOR_SUCCESS)
            self.status_text.configure(text="Oturum Açık (Online)")
            self.btn_logout.configure(state="normal")
        elif status == ConnectionStatus.OFFLINE:
            self.status_dot.configure(text_color=UIConstants.COLOR_ERROR)
            self.status_text.configure(text="Oturum Kapalı (Offline)")
            self.btn_logout.configure(state="disabled")
        else:
            self.status_dot.configure(text_color=UIConstants.COLOR_NEUTRAL)
            self.status_text.configure(text="Durum Bilinmiyor")
    
    def _render_login_state(self, login_state: LoginState):
        """Login durumuna göre butonları günceller"""
        if login_state == LoginState.PROCESSING:
            self.btn_login.configure(state="disabled", text="İşleniyor...")
            self.btn_refresh_status.configure(state="disabled")
        elif login_state == LoginState.CHECKING:
            self.btn_refresh_status.configure(state="disabled")
            self.btn_login.configure(state="normal", text="Giriş Yap")
        else:  # IDLE
            self.btn_login.configure(state="normal", text="Giriş Yap")
            self.btn_refresh_status.configure(state="normal")
    
    def _render_footer(self, message: str, color: str):
        """Footer mesajını günceller"""
        color_map = {
            "green": UIConstants.COLOR_SUCCESS,
            "red": UIConstants.COLOR_ERROR,
            "orange": UIConstants.COLOR_WARNING,
            "gray": UIConstants.COLOR_NEUTRAL
        }
        actual_color = color_map.get(color, color)
        self.footer_label.configure(text=message, text_color=actual_color)
    
    def _render_known_users(self, users: list, current: str):
        """Kullanıcı dropdown'unu günceller"""
        if users:
            self.user_dropdown.configure(values=users)
            if current and current in users:
                self.user_dropdown.set(current)
            else:
                self.user_dropdown.set(users[0])
        else:
            self.user_dropdown.configure(values=["Yeni Kullanıcı"])
            self.user_dropdown.set("Yeni Kullanıcı")
    
    # === LOG WINDOW ===
    
    def _open_log_window(self):
        """Log penceresini açar"""
        if self._log_window is None or not self._log_window.winfo_exists():
            self._log_window = LogWindow(self)
        else:
            self._log_window.focus()
    
    def _on_log_message(self, message: str):
        """Log mesajını log penceresine iletir"""
        if self._log_window and self._log_window.winfo_exists():
            self._log_window.append_log(message)


if __name__ == "__main__":
    # Standalone test için
    from src.data.repositories.gsb_auth_repository import GsbAuthRepository
    from src.data.repositories.keyring_credential_repository import KeyringCredentialRepository
    
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    
    auth_repo = GsbAuthRepository()
    cred_repo = KeyringCredentialRepository()
    vm = LoginViewModel(auth_repo, cred_repo)
    
    app = MainWindow(view_model=vm)
    app.mainloop()
