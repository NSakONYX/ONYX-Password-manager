import time
from getpass import getpass
from pathlib import Path

# from src.admin_functions import seed_test_entries
from onyx_vault.authenticate import handle_auth
from onyx_vault.clipboard import ClipboardManager
from onyx_vault.crypto import CryptoEngine
from onyx_vault.database import Database
from onyx_vault.search import SearchEngine
from onyx_vault.settings_loop import Settings
from onyx_vault.ui import TerminalUI


class OnyxApp:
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

        # seed_test_entries(self.db, self.crypto)

        TerminalUI.clear_screen()
        self._main_loop()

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
