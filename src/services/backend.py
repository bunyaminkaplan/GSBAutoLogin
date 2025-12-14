import keyring
import json
import os

SERVICE_NAME = "GSBWifiAutologin"

class CredentialManager:
    """
    Manages user credentials using the system's keyring service.
    Also keeps a local list of known usernames to populate dropdowns.
    """
    def __init__(self):
        self.known_users_file = os.path.join(os.path.expanduser("~"), ".gsb_wifi_users.json")
        self._load_known_users()

    def _load_known_users(self):
        self.known_users = []
        if os.path.exists(self.known_users_file):
            try:
                with open(self.known_users_file, "r") as f:
                    self.known_users = json.load(f)
            except:
                self.known_users = []

    def _save_known_users(self):
        with open(self.known_users_file, "w") as f:
            json.dump(self.known_users, f)

    def save_credentials(self, username, password):
        """Saves password to keyring and adds username to known list."""
        try:
            keyring.set_password(SERVICE_NAME, username, password)
            if username not in self.known_users:
                self.known_users.append(username)
                self._save_known_users()
            return True
        except Exception as e:
            print(f"Error saving credentials: {e}")
            return False

    def get_password(self, username):
        """Retrieves password from keyring."""
        try:
            return keyring.get_password(SERVICE_NAME, username)
        except Exception as e:
            print(f"Error getting password: {e}")
            return None

    def get_known_users(self):
        """Returns list of usernames."""
        return self.known_users

    def delete_user(self, username):
        """Removes user from keyring and known list."""
        try:
            keyring.delete_password(SERVICE_NAME, username)
        except:
            pass # Password might not exist
        
        if username in self.known_users:
            self.known_users.remove(username)
            self._save_known_users()
