from src.ui.main_window import MainWindow
import customtkinter as ctk

if __name__ == "__main__":
    # Global Theme Settings
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    
    app = MainWindow()
    app.mainloop()
