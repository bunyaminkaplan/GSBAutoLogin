"""
Domain Repository: AuthRepository (Abstract)

Authentication işlemleri için soyut arayüz.
Data katmanı bu arayüzü implemente eder.
"""
from abc import ABC, abstractmethod
from typing import Callable, Optional

from src.domain.entities.connection_status import ConnectionStatus
from src.domain.entities.user import User


class AuthRepository(ABC):
    """
    Authentication işlemleri için soyut repository.
    
    Bu arayüz sayesinde:
    - UI, implementasyonu bilmez (Dependency Inversion)
    - Test için Mock implementasyon yazılabilir
    - Yarın GSB yerine farklı portal olsa bile sadece implementasyon değişir
    """
    
    @abstractmethod
    def login(self, user: User) -> bool:
        """
        Kullanıcı girişi yapar.
        
        Args:
            user: Giriş yapılacak kullanıcı (username + password set olmalı)
            
        Returns:
            bool: Giriş başarılı mı?
        """
        pass
    
    @abstractmethod
    def logout(self) -> bool:
        """
        Mevcut oturumu sonlandırır.
        
        Returns:
            bool: Çıkış başarılı mı?
        """
        pass
    
    @abstractmethod
    def check_status(self) -> ConnectionStatus:
        """
        Mevcut bağlantı durumunu kontrol eder.
        
        Returns:
            ConnectionStatus: ONLINE, OFFLINE veya UNKNOWN
        """
        pass
    
    @abstractmethod
    def set_log_callback(self, callback: Optional[Callable[[str], None]]) -> None:
        """
        Log mesajları için callback fonksiyonu set eder.
        
        Args:
            callback: Log mesajını alacak fonksiyon (veya None)
        """
        pass
    
    @abstractmethod
    def stop(self) -> None:
        """
        Devam eden işlemleri durdurur.
        """
        pass
