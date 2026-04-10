"""
Domain Entity: User

Kullanıcı bilgilerini temsil eden dataclass.
Framework bağımsız, saf Python.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class User:
    """Kullanıcı entity'si"""
    
    username: str
    password: Optional[str] = None  # Güvenlik: Şifre sadece gerektiğinde set edilir
    
    def __post_init__(self):
        """Validation"""
        if not self.username or not self.username.strip():
            raise ValueError("Username boş olamaz")
    
    @property
    def is_valid(self) -> bool:
        """Giriş için gerekli bilgiler mevcut mu?"""
        return bool(self.username and self.password)
