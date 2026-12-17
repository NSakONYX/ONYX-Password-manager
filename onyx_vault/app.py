import time
from getpass import getpass
from pathlib import Path

from cryptography.fernet import InvalidToken
from pyperclip import PyperclipException

from onyx_vault.authenticate import handle_auth
from onyx_vault.clipboard import ClipboardManager
from onyx_vault.crypto import CryptoEngine
from onyx_vault.database import Database, StaleVaultSessionError
from onyx_vault.search import SearchEngine
from onyx_vault.settings_loop import Settings
from onyx_vault.ui import TerminalUI


class OnyxApp:
    MIN_LOGIN_LENGTH = 3
    MIN_PASSWORD_LENGTH = 4

    def __init__(self, db_path: str | Path | None = None):
        """Inicjalizuje połączenie z bazą danych oraz silnik kryptograficzny."""
        self.db = Database(db_path)
        self.crypto = CryptoEngine()
        self.settings = Settings(self.db, self.crypto)

    def run(self) -> None:
        """Uruchamia aplikację: wyświetla baner, autoryzuje użytkownika i otwiera menu."""
        TerminalUI.clear_screen()
        TerminalUI.show_banner()

        if not handle_auth(self.db, self.crypto):
            TerminalUI.clear_screen()
            return

        TerminalUI.clear_screen()
        try:
            self._main_loop()
        finally:
            self.crypto.lock_vault()
            self._clear_clipboard_secret()

    def _main_loop(self) -> None:
        """Obsługuje główną pętlę nawigacji aplikacji."""
        while True:
            TerminalUI.show_main_menu()
            choice = TerminalUI.get_input()

            match choice:
                case "1":
                    self._vault_loop()
                case "2":
                    self.settings.run()
                case "3":
                    TerminalUI.clear_screen()
                    TerminalUI.show_info("ᴢᴀᴍʏᴋᴀɴɪᴇ sᴋᴀʀʙᴄᴀ...")
                    TerminalUI.wait(2)
                    TerminalUI.clear_screen()
                    break
                case _:
                    TerminalUI.show_error("ɴɪᴇᴘʀᴀᴡɪᴅłᴏᴡᴀ ᴏᴘᴄᴊᴀ. ᴡʏʙɪᴇʀᴢ 1, 2 ʟᴜʙ 3.\n")
                    TerminalUI.clear_screen()

    def _search_loop(self) -> None:
        self.search = SearchEngine()

        while True:
            TerminalUI.clear_screen()
            entries = self.db.get_all_services()
            TerminalUI.show_entries(entries)

            choice = input(
                f"Możliwe opcje wyszukania:\n{TerminalUI.GREEN}[1]{TerminalUI.RESET} wyszukiwanie po nazwie serwisu  {TerminalUI.GREEN}[2]{TerminalUI.RESET} wyszukiwanie po loginie  {TerminalUI.RED}[ENTER]{TerminalUI.RESET} powrót\nTwój wybór: "
            )

            if choice == "1":
                TerminalUI.clear_screen()
                fraze = input("Podaj nazwę serwisu: ")
                TerminalUI.clear_screen()
                print(
                    f"{TerminalUI.PURPLE}{'━' * 10} Najlepsze dopasowania dla: {fraze} {'━' * 10}{TerminalUI.RESET}"
                )
                found = self.search.search_by_service(entries, fraze, 10, 40.0)
                TerminalUI.show_entries(found)
                input(f"{TerminalUI.GRAY}Naciśnij enter aby wyjść...{TerminalUI.RESET}")
                break
            elif choice == "2":
                TerminalUI.clear_screen()
                fraze = input("Podaj nazwę login: ")
                TerminalUI.clear_screen()
                print(
                    f"{TerminalUI.PURPLE}{'━' * 10} Najlepsze dopasowania dla: {fraze} {'━' * 10}{TerminalUI.RESET}"
                )
                found = self.search.search_by_login(entries, fraze, 50, 50.0)
                TerminalUI.show_entries(found)
                input(f"{TerminalUI.GRAY}Naciśnij enter aby wyjść...{TerminalUI.RESET}")
                break
            else:
                break

    def _vault_loop(self) -> None:
        """Wyświetla listę wpisów i obsługuje akcje na skarbcu."""
        while True:
            TerminalUI.clear_screen()
            entries = self.db.get_all_services()
            TerminalUI.show_entries(entries)

            if entries:
                TerminalUI.show_vault_menu()
                option = input(
                    f"{TerminalUI.GRAY}Naciśnij Enter, aby cofnąć lub wybierz: {TerminalUI.RESET}"
                ).strip()

            else:
                TerminalUI.show_empty_vault_menu()
                option = input(
                    f"{TerminalUI.RED}BRAK WPISÓW!{TerminalUI.GRAY} Dodaj wpis (1) lub wyjdź klikając ENTER: {TerminalUI.RESET}"
                ).strip()
                if option not in ("1", ""):
                    TerminalUI.show_error("Nieprawidłowa opcja.")
                    TerminalUI.pause()
                    continue

            match option:
                case "1":
                    self._user_add_entry()
                case "2":
                    self._copy_password(entries)
                case "3":
                    self._show_password(entries)
                case "4":
                    self._edit_entry(entries)
                case "5":
                    self._delete_entry(entries)
                case "6":
                    self._search_loop()
                case "":
                    TerminalUI.clear_screen()
                    break
                case _:
                    TerminalUI.show_error("Nieprawidłowa opcja.")
                    TerminalUI.pause()

    def _user_add_entry(self) -> None:
        TerminalUI.clear_screen()

        service_name = input(
            "Podaj nazwę serwisu/usługi (Enter aby anulować): "
        ).strip()
        if not service_name:
            return
        login = input("Podaj login do serwisu (Enter aby anulować): ").strip()
        if not login:
            return
        if len(login) < self.MIN_LOGIN_LENGTH:
            TerminalUI.show_error(
                f"Login musi mieć co najmniej {self.MIN_LOGIN_LENGTH} znaki."
            )
            TerminalUI.pause()
            return

        while True:
            TerminalUI.clear_screen()
            print(
                f"{TerminalUI.GRAY}Nazwa serwisu: {TerminalUI.RESET}{service_name}{TerminalUI.GRAY}, login: {TerminalUI.RESET}{login} {TerminalUI.RESET}"
            )
            passwd_decrypted = getpass("Podaj hasło (Enter aby anulować): ")
            if not passwd_decrypted:
                return
            passwd_check = getpass("Powtórz hasło: ")

            if len(passwd_decrypted) < self.MIN_PASSWORD_LENGTH:
                TerminalUI.clear_screen()
                TerminalUI.show_error(
                    f"Hasło musi mieć co najmniej {self.MIN_PASSWORD_LENGTH} znaki."
                )
                continue

            if passwd_decrypted != passwd_check:
                TerminalUI.clear_screen()
                TerminalUI.show_error(
                    f"Oba podane hasła muszą być {TerminalUI.RED}takie same!{TerminalUI.RESET}"
                )
                continue

            break

        password = self.crypto.encrypt_data(passwd_decrypted)

        try:
            out = self.db.add_entry(
                service_name,
                login,
                password,
                expected_credentials=self.crypto.authenticated_credentials,
            )
        except StaleVaultSessionError:
            self._show_stale_session_error()
            return

        if not out:
            TerminalUI.show_error("Wpis z tym serwisem i loginem już istnieje.")
            TerminalUI.pause()
            return

        TerminalUI.clear_screen()
        TerminalUI.show_success("Prawidłowo zapisano wpis w bazie!")
        TerminalUI.wait(2)

    def _prompt_entry_id(self, prompt: str) -> int | None:
        """Pobiera i waliduje ID wpisu od użytkownika; zwraca None przy anulowaniu lub błędzie. Podmetoda _edit_entry."""
        chosen_id = input(f"{TerminalUI.GRAY}{prompt}{TerminalUI.RESET}").strip()

        if not chosen_id:
            return None

        try:
            entry_id = int(chosen_id) if chosen_id.isdecimal() else 0
        except ValueError:
            entry_id = 0
        if 1 <= entry_id <= 2**63 - 1:
            return entry_id
        TerminalUI.show_error("Podaj poprawny dodatni numer ID.")
        TerminalUI.pause()
        return None

    @staticmethod
    def _show_stale_session_error() -> None:
        TerminalUI.show_error(
            "Skarbiec zmienił się w innej sesji. Zaloguj się ponownie."
        )
        TerminalUI.pause()

    @staticmethod
    def _clear_clipboard_secret() -> None:
        try:
            ClipboardManager.clear_secret()
        except PyperclipException:
            TerminalUI.show_error("Nie udało się wyczyścić schowka.")

    def _decrypt_password(self, encrypted_password: bytes) -> str | None:
        try:
            return self.crypto.decrypt_data(encrypted_password)
        except (InvalidToken, TypeError, UnicodeDecodeError):
            TerminalUI.show_error(
                "Nie udało się odszyfrować hasła. Sprawdź wpis lub zaloguj się ponownie."
            )
            TerminalUI.pause()
            return None

    def _copy_password(self, entries: list) -> None:
        """Odszyfrowuje wybrane hasło, kopiuje je do schowka i czyści ręcznie lub po czasie."""
        TerminalUI.clear_screen()

        if self.db.if_valve_empty():
            return

        TerminalUI.show_entries(entries)

        entry_id = self._prompt_entry_id(
            "\nNaciśnij Enter, aby cofnąć lub wybierz ID: "
        )
        if entry_id is None:
            return

        encrypted_password = self.db.get_password(entry_id)
        if encrypted_password is None:
            TerminalUI.show_error("Nie znaleziono wpisu o takim ID.")
            TerminalUI.pause()
            return

        decrypted_password = self._decrypt_password(encrypted_password)
        if decrypted_password is None:
            return
        timer = self.db.get_auto_clear_timer()
        try:
            ClipboardManager.copy_secret(decrypted_password, timer)
        except PyperclipException:
            TerminalUI.show_error("Nie udało się skopiować hasła do schowka.")
            TerminalUI.pause()
            return
        if timer > 0:
            TerminalUI.show_success(
                f"Hasło skopiowane do schowka (wyczyści się automatycznie za {timer} s)."
            )
            TerminalUI.pause()
        else:
            try:
                TerminalUI.show_success("Hasło skopiowane do schowka.")
                TerminalUI.show_info(
                    "Wklej je, a potem naciśnij Enter, aby wyczyścić schowek..."
                )
                TerminalUI.pause()
            finally:
                self._clear_clipboard_secret()

    def _show_password(self, entries: list) -> None:
        """Wyświetla odszyfrowane hasło w terminalu przez 6 sekund, po czym czyści ekran."""
        TerminalUI.clear_screen()

        if self.db.if_valve_empty():
            return

        TerminalUI.show_entries(entries)

        entry_id = self._prompt_entry_id("\nWybierz ID usługi lub Enter, aby wyjść: ")
        if entry_id is None:
            return

        encrypted_password = self.db.get_password(entry_id)
        if encrypted_password is None:
            TerminalUI.show_error("Nie znaleziono wpisu o takim ID.")
            TerminalUI.pause()
            return

        decrypted_password = self._decrypt_password(encrypted_password)
        if decrypted_password is None:
            return
        try:
            for i in range(6):
                TerminalUI.clear_screen()
                print(
                    f"\n{TerminalUI.GREEN}Hasło to:  {TerminalUI.GRAY}'{decrypted_password}'"
                    f"{TerminalUI.RED}  | hasło zniknie za: {6 - i}{TerminalUI.RESET}"
                )
                time.sleep(1)
        finally:
            TerminalUI.clear_screen()

    def _edit_entry(self, entries: list) -> None:
        """Pozwala edytować istniejący wpis w skarbcu."""
        TerminalUI.clear_screen()

        if self.db.if_valve_empty():
            return

        TerminalUI.show_edit_entry_menu()
        option = input(
            f"{TerminalUI.GRAY}\nCo chciałbyś edytować? Enter aby cofnąć: {TerminalUI.RESET}"
        ).strip()

        if not option:
            return

        if option not in ("1", "2", "3"):
            TerminalUI.show_error("Nieprawidłowa opcja.")
            TerminalUI.pause()
            return

        TerminalUI.clear_screen()
        TerminalUI.show_entries(entries)

        entry_id = self._prompt_entry_id(
            "\nWybierz ID usługi, którą chcesz edytować (Enter aby cofnąć): "
        )
        if entry_id is None:
            return

        entry = self.db.get_entry_by_id(entry_id)
        if entry is None:
            TerminalUI.show_error("Nie znaleziono wpisu o takim ID.")
            TerminalUI.pause()
            return

        _, old_service, old_login, encrypted_old_password = entry
        TerminalUI.clear_screen()

        match option:
            case "1":
                while True:
                    new_service = input(
                        f"{TerminalUI.PURPLE}\nNowa nazwa serwisu (Enter aby anulować): {TerminalUI.RESET}"
                    ).strip()

                    if not new_service:
                        return

                    if new_service.lower() == old_service.lower():
                        print(
                            f"{TerminalUI.RED}Nazwa serwisu jest taka sama jak poprzednia!{TerminalUI.RESET}"
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    new_service_checker = input(
                        f"{TerminalUI.PURPLE}\nPowtórz nazwę serwisu: {TerminalUI.RESET}"
                    ).strip()

                    if new_service != new_service_checker:
                        print(
                            f"{TerminalUI.RED}Podane nazwy są różne!{TerminalUI.RESET}"
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    if not self.db.update_service_name(entry_id, new_service):
                        TerminalUI.show_error("Taki serwis z tym loginem już istnieje.")
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    TerminalUI.clear_screen()
                    print(
                        f"{TerminalUI.GREEN}Nazwa serwisu zmieniona pomyślnie!{TerminalUI.RESET}"
                    )
                    time.sleep(2)
                    break

            case "2":
                while True:
                    new_login = input(
                        f"{TerminalUI.PURPLE}\nNowy login (Enter aby anulować): {TerminalUI.RESET}"
                    ).strip()

                    if not new_login:
                        return

                    if len(new_login) < self.MIN_LOGIN_LENGTH:
                        print(
                            f"{TerminalUI.RED}Login musi mieć co najmniej {self.MIN_LOGIN_LENGTH} znaki.{TerminalUI.RESET}"
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    if new_login.lower() == old_login.lower():
                        print(
                            f"{TerminalUI.RED}Login jest taki sam jak poprzedni!{TerminalUI.RESET}"
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    new_login_checker = input(
                        f"{TerminalUI.PURPLE}\nPowtórz login: {TerminalUI.RESET}"
                    ).strip()

                    if new_login != new_login_checker:
                        print(
                            f"{TerminalUI.RED}Podane loginy są różne!{TerminalUI.RESET}"
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    if not self.db.update_login(entry_id, new_login):
                        TerminalUI.show_error(
                            "Taki login dla tego serwisu już istnieje."
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    TerminalUI.clear_screen()
                    print(
                        f"{TerminalUI.GREEN}Login zmieniony pomyślnie!{TerminalUI.RESET}"
                    )
                    time.sleep(2)
                    break

            case "3":
                decrypted_old_password = self._decrypt_password(encrypted_old_password)
                if decrypted_old_password is None:
                    return

                while True:
                    new_password = getpass(
                        f"{TerminalUI.PURPLE}Podaj nowe hasło (Enter aby anulować): {TerminalUI.RESET}"
                    )

                    if not new_password:
                        return

                    if len(new_password) < self.MIN_PASSWORD_LENGTH:
                        print(
                            f"{TerminalUI.RED}Hasło musi mieć co najmniej {self.MIN_PASSWORD_LENGTH} znaki.{TerminalUI.RESET}"
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    if new_password == decrypted_old_password:
                        print(
                            f"{TerminalUI.RED}Nie można zmienić hasła na takie samo!{TerminalUI.RESET}"
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    new_password_checker = getpass(
                        f"{TerminalUI.PURPLE}Powtórz hasło: {TerminalUI.RESET}"
                    )

                    if new_password != new_password_checker:
                        print(
                            f"{TerminalUI.RED}Hasło jest niezgodne z podanym!{TerminalUI.RESET}"
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

                    encrypted_password = self.crypto.encrypt_data(new_password)
                    try:
                        self.db.update_password(
                            entry_id,
                            encrypted_password,
                            expected_credentials=self.crypto.authenticated_credentials,
                        )
                    except StaleVaultSessionError:
                        self._show_stale_session_error()
                        return

                    TerminalUI.clear_screen()
                    print(
                        f"{TerminalUI.GREEN}Hasło zmienione pomyślnie!{TerminalUI.RESET}"
                    )
                    time.sleep(2)
                    break

    def _delete_entry(self, entries: list) -> None:
        """Trwale usuwa wybrany wpis po 3-sekundowym ostrzeżeniu i potwierdzeniu."""
        while True:
            TerminalUI.clear_screen()

            if self.db.if_valve_empty():
                return

            TerminalUI.show_entries(entries)

            entry_id = self._prompt_entry_id(
                "\nWybierz ID usługi lub Enter, aby wyjść: "
            )
            if entry_id is None:
                return

            if not self.db.get_entry_by_id(entry_id):
                TerminalUI.show_error("Nie znaleziono wpisu o takim ID.")
                TerminalUI.pause()
                continue

            for i in range(3):
                TerminalUI.clear_screen()
                print(
                    f"\n{TerminalUI.RED}!DZIAŁANIE NIEODWRACALNE!{TerminalUI.YELLOW} "
                    f"- Zastanów się nad tą decyzją!{TerminalUI.GRAY} "
                    f"Potwierdzenie za {3 - i}{TerminalUI.RESET}"
                )
                time.sleep(1)

            TerminalUI.clear_screen()
            second_chance = (
                input(
                    f"{TerminalUI.GRAY}Czy potwierdzasz usunięcie usługi? [y/n]: {TerminalUI.RESET}"
                )
                .strip()
                .lower()
            )

            TerminalUI.clear_screen()
            if second_chance == "y":
                self.db.delete_entry(entry_id)
                TerminalUI.show_success("Wpis usunięty pomyślnie!")
                TerminalUI.pause()
                return
