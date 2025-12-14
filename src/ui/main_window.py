import customtkinter as ctk
import threading
from tkinter import messagebox
from src.services.auth_service import AuthService
from src.services.backend import CredentialManager
from src.ui.log_window import LogWindow

class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configuration
        self.title("GSB Wifi Otomatik Giriş v4.3")
        self.geometry("400x620") 
        self.resizable(False, False)
        
        # Grid Configuration for Centering
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Services
        self.creds = CredentialManager()
        self.auth = AuthService(log_callback=self.log_message)
        
        # Log Window Reference
        self.log_window = None
        
        # UI Setup
        self._setup_ui()
        self._load_saved_users()
        
        # Auto-Check Status
        self.after(1000, self._check_status) # 1 saniye sonra kontrol et

    def _setup_ui(self):
        # Main Container (Centered)
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=0, padx=20, pady=20)
        
        # Header & Status
        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_frame.pack(pady=(0, 20))
        
        self.label_title = ctk.CTkLabel(self.header_frame, text="GSB Wifi Giriş", font=ctk.CTkFont(size=26, weight="bold"))
        self.label_title.pack()
        
        # Status Indicator
        self.status_container = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.status_container.pack(pady=(5, 0))
        
        self.status_dot = ctk.CTkLabel(self.status_container, text="●", font=ctk.CTkFont(size=16), text_color="gray")
        self.status_dot.pack(side="left", padx=(0, 5))
        
        self.status_text = ctk.CTkLabel(self.status_container, text="Kontrol ediliyor...", font=ctk.CTkFont(size=12))
        self.status_text.pack(side="left", padx=(0, 5))

        self.btn_refresh_status = ctk.CTkButton(
            self.status_container,
            text="🔄",
            width=20,
            height=20,
            fg_color="transparent",
            text_color="gray",
            hover_color=("gray90", "gray20"),
            command=self._check_status
        )
        self.btn_refresh_status.pack(side="left")

        # Inputs
        self.user_dropdown = ctk.CTkOptionMenu(
            self.main_frame, 
            values=["Kayıtlı Kullanıcı Yok"], 
            command=self._on_user_select,
            width=280,
            height=35
        )
        self.user_dropdown.pack(pady=10)

        self.username_entry = ctk.CTkEntry(self.main_frame, placeholder_text="T.C. Kimlik No", width=280, height=40)
        self.username_entry.pack(pady=10)

        self.password_entry = ctk.CTkEntry(self.main_frame, placeholder_text="Şifre", show="*", width=280, height=40)
        self.password_entry.pack(pady=10)

        # Settings
        self.remember_var = ctk.BooleanVar(value=True)
        self.remember_cb = ctk.CTkCheckBox(self.main_frame, text="Beni Hatırla", variable=self.remember_var)
        self.remember_cb.pack(pady=15)

        # Actions
        self.btn_login = ctk.CTkButton(
            self.main_frame, 
            text="Giriş Yap", 
            command=self._start_login, 
            width=280, 
            height=45,
            text_color="white",
            fg_color="#2CC985", # Green
            hover_color="#26ad72",
            font=ctk.CTkFont(size=15, weight="bold")
        )
        self.btn_login.pack(pady=10)

        self.btn_logout = ctk.CTkButton(
            self.main_frame, 
            text="Çıkış (End Session)", 
            command=self._start_logout, 
            width=280, 
            height=45,
            state="disabled",
            fg_color="#FF4B4B",
            hover_color="#d63e3e",
            font=ctk.CTkFont(size=14)
        )
        self.btn_logout.pack(pady=10)

        # Log Toggle (Pop-up)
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
        
        self.footer_label = ctk.CTkLabel(self.main_frame, text="Hazır", text_color="gray")
        self.footer_label.pack(side="bottom", pady=5)

    def _check_status(self):
        # Update UI to indicate checking
        self.status_dot.configure(text_color="gray")
        self.status_text.configure(text="Kontrol ediliyor...")
        self.btn_refresh_status.configure(state="disabled")
        
        def run_check():
            try:
                status = self.auth.check_connection_status()
                self.after(0, lambda: self._update_connection_indicator(status))
            finally:
                self.after(0, lambda: self.btn_refresh_status.configure(state="normal"))
        
        threading.Thread(target=run_check, daemon=True).start()

    def _update_connection_indicator(self, status):
        if status == "ONLINE":
            self.status_dot.configure(text_color="#2CC985") # Green
            self.status_text.configure(text="Oturum Açık (Online)")
            self.btn_logout.configure(state="normal") # Enable logout if online
        elif status == "OFFLINE":
            self.status_dot.configure(text_color="#FF4B4B") # Red
            self.status_text.configure(text="Oturum Kapalı (Offline)")
        else:
            self.status_dot.configure(text_color="gray")
            self.status_text.configure(text="Durum Bilinmiyor")

    def _load_saved_users(self):
        users = self.creds.get_known_users()
        if users:
            self.user_dropdown.configure(values=users)
            self.user_dropdown.set(users[0])
            self._on_user_select(users[0])
        else:
            self.user_dropdown.configure(values=["Yeni Kullanıcı"])
            self.user_dropdown.set("Yeni Kullanıcı")

    def _on_user_select(self, choice):
        if choice == "Yeni Kullanıcı" or choice == "Kayıtlı Kullanıcı Yok":
            self.username_entry.delete(0, "end")
            self.password_entry.delete(0, "end")
        else:
            self.username_entry.delete(0, "end")
            self.username_entry.insert(0, choice)
            
            pwd = self.creds.get_password(choice)
            if pwd:
                self.password_entry.delete(0, "end")
                self.password_entry.insert(0, pwd)

    def _open_log_window(self):
        if self.log_window is None or not self.log_window.winfo_exists():
            self.log_window = LogWindow(self)
        else:
            self.log_window.focus()

    def log_message(self, message):
        if self.log_window and self.log_window.winfo_exists():
            self.log_window.append_log(message)

    def _start_login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showerror("Hata", "Lütfen bilgileri doldurun.")
            return

        if self.remember_var.get():
            self.creds.save_credentials(username, password)
            self._load_saved_users()
            self.user_dropdown.set(username)

        self._set_ui_state(processing=True)
        
        if self.log_window and self.log_window.winfo_exists():
            self.log_window.log_textbox.configure(state="normal")
            self.log_window.log_textbox.delete("0.0", "end")
            self.log_window.log_textbox.configure(state="disabled")
        
        threading.Thread(target=self._run_login_thread, args=(username, password), daemon=True).start()

    def _run_login_thread(self, username, password):
        try:
            success = self.auth.login(username, password)
            if success:
                self._update_footer("Giriş Başarılı! İnternet Aktif.", "#2CC985")
                self.after(0, lambda: self.btn_logout.configure(state="normal"))
                self.after(0, lambda: self._update_connection_indicator("ONLINE"))
            else:
                self._update_footer("Giriş Başarısız.", "#FF4B4B")
                self.after(0, self._open_log_window)
        except Exception as e:
            self.log_message(str(e))
        finally:
            self.after(0, lambda: self._set_ui_state(processing=False))

    def _start_logout(self):
        self._set_ui_state(processing=True)
        threading.Thread(target=self._run_logout_thread, daemon=True).start()

    def _run_logout_thread(self):
        try:
            success = self.auth.logout_dashboard()
            if success:
                self._update_footer("Çıkış Yapıldı.", "orange")
                self.after(0, lambda: self.btn_logout.configure(state="disabled"))
                self.after(0, lambda: self._update_connection_indicator("OFFLINE"))
            else:
                self._update_footer("Çıkış Denemesi Başarısız.", "#FF4B4B")
                self.after(0, self._open_log_window)
        except Exception as e:
            self.log_message(str(e))
        finally:
            self.after(0, lambda: self._set_ui_state(processing=False))

    def _set_ui_state(self, processing):
        if processing:
            self.btn_login.configure(state="disabled", text="İşleniyor...")
            self.footer_label.configure(text="Lütfen bekleyin...", text_color="orange")
        else:
            self.btn_login.configure(state="normal", text="Giriş Yap")

    def _update_footer(self, text, color):
        self.after(0, lambda: self.footer_label.configure(text=text, text_color=color))

if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
