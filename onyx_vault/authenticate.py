from getpass import getpass

from onyx_vault.crypto import CryptoEngine
from onyx_vault.database import Database
from onyx_vault.ui import TerminalUI

MAX_LOGIN_ATTEMPTS = 3


def handle_auth(db: Database, crypto: CryptoEngine) -> bool:
    """Obsługuje rejestrację przy pierwszym uruchomieniu lub logowanie (max 3 próby)."""
    creds = db.get_master_credentials()

    if creds is None:
        TerminalUI.show_info("Pierwsze uruchomienie. Ustaw Master Password.")

        while True:
            passwd = getpass("Nowe Master Password: ")
            if not passwd:
                TerminalUI.show_error("Hasło nie może być puste.")
                continue

            confirm = getpass("Powtórz Master Password: ")
            if passwd != confirm:
                TerminalUI.show_error("Hasła się nie zgadzają. Spróbuj ponownie.")
                continue

            auth_salt, auth_hash, enc_salt = crypto.create_master_credentials(passwd)
            db.save_master_credentials(auth_salt, auth_hash, enc_salt)
            crypto.authenticate(passwd, auth_salt, auth_hash, enc_salt)

            TerminalUI.show_info("Skarbiec utworzony i odblokowany.")
            return True

    auth_salt, auth_hash, enc_salt = creds

    for attempt in range(1, MAX_LOGIN_ATTEMPTS + 1):
        passwd = getpass("ᴘᴏᴅᴀᴊ ᴋʟᴜᴄᴢ ᴅᴏsᴛᴇᴘᴜ: ")
        TerminalUI.clear_screen()

        if crypto.authenticate(passwd, auth_salt, auth_hash, enc_salt):
            TerminalUI.show_info("ʜᴀꜱłᴏ ᴘʀᴀᴡɪᴅłᴏᴡᴇ.\n")
            return True

        remaining = MAX_LOGIN_ATTEMPTS - attempt
        if remaining > 0:
            TerminalUI.show_error(f"ʙłęᴅɴᴇ ʜᴀsłᴏ. ᴘᴏᴢᴏsᴛᴀłᴏ ᴘʀóʙ:{remaining}")
            TerminalUI.clear_screen()
        elif remaining == 0 and db.get_setting_dead_man_switch():
            db.delete_master_secrets()
            db.delete_vault()
            TerminalUI.clear_screen()
            TerminalUI.show_error("Intruz - baza danych została bezpowrotnie usunięta!")
            TerminalUI.clear_screen()
        else:
            TerminalUI.show_error("ᴘʀᴢᴇᴋʀᴏᴄᴢᴏɴᴏ ʟɪᴍɪᴛ ᴘʀóʙ. ᴢᴀᴍʏᴋᴀɴɪᴇ ᴀᴘʟɪᴋᴀᴄᴊɪ.")

    TerminalUI.clear_screen()
    return False
