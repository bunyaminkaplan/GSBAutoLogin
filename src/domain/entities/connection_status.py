"""
Domain Entity: ConnectionStatus

Bağlantı durumunu temsil eden enum.
Framework bağımsız, saf Python.
"""
from enum import Enum, auto


class ConnectionStatus(Enum):
    """WiFi oturum durumu"""
    
    ONLINE = auto()   # Oturum açık, internet aktif
    OFFLINE = auto()  # Oturum kapalı veya WiFi bağlı değil
    UNKNOWN = auto()  # Durum belirlenemedi
