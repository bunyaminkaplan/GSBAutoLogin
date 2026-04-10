"""
GSBAutoLogin - Entry Point

Dependency Injection burada yapılır:
1. Repository'ler oluşturulur
2. ViewModel'e inject edilir
3. UI başlatılır
"""
import customtkinter as ctk

from src.data.repositories.gsb_auth_repository import GsbAuthRepository
from src.data.repositories.keyring_credential_repository import KeyringCredentialRepository
from src.presentation.viewmodels.login_view_model import LoginViewModel
from src.ui.main_window import MainWindow


def main():
    # Global Theme Settings
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    
    # === DEPENDENCY INJECTION ===
    
    # 1. Repository'ler (Data katmanı)
    auth_repository = GsbAuthRepository()
    credential_repository = KeyringCredentialRepository()
    
    # 2. ViewModel (Presentation katmanı)
    view_model = LoginViewModel(
        auth_repository=auth_repository,
        credential_repository=credential_repository
    )
    
    # 3. UI (View katmanı) - ViewModel'e bağlı
    app = MainWindow(view_model=view_model)
    app.mainloop()


if __name__ == "__main__":
    main()
