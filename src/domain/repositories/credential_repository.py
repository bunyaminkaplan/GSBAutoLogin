"""
Domain Repository: CredentialRepository (Abstract)

Kullanıcı kimlik bilgileri için soyut arayüz.
Data katmanı bu arayüzü implemente eder.
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from src.domain.entities.user import User


class CredentialRepository(ABC):
    """
    Credential yönetimi için soyut repository.
    
    Bu arayüz sayesinde:
    - Keychain, dosya sistemi, veritabanı gibi farklı backend'ler kullanılabilir
    - Test için in-memory implementasyon yazılabilir
    """
    
    @abstractmethod
    def save(self, user: User) -> bool:
        """
        Kullanıcı bilgilerini kaydeder.
        
        Args:
            user: Kaydedilecek kullanıcı
            
        Returns:
            bool: Kayıt başarılı mı?
        """
        pass
    
    @abstractmethod
    def get_password(self, username: str) -> Optional[str]:
        """
        Kullanıcı şifresini getirir.
        
        Args:
            username: Kullanıcı adı
            
        Returns:
            Optional[str]: Şifre veya None
        """
        pass
    
    @abstractmethod
    def get_all_users(self) -> List[str]:
        """
        Kayıtlı tüm kullanıcı adlarını getirir.
        
        Returns:
            List[str]: Kullanıcı adları listesi
        """
        pass
    
    @abstractmethod
    def delete(self, username: str) -> None:
        """
        Kullanıcıyı siler.
        
        Args:
            username: Silinecek kullanıcı adı
        """
        pass
