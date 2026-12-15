import csv
import json
import time
from datetime import datetime
from getpass import getpass
from pathlib import Path

import onyx_core
from src.clipboard import ClipboardManager
from src.crypto import CryptoEngine
from src.database import Database
from src.search import SearchEngine
from src.ui import TerminalUI


class OnyxApp:
    MAX_LOGIN_ATTEMPTS = 5

    def __init__(self, db_path: str) -> None:
        """Inicjalizuje połączenie z bazą danych oraz silnik kryptograficzny."""
        self.db = Database(db_path)
        self.crypto = CryptoEngine()

    def seed_demo_entries(self) -> None:
        """Dodaje 15 przykładowych wpisów testowych do skarbca."""
        demo_data = [
            ("Netflix", "jan.kowalski@gmail.com", "N3tfl!x_Stream99"),
            ("Spotify", "jan.kowalski@gmail.com", "Sp0tify#Music2026"),
            ("GitHub", "nixon-dev", "Gh_Token!7721xZ"),
            ("Discord", "nixon#0001", "D1sc0rd_V0ice!88"),
            ("Steam", "nixon_pl", "St3am$Valve2025"),
            ("Allegro", "jan.kowalski@gmail.com", "All3gro_Zakupy44"),
            ("mBank", "10948271", "mB@nk_Secur3!09"),
            ("Revolut", "jan.kowalski@gmail.com", "R3v0lut#Card771"),
            ("XTB", "jan.kowalski@gmail.com", "XTB_Tr@ding2026!"),
            ("Gmail", "jan.kowalski@gmail.com", "G00gl3_Mail#912"),
            ("Instagram", "urbexowe_fotografie", "Inst@_Photo!551"),
            ("YouTube", "jan.kowalski@gmail.com", "YT_Ch@nnel8821"),
            ("Amazon", "jan.kowalski@gmail.com", "Am@zon_Prim3!22"),
            ("ChatGPT", "jan.kowalski@gmail.com", "Op3nAI_Key#404"),
            ("Binance", "jan.kowalski@gmail.com", "B1n@nce_Spot991"),
        ]

        for service, login, password in demo_data:
            encrypted = self.crypto.encrypt_data(password)
            self.db.add_entry(service, login, encrypted)

    def run(self) -> None:
        """Uruchamia aplikację: wyświetla baner, autoryzuje użytkownika i otwiera menu."""
        TerminalUI.clear_screen()
        TerminalUI.show_banner()

        if not self._handle_auth():
            TerminalUI.wait(1)
            TerminalUI.clear_screen()
            return

        TerminalUI.wait(1)
        TerminalUI.clear_screen()
        self._main_loop()

    def _handle_auth(self) -> bool:
        """Obsługuje rejestrację przy pierwszym uruchomieniu lub logowanie (max 3 próby)."""
        creds = self.db.get_master_credentials()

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

                auth_salt, auth_hash, enc_salt = self.crypto.create_master_credentials(
                    passwd
                )
                self.db.save_master_credentials(auth_salt, auth_hash, enc_salt)
                self.crypto.authenticate(passwd, auth_salt, auth_hash, enc_salt)

                TerminalUI.show_info("Skarbiec utworzony i odblokowany.")
                return True

        auth_salt, auth_hash, enc_salt = creds

        for attempt in range(1, self.MAX_LOGIN_ATTEMPTS + 1):
            passwd = getpass("ᴘᴏᴅᴀᴊ ᴋʟᴜᴄᴢ ᴅᴏsᴛᴇᴘᴜ: ")
            TerminalUI.clear_screen()

            if self.crypto.authenticate(passwd, auth_salt, auth_hash, enc_salt):
                TerminalUI.show_info("ʜᴀꜱłᴏ ᴘʀᴀᴡɪᴅłᴏᴡᴇ.\n")
                return True

            remaining = self.MAX_LOGIN_ATTEMPTS - attempt
            if remaining > 0:
                TerminalUI.show_error(f"ʙłęᴅɴᴇ ʜᴀsłᴏ. ᴘᴏᴢᴏsᴛᴀłᴏ ᴘʀóʙ:{remaining}")
                TerminalUI.clear_screen()
            elif remaining == 0 and self.db.get_setting_dead_man_switch():
                self.db.delete_master_secrets()
                self.db.delete_vault()
                TerminalUI.clear_screen()
                TerminalUI.show_error(
                    f"Intruz - baza danych została bezpowrotnie usunięta!{remaining}"
                )
                TerminalUI.clear_screen()
            else:
                TerminalUI.show_error("ᴘʀᴢᴇᴋʀᴏᴄᴢᴏɴᴏ ʟɪᴍɪᴛ ᴘʀóʙ. ᴢᴀᴍʏᴋᴀɴɪᴇ ᴀᴘʟɪᴋᴀᴄᴊɪ.")

        TerminalUI.clear_screen()
        return False

    def _main_loop(self) -> None:
        """Obsługuje główną pętlę nawigacji aplikacji."""
        self.seed_demo_entries()
        while True:
            TerminalUI.show_main_menu()
            choice = TerminalUI.get_input()

            match choice:
                case "1":
                    self._vault_loop()
                case "2":
                    self._settings_loop()
                case "3":
                    self.crypto.lock_vault()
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
                found = self.search.search_by_service(entries, fraze, 10, 40.0)
                TerminalUI.show_entries(found)
                input(f"{TerminalUI.GRAY}Naciśnij enter aby wyjść{TerminalUI.RESET}")
                break
            elif choice == "2":
                TerminalUI.clear_screen()
                fraze = input("Podaj nazwę login: ")
                found = self.search.search_by_login(entries, fraze, 10, 40.0)
                TerminalUI.show_entries(found)
                input(f"{TerminalUI.GRAY}Naciśnij enter aby wyjść{TerminalUI.RESET}")
                break
            else:
                break

    def _vault_loop(self) -> None:
        """Wyświetla listę wpisów i obsługuje akcje na skarbcu."""
        while True:
            TerminalUI.clear_screen()
            entries = self.db.get_all_services()
            TerminalUI.show_entries(entries)

            if not self.db.if_valve_empty():
                TerminalUI.show_vault_menu()
                option = input(
                    f"{TerminalUI.GRAY}Naciśnij Enter, aby cofnąć lub wybierz: {TerminalUI.RESET}"
                ).strip()

            else:
                TerminalUI.show_empty_vault_menu()
                option = input(
                    f"{TerminalUI.RED}BRAK WPISÓW!{TerminalUI.GRAY} Dodaj wpis (1) lub wyjdź klikając ENTER: {TerminalUI.RESET}"
                ).strip()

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

        service_name = input("Podaj nazwę serwisu/usługi: ")
        login = input("Podaj login do serwisu: ")

        while True:
            TerminalUI.clear_screen()
            print(
                f"{TerminalUI.GRAY}Nazwa serwisu: {TerminalUI.RESET}{service_name}{TerminalUI.GRAY}, login: {TerminalUI.RESET}{login} {TerminalUI.RESET}"
            )
            passwd_decrypted = getpass("Podaj hasło: ")
            passwd_check = getpass("Powtórz hasło: ")

            if len(passwd_decrypted) < 4:
                TerminalUI.clear_screen()
                TerminalUI.show_error(
                    f"Hasło jest za krótkie! Musi mieć{TerminalUI.RED} minimum 4 {TerminalUI.RESET}znaki!"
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

        out = self.db.add_entry(service_name, login, password)

        if not out:
            TerminalUI.show_error("Błąd zapisu wpisu! Sprawdz baze danych.")
            TerminalUI.wait(2)

        TerminalUI.clear_screen()
        TerminalUI.show_success("Prawidłowo zapisano wpis w bazie!")
        TerminalUI.wait(2)

    def _prompt_entry_id(self, prompt: str) -> int | None:
        """Pobiera i waliduje ID wpisu od użytkownika; zwraca None przy anulowaniu lub błędzie. Podmetoda _edit_entry."""
        chosen_id = input(f"{TerminalUI.GRAY}{prompt}{TerminalUI.RESET}").strip()

        if not chosen_id:
            return None

        if not chosen_id.isdigit():
            TerminalUI.show_error("ID musi być liczbą.")
            TerminalUI.pause()
            return None

        return int(chosen_id)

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

        decrypted_password = self.crypto.decrypt_data(encrypted_password)
        ClipboardManager.copy(decrypted_password)

        timer = self.db.get_auto_clear_timer()
        if timer > 0:
            ClipboardManager.schedule_clear(decrypted_password, timer)
            TerminalUI.show_success(
                f"Hasło skopiowane do schowka (wyczyści się automatycznie za {timer} s)."
            )
            TerminalUI.pause()
        else:
            TerminalUI.show_success("Hasło skopiowane do schowka.")
            TerminalUI.show_info(
                "Wklej je, a potem naciśnij Enter, aby wyczyścić schowek..."
            )
            TerminalUI.pause()
            ClipboardManager.clear_if_matches(decrypted_password)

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

        decrypted_password = self.crypto.decrypt_data(encrypted_password)
        for i in range(6):
            TerminalUI.clear_screen()
            print(
                f"\n{TerminalUI.GREEN}Hasło to:  {TerminalUI.GRAY}'{decrypted_password}'"
                f"{TerminalUI.RED}  | hasło zniknie za: {6 - i}{TerminalUI.RESET}"
            )
            time.sleep(1)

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
                        print(
                            f"{TerminalUI.RED}Nazwa serwisu jest za krótka!{TerminalUI.GRAY} (min. 1 znaki){TerminalUI.RESET}"
                        )
                        time.sleep(2)
                        TerminalUI.clear_screen()
                        continue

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

                    if len(new_login) < 3:
                        print(
                            f"{TerminalUI.RED}Login jest za krótki!{TerminalUI.GRAY} (min. 3 znaki){TerminalUI.RESET}"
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
                decrypted_old_password = self.crypto.decrypt_data(
                    encrypted_old_password
                )

                while True:
                    new_password = getpass(
                        f"{TerminalUI.PURPLE}Podaj nowe hasło (Enter aby anulować): {TerminalUI.RESET}"
                    )

                    if not new_password:
                        return

                    if len(new_password) < 5:
                        print(
                            f"{TerminalUI.RED}Hasło jest za krótkie!{TerminalUI.GRAY} (min. 5 znaków){TerminalUI.RESET}"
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
                    self.db.update_password(entry_id, encrypted_password)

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

    def change_main_password(self, new_password: str) -> bool:
        """Zmienia hasło główne i ponownie szyfruje cały skarbiec nowym kluczem."""
        if not new_password:
            return False

        encrypted_entries = self.db.get_all_encrypted_entries()
        decrypted_entries: list[tuple[int, str]] = [
            (entry_id, self.crypto.decrypt_data(enc_pass))
            for entry_id, enc_pass in encrypted_entries
        ]

        new_auth_salt, new_auth_hash, new_enc_salt = (
            self.crypto.create_master_credentials(new_password)
        )

        new_crypto = CryptoEngine()
        if not new_crypto.authenticate(
            new_password, new_auth_salt, new_auth_hash, new_enc_salt
        ):
            return False

        reencrypted_entries: list[tuple[bytes, int]] = [
            (new_crypto.encrypt_data(plain_pass), entry_id)
            for entry_id, plain_pass in decrypted_entries
        ]

        if not self.db.update_master_and_vault(
            new_auth_salt,
            new_auth_hash,
            new_enc_salt,
            reencrypted_entries,
        ):
            return False

        self.crypto = new_crypto
        return True

    def _export_data(self) -> None:
        """Eksportuje odszyfrowane wpisy ze skarbca do pliku JSON lub CSV."""
        TerminalUI.clear_screen()
        TerminalUI.show_info("Eksport danych ze skarbca")
        print(
            f"{TerminalUI.YELLOW}UWAGA: Plik eksportu będzie zawierał hasła jawnym tekstem (plaintext)!{TerminalUI.RESET}\n"
        )
        print(f"{TerminalUI.PURPLE}[1] {TerminalUI.RESET}Eksport do JSON")
        print(f"{TerminalUI.PURPLE}[2] {TerminalUI.RESET}Eksport do CSV")
        print(f"{TerminalUI.PURPLE}[Enter] {TerminalUI.RESET}Powrót\n")

        fmt_choice = input(
            f"{TerminalUI.GRAY}Wybierz format eksportu: {TerminalUI.RESET}"
        ).strip()

        if not fmt_choice:
            return
        if fmt_choice not in ("1", "2"):
            TerminalUI.show_error("Nieprawidłowy wybór formatu.")
            TerminalUI.pause()
            return

        password = TerminalUI.get_password(
            "Potwierdź hasłem głównym (Enter aby anulować): "
        )
        if not password:
            return

        creds = self.db.get_master_credentials()
        if not creds:
            TerminalUI.show_error("Błąd odczytu danych z bazy.")
            TerminalUI.pause()
            return

        auth_salt, auth_hash, enc_salt = creds
        if not CryptoEngine().authenticate(password, auth_salt, auth_hash, enc_salt):
            TerminalUI.show_error("Nieprawidłowe hasło główne.")
            TerminalUI.pause()
            return

        entries = self.db.get_all_full_entries()
        if not entries:
            TerminalUI.show_info("Skarbiec jest pusty — brak danych do eksportu.")
            TerminalUI.pause()
            return

        folder_input = (
            input(
                f"{TerminalUI.PURPLE}Folder docelowy (Enter = 'exports/', 'q' = anuluj): {TerminalUI.RESET}"
            )
            .strip()
            .strip("\"'")
        )
        if folder_input.lower() == "q":
            return

        export_dir = (
            Path(folder_input).expanduser() if folder_input else Path("exports")
        )
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        ext = "json" if fmt_choice == "1" else "csv"
        export_path = export_dir / f"onyx_export_{timestamp}.{ext}"

        decrypted_entries = [
            {
                "service": service,
                "login": login,
                "password": self.crypto.decrypt_data(enc_pass),
            }
            for service, login, enc_pass in entries
        ]

        try:
            export_dir.mkdir(parents=True, exist_ok=True)
            if ext == "json":
                with open(export_path, "w", encoding="utf-8") as file:
                    json.dump(decrypted_entries, file, indent=4, ensure_ascii=False)
            else:
                with open(export_path, "w", encoding="utf-8", newline="") as file:
                    writer = csv.DictWriter(
                        file, fieldnames=["service", "login", "password"]
                    )
                    writer.writeheader()
                    writer.writerows(decrypted_entries)

            TerminalUI.show_success(f"Dane wyeksportowane do: {export_path}")
        except OSError:
            TerminalUI.show_error("Nie udało się zapisać pliku eksportu.")

        TerminalUI.pause()

    def _backup_vault(self) -> None:
        """Tworzy kopię zapasową pliku bazy danych ze znacznikiem czasu."""
        TerminalUI.clear_screen()
        TerminalUI.show_info("Kopia zapasowa skarbca")

        folder_input = (
            input(
                f"{TerminalUI.PURPLE}Folder docelowy (Enter = 'backups/', 'q' = anuluj): {TerminalUI.RESET}"
            )
            .strip()
            .strip("\"'")
        )

        if folder_input.lower() == "q":
            return

        backup_dir = (
            Path(folder_input).expanduser() if folder_input else Path("backups")
        )
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        backup_path = backup_dir / f"onyx_backup_{timestamp}.db"

        if self.db.create_backup(backup_path):
            TerminalUI.show_success(f"Kopia zapasowa zapisana w: {backup_path}")
        else:
            TerminalUI.show_error("Nie udało się utworzyć kopii zapasowej.")

        TerminalUI.pause()

    def _set_auto_clear_timer(self) -> None:
        """Pozwala skonfigurować czas automatycznego czyszczenia schowka."""
        TerminalUI.clear_screen()
        current = self.db.get_auto_clear_timer()
        status = f"{current} s" if current > 0 else "wyłączony (ręcznie Enterem)"

        TerminalUI.show_info(f"Automatyczne czyszczenie schowka — aktualnie: {status}")

        raw_value = input(
            f"\n{TerminalUI.PURPLE}Czas w sekundach (0 = wyłącz, Enter = anuluj): {TerminalUI.RESET}"
        ).strip()

        if not raw_value:
            return

        if not raw_value.isdigit():
            TerminalUI.show_error("Podaj poprawną liczbę całkowitą (0 lub więcej).")
            TerminalUI.pause()
            return

        seconds = int(raw_value)
        if seconds > 300:
            TerminalUI.show_error("Maksymalny czas to 300 sekund (5 minut).")
            TerminalUI.pause()
            return

        self.db.update_auto_clear_timer(seconds)

        if seconds == 0:
            TerminalUI.show_success(
                "Timer wyłączony — schowek będzie czyszczony ręcznie Enterem."
            )
        else:
            TerminalUI.show_success(
                f"Ustawiono automatyczne czyszczenie schowka po {seconds} s."
            )

        TerminalUI.pause()

    def _change_password(self) -> None:
        while True:
            TerminalUI.clear_screen()
            TerminalUI.show_info("Zmiana hasła głównego (Enter, aby anulować)")

            old_pass = TerminalUI.get_password("Podaj obecne hasło: ")
            if not old_pass:
                break

            creds = self.db.get_master_credentials()
            if not creds:
                TerminalUI.show_error("Błąd odczytu danych z bazy.")
                TerminalUI.pause()
                break

            auth_salt, auth_hash, enc_salt = creds
            if not CryptoEngine().authenticate(
                old_pass, auth_salt, auth_hash, enc_salt
            ):
                TerminalUI.show_error("Nieprawidłowe obecne hasło.")
                TerminalUI.pause()
                continue

            new_pass = TerminalUI.get_password("Podaj nowe hasło: ")
            if not new_pass:
                break

            confirm_pass = TerminalUI.get_password("Powtórz nowe hasło: ")
            if new_pass != confirm_pass:
                TerminalUI.show_error("Hasła nie są identyczne.")
                TerminalUI.pause()
                continue

            if self.change_main_password(new_pass):
                TerminalUI.show_success("Hasło główne zostało zmienione.")
            else:
                TerminalUI.show_error("Nie udało się zmienić hasła głównego.")

            TerminalUI.pause()
            break

    def _dead_man_switch(self) -> None:
        """Odpowiada za zmianę ustawienia Dead man switch"""
        check = self.db.get_setting_dead_man_switch()

        if not check:
            print("\n")
            TerminalUI.show_info(
                f"Aktualnie ustawienie dead_man_switch jest {TerminalUI.RED}wyłączone!{TerminalUI.RESET}"
            )
            choice = input("Czy chcesz ją włączyć [y/n]: ")

            if choice == "y":
                self.db.update_setting_dead_man_switch(True)
                TerminalUI.show_info("Operacja wykonana z powodzeniem!")
                TerminalUI.wait(1)
            else:
                pass
        else:
            print("\n")
            TerminalUI.show_info(
                f"Aktualnie ustawienie dead_man_switch jest {TerminalUI.GREEN}włączone!{TerminalUI.RESET}"
            )
            choice = input("Czy chcesz ją wyłączyć [y/n]: ")

            if choice == "y":
                self.db.update_setting_dead_man_switch(False)
                TerminalUI.show_info("Operacja wykonana z powodzeniem!")
                TerminalUI.wait(1)
            else:
                pass

    def _generate_password(self) -> None:
        """Uruchamia generator haseł z modułu Rust (onyx_core)"""
        TerminalUI.clear_screen()

        try:
            length_input = input(
                f"{TerminalUI.GRAY}Długość hasła [ENTER = 16]: {TerminalUI.RESET}"
            ).strip()
            length = int(length_input) if length_input else 16

            easy_input = (
                input(
                    f"{TerminalUI.GRAY}Unikać mylących znaków (0/O, 1/l/I)? [t/N]: {TerminalUI.RESET}"
                )
                .strip()
                .lower()
            )
            easy_to_use = easy_input in ("t", "tak", "y", "yes")

            password = onyx_core.generate_password(
                length=length,
                use_lower=True,
                use_upper=True,
                use_digits=True,
                use_symbols=True,
                easy_to_use=easy_to_use,
            )

            TerminalUI.clear_screen()

            print(
                f"\n{TerminalUI.PURPLE}Wygenerowane hasło:{TerminalUI.RESET} {password}"
            )

        except ValueError as e:
            TerminalUI.show_error(str(e))

        input(f"\n{TerminalUI.GRAY}Naciśnij ENTER, aby wrócić...{TerminalUI.RESET}")

    def _clear_vault(self) -> None:
        TerminalUI.clear_screen()

        if self._handle_auth():
            print(
                f"Operacja usuwa {TerminalUI.RED}wszystkie{TerminalUI.RESET} zapisane wpisy z bazy.{TerminalUI.RED} Upewnij się, że zrobiłeś backup bazy!{TerminalUI.RESET}"
            )
            choice = input("(1) aby usunąć, ENTER aby cofnąć: ")

            if choice == "1":
                self.db.delete_vault()
                TerminalUI.clear_screen()
                TerminalUI.show_info("Wszystkie wpisy usunięte pomyślnie")
                TerminalUI.wait(1)

    def run_password_audit(self) -> None:
        TerminalUI.clear_screen()
        raw_rows = self.db.get_all_entries_with_passwords()
        if not raw_rows:
            print("Baza jest pusta — brak haseł do audytu.")
            return

        payload: list[tuple[int, str, str, str]] = []
        try:
            for entry_id, service, login, encrypted_pwd in raw_rows:
                plain_pwd = self.crypto.decrypt_data(encrypted_pwd)
                payload.append((entry_id, service, login, plain_pwd))

            report = onyx_core.audit_vault(payload)
        finally:
            payload.clear()

        priority = {"SŁABE": 0, "ŚREDNIE": 1, "SILNE": 2, "BARDZO SILNE": 3}
        report.sort(key=lambda r: (priority.get(r.status, 99), r.effective_bits))

        print(f"\n{'ID':<4} {'SERWIS':<18} {'SIŁA':<14} {'ENTROPIA':<10} UWAGI")
        print("-" * 80)
        for item in report:
            notes = "; ".join(item.reasons) if item.reasons else "Brak zastrzeżeń"
            print(
                f"{item.id:<4} {item.service:<18} {item.status:<14} "
                f"{item.effective_bits:>5.1f} bit  {notes}"
            )

        input("\n{TerminalUI.GRAY}Naciśnij ENTER aby kontynuować...{TerminalUI.RESET}")

    def _settings_loop(self) -> None:
        """Obsługuje podmenu ustawień skarbca."""

        while True:
            TerminalUI.settings_menu(
                clipboard_timeout=self.db.get_setting_clipboard_timeout(),
                dead_man_switch=self.db.get_setting_dead_man_switch(),
            )
            choice = input(
                f"{TerminalUI.GRAY}Podaj swoj wybor (ENTER aby wyjść): {TerminalUI.RESET}"
            )

            match choice:
                case "1":
                    self._change_password()
                case "2":
                    self.run_password_audit()
                case "3":
                    self._generate_password()
                case "4":
                    self._backup_vault()
                case "5":
                    self._export_data()
                case "6":
                    self._clear_vault()
                case "7":
                    self._set_auto_clear_timer()
                case "8":
                    self._dead_man_switch()
                case "":
                    TerminalUI.clear_screen()
                    return
                case _:
                    TerminalUI.clear_screen()
                    return
