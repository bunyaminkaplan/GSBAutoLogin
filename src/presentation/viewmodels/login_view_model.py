"""
Presentation ViewModel: LoginViewModel

UI mantığını ve state yönetimini içerir.
UI (View) sadece bu ViewModel'i dinler ve state'e göre render eder.
"""
from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable, List, Optional
import threading

from src.domain.entities.connection_status import ConnectionStatus
from src.domain.entities.user import User
from src.domain.repositories.auth_repository import AuthRepository
from src.domain.repositories.credential_repository import CredentialRepository


class LoginState(Enum):
    """Login ekranının durumları"""
    IDLE = auto()           # Hazır, bekliyor
    CHECKING = auto()       # Durum kontrol ediliyor
    PROCESSING = auto()     # Login/Logout işlemi devam ediyor


@dataclass
class UIState:
    """UI için observable state"""
    login_state: LoginState = LoginState.IDLE
    connection_status: ConnectionStatus = ConnectionStatus.UNKNOWN
    footer_message: str = "Hazır"
    footer_color: str = "gray"
    known_users: List[str] = None
    current_username: str = ""
    current_password: str = ""
    
    def __post_init__(self):
        if self.known_users is None:
            self.known_users = []


class LoginViewModel:
    """
    Login ekranı için ViewModel.
    
    MVVM pattern'ine göre:
    - View (UI) sadece bu ViewModel'e referans tutar
    - ViewModel, state değişikliklerini callback'ler aracılığıyla bildirir
    - Tüm iş mantığı burada, View "aptal" kalır
    """
    
    def __init__(
        self, 
        auth_repository: AuthRepository,
        credential_repository: CredentialRepository
    ):
        self._auth_repo = auth_repository
        self._cred_repo = credential_repository
        
        # Observable state
        self._state = UIState()
        
        # State change callback (UI güncellemesi için)
        self._on_state_changed: Optional[Callable[[UIState], None]] = None
        
        # Log callback
        self._on_log: Optional[Callable[[str], None]] = None
        
        # Auth repository'ye log callback bağla
        self._auth_repo.set_log_callback(self._handle_log)
    
    @property
    def state(self) -> UIState:
        """Mevcut UI state'i"""
        return self._state
    
    def set_on_state_changed(self, callback: Callable[[UIState], None]) -> None:
        """State değişiklik callback'i set eder"""
        self._on_state_changed = callback
    
    def set_on_log(self, callback: Callable[[str], None]) -> None:
        """Log callback'i set eder"""
        self._on_log = callback
    
    def _notify_state_changed(self) -> None:
        """State değişikliğini bildirir"""
        if self._on_state_changed:
            self._on_state_changed(self._state)
    
    def _handle_log(self, message: str) -> None:
        """Log mesajını iletir"""
        if self._on_log:
            self._on_log(message)
    
    def _update_state(self, **kwargs) -> None:
        """State'i günceller ve bildirir"""
        for key, value in kwargs.items():
            if hasattr(self._state, key):
                setattr(self._state, key, value)
        self._notify_state_changed()
    
    def load_saved_users(self) -> None:
        """Kayıtlı kullanıcıları yükler"""
        users = self._cred_repo.get_all_users()
        self._state.known_users = users
        
        if users:
            self._state.current_username = users[0]
            password = self._cred_repo.get_password(users[0])
            if password:
                self._state.current_password = password
        
        self._notify_state_changed()
    
    def select_user(self, username: str) -> None:
        """Kullanıcı seçildiğinde şifresini yükler"""
        if username in ["Yeni Kullanıcı", "Kayıtlı Kullanıcı Yok"]:
            self._update_state(current_username="", current_password="")
        else:
            password = self._cred_repo.get_password(username) or ""
            self._update_state(current_username=username, current_password=password)
    
    def set_credentials(self, username: str, password: str) -> None:
        """Kullanıcı bilgilerini günceller"""
        self._state.current_username = username
        self._state.current_password = password
        # Bunların her tuşa basılmasını bildirmemize gerek yok
    
    def check_connection_status(self) -> None:
        """Bağlantı durumunu kontrol eder (async)"""
        self._update_state(
            login_state=LoginState.CHECKING,
            footer_message="Kontrol ediliyor...",
            footer_color="gray"
        )
        
        def run_check():
            try:
                status = self._auth_repo.check_status()
                self._update_state(
                    login_state=LoginState.IDLE,
                    connection_status=status
                )
            except Exception as e:
                self._handle_log(f"Durum kontrol hatası: {e}\n")
                self._update_state(
                    login_state=LoginState.IDLE,
                    connection_status=ConnectionStatus.UNKNOWN
                )
        
        threading.Thread(target=run_check, daemon=True).start()
    
    def login(self, remember: bool = True) -> None:
        """Giriş işlemini başlatır (async)"""
        username = self._state.current_username
        password = self._state.current_password
        
        if not username or not password:
            self._update_state(
                footer_message="Lütfen bilgileri doldurun!",
                footer_color="red"
            )
            return
        
        self._update_state(
            login_state=LoginState.PROCESSING,
            footer_message="Giriş yapılıyor...",
            footer_color="orange"
        )
        
        def run_login():
            try:
                user = User(username=username, password=password)
                
                # Remember me
                if remember:
                    self._cred_repo.save(user)
                    self._state.known_users = self._cred_repo.get_all_users()
                
                success = self._auth_repo.login(user)
                
                if success:
                    self._update_state(
                        login_state=LoginState.IDLE,
                        connection_status=ConnectionStatus.ONLINE,
                        footer_message="Giriş Başarılı! İnternet Aktif.",
                        footer_color="green"
                    )
                else:
                    self._update_state(
                        login_state=LoginState.IDLE,
                        footer_message="Giriş Başarısız.",
                        footer_color="red"
                    )
            except ValueError as e:
                self._update_state(
                    login_state=LoginState.IDLE,
                    footer_message=f"Hata: {e}",
                    footer_color="red"
                )
            except Exception as e:
                self._handle_log(f"Login hatası: {e}\n")
                self._update_state(
                    login_state=LoginState.IDLE,
                    footer_message="Beklenmeyen hata oluştu.",
                    footer_color="red"
                )
        
        threading.Thread(target=run_login, daemon=True).start()
    
    def logout(self) -> None:
        """Çıkış işlemini başlatır (async)"""
        self._update_state(
            login_state=LoginState.PROCESSING,
            footer_message="Çıkış yapılıyor...",
            footer_color="orange"
        )
        
        def run_logout():
            try:
                success = self._auth_repo.logout()
                
                if success:
                    self._update_state(
                        login_state=LoginState.IDLE,
                        connection_status=ConnectionStatus.OFFLINE,
                        footer_message="Çıkış Yapıldı.",
                        footer_color="orange"
                    )
                else:
                    self._update_state(
                        login_state=LoginState.IDLE,
                        footer_message="Çıkış Başarısız.",
                        footer_color="red"
                    )
            except Exception as e:
                self._handle_log(f"Logout hatası: {e}\n")
                self._update_state(
                    login_state=LoginState.IDLE,
                    footer_message="Beklenmeyen hata oluştu.",
                    footer_color="red"
                )
        
        threading.Thread(target=run_logout, daemon=True).start()
    
    def stop_operations(self) -> None:
        """Devam eden işlemleri durdurur"""
        self._auth_repo.stop()
