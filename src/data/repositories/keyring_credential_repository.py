"""
Data Repository: KeyringCredentialRepository

macOS Keychain kullanarak CredentialRepository implementasyonu.
Mevcut backend.py mantığını Clean Architecture'a uygun şekilde wrap eder.
"""
import json
import os
from typing import List, Optional

import keyring

from src.core.constants import AppConstants
from src.domain.entities.user import User
from src.domain.repositories.credential_repository import CredentialRepository


class KeyringCredentialRepository(CredentialRepository):
    """
    macOS Keychain tabanlı CredentialRepository implementasyonu.
    
    - Şifreler güvenli bir şekilde sistem keychain'inde saklanır
    - Kullanıcı listesi JSON dosyasında tutulur (sadece username'ler)
    """
    
    def __init__(self):
        self._known_users_file = os.path.join(
            os.path.expanduser("~"), 
            ".gsb_wifi_users.json"
        )
        self._known_users: List[str] = []
        self._load_known_users()
    
    def _load_known_users(self) -> None:
        """Kayıtlı kullanıcı listesini yükler"""
        if os.path.exists(self._known_users_file):
            try:
                with open(self._known_users_file, "r") as f:
                    self._known_users = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Kullanıcı listesi yüklenemedi: {e}")
                self._known_users = []
    
    def _save_known_users(self) -> None:
        """Kullanıcı listesini kaydeder"""
        try:
            with open(self._known_users_file, "w") as f:
                json.dump(self._known_users, f)
        except IOError as e:
            print(f"Kullanıcı listesi kaydedilemedi: {e}")
    
    def save(self, user: User) -> bool:
        """Kullanıcı bilgilerini kaydeder"""
        if not user.password:
            print("Hata: Şifre boş, kayıt yapılamaz.")
            return False
        
        try:
            keyring.set_password(
                AppConstants.SERVICE_NAME, 
                user.username, 
                user.password
            )
            
            if user.username not in self._known_users:
                self._known_users.append(user.username)
                self._save_known_users()
            
            return True
        except Exception as e:
            print(f"Kimlik bilgileri kaydedilemedi: {e}")
            return False
    
    def get_password(self, username: str) -> Optional[str]:
        """Kullanıcı şifresini getirir"""
        try:
            return keyring.get_password(AppConstants.SERVICE_NAME, username)
        except Exception as e:
            print(f"Şifre alınamadı: {e}")
            return None
    
    def get_all_users(self) -> List[str]:
        """Kayıtlı tüm kullanıcı adlarını getirir"""
        return self._known_users.copy()
    
    def delete(self, username: str) -> None:
        """Kullanıcıyı siler"""
        try:
            keyring.delete_password(AppConstants.SERVICE_NAME, username)
        except keyring.errors.PasswordDeleteError:
            pass  # Şifre zaten yok olabilir
        except Exception as e:
            print(f"Şifre silinemedi: {e}")
        
        if username in self._known_users:
            self._known_users.remove(username)
            self._save_known_users()
