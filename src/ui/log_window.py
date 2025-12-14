import customtkinter as ctk

class LogWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("İşlem Kayıtları (Logs)")
        self.geometry("500x400")
        self.resizable(True, True)
        
        # Log Textbox
        self.log_textbox = ctk.CTkTextbox(self, width=500, height=400, font=ctk.CTkFont(size=12, family="Courier"))
        self.log_textbox.pack(fill="both", expand=True, padx=10, pady=10)
        self.log_textbox.configure(state="disabled")

    def append_log(self, message):
        self.log_textbox.configure(state="normal")
        self.log_textbox.insert("end", message)
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")
