import csv
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from cryptography.fernet import InvalidToken
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from onyx_vault import onyx_core
from onyx_vault.clipboard import ClipboardManager
from onyx_vault.crypto import CryptoEngine
from onyx_vault.database import Database, StaleVaultSessionError
from onyx_vault.paths import ensure_private_dir, get_backups_dir, get_exports_dir
from onyx_vault.ui import TerminalUI


class Settings:
    def __init__(
        self,
        db: Database,
        crypto: CryptoEngine,
        clipboard: ClipboardManager | None = None,
    ):
        self.db = db
        self.crypto = crypto
        self.clipboard = clipboard or ClipboardManager()

    @staticmethod
    def _fit(text: str, width: int) -> str:
        """Przycina lub dopełnia tekst do dokładnie `width` znaków."""
        if len(text) <= width:
            return f"{text:<{width}}"
        return f"{text[: width - 1]}…"

    def run_password_audit(self) -> None:
        TerminalUI.clear_screen()
        raw_rows = self.db.get_all_entries_with_passwords()
        if not raw_rows:
            print("Baza jest pusta — brak haseł do audytu.")
            TerminalUI.pause()
            return

        meta_by_id: dict[int, tuple[str, str]] = {}
        payload: list[tuple[int, str, str, str]] = []
        try:
            for entry_id, service, login, encrypted_pwd in raw_rows:
                meta_by_id[entry_id] = (service, login)
                plain_pwd = self.crypto.decrypt_data(encrypted_pwd)
                payload.append((entry_id, service, login, plain_pwd))

            report = onyx_core.audit_vault(payload)
        except (InvalidToken, TypeError, UnicodeDecodeError):
            TerminalUI.show_error("Nie udało się odszyfrować wszystkich wpisów do audytu.")
            TerminalUI.pause()
            return
        finally:
            payload.clear()

        priority = {"SŁABE": 0, "ŚREDNIE": 1, "SILNE": 2, "BARDZO SILNE": 3}
        report.sort(key=lambda r: (priority.get(r.status, 99), r.effective_bits))

        page = 0
        page_size = 20
        total_pages = (len(report) + page_size - 1) // page_size

        while True:
            TerminalUI.clear_screen()
            term_width = shutil.get_terminal_size((140, 24)).columns
            max_notes = max(20, term_width - 81)

            header = (
                f"{'NR':<4} {'ID':<5} {'SERWIS':<16} {'LOGIN':<26} "
                f"{'SIŁA':<13} {'ENTROPIA':<10} UWAGI"
            )
            print(f"\n{TerminalUI.PURPLE}{header}{TerminalUI.RESET}")
            print("━" * min(term_width, 150))

            start = page * page_size
            end = start + page_size
            for idx, item in enumerate(report[start:end], start=start + 1):
                _, login = meta_by_id.get(item.id, (item.service, ""))
                notes_raw = (
                    "; ".join(item.reasons) if item.reasons else "Brak zastrzeżeń"
                )
                notes = (
                    self._fit(notes_raw, max_notes)
                    if len(notes_raw) > max_notes
                    else notes_raw
                )
                print(
                    f"{TerminalUI.PURPLE}{idx:<4}{TerminalUI.RESET} "
                    f"{item.id:<5} "
                    f"{self._fit(item.service, 16)} "
                    f"{self._fit(login, 26)} "
                    f"{item.status:<13} "
                    f"{item.effective_bits:>5.1f} bit  "
                    f"{notes}"
                )

            nav = (
                f"  |  {TerminalUI.PURPLE}[N/P]{TerminalUI.RESET} Strona {page + 1}/{total_pages}"
                if total_pages > 1
                else ""
            )
            print(
                f"\n{TerminalUI.PURPLE}[1-{len(report)}]{TerminalUI.RESET} Kopiuj hasło  |  "
                f"{TerminalUI.PURPLE}[E]{TerminalUI.RESET} Eksport do Excela (.xlsx){nav}  |  "
                f"{TerminalUI.GRAY}[ENTER] Powrót{TerminalUI.RESET}"
            )
            choice = input(f"{TerminalUI.GRAY}> {TerminalUI.RESET}").strip()

            if not choice:
                break

            low = choice.lower()
            if low == "n" and page + 1 < total_pages:
                page += 1
                continue
            if low == "p" and page > 0:
                page -= 1
                continue
            if low == "e":
                self._export_audit_excel(report, meta_by_id)
                continue

            if choice.isdecimal():
                try:
                    idx = int(choice) - 1
                except ValueError:
                    idx = -1
                if 0 <= idx < len(report):
                    selected = report[idx]
                    encrypted_pwd = self.db.get_password(selected.id)
                    if encrypted_pwd:
                        try:
                            plain_pwd = self.crypto.decrypt_data(encrypted_pwd)
                        except (InvalidToken, TypeError, UnicodeDecodeError):
                            TerminalUI.show_error("Nie udało się odszyfrować wybranego hasła.")
                            TerminalUI.pause()
                            continue
                        timeout = self.db.get_auto_clear_timer()
                        ClipboardManager.copy_secret(plain_pwd, timeout)

                        _, login = meta_by_id.get(selected.id, (selected.service, ""))
                        if timeout > 0:
                            TerminalUI.show_success(
                                f"Skopiowano hasło dla: {selected.service} ({login}) — wyczyści się za {timeout} s."
                            )
                            TerminalUI.pause()
                        else:
                            try:
                                TerminalUI.show_success(
                                    f"Skopiowano hasło dla: {selected.service} ({login})"
                                )
                                input(
                                    f"{TerminalUI.GRAY}Naciśnij ENTER, aby wyczyścić schowek i wrócić...{TerminalUI.RESET}"
                                )
                            finally:
                                ClipboardManager.clear_secret()
                    else:
                        TerminalUI.show_error("Nie znaleziono wpisu w bazie.")
                        TerminalUI.pause()
                else:
                    TerminalUI.show_error("Nieprawidłowy numer wpisu.")
                    TerminalUI.pause()
            else:
                TerminalUI.show_error("Nieznana opcja.")
                TerminalUI.pause()

    def _export_audit_excel(
        self, report: list, meta_by_id: dict[int, tuple[str, str]]
    ) -> None:
        """Zapisuje raport z audytu (bez haseł jawnych) do sformatowanego pliku .xlsx."""
        wb = Workbook()
        ws = wb.active
        ws.title = "Audyt Haseł"

        headers = ["Nr", "ID", "Serwis", "Login", "Siła", "Entropia [bit]", "Uwagi"]
        ws.append(headers)

        header_fill = PatternFill(
            start_color="2D1B4E", end_color="2D1B4E", fill_type="solid"
        )
        header_font = Font(bold=True, color="FFFFFF")
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        status_fills = {
            "SŁABE": PatternFill(
                start_color="FFC7CE", end_color="FFC7CE", fill_type="solid"
            ),
            "ŚREDNIE": PatternFill(
                start_color="FFEB9C", end_color="FFEB9C", fill_type="solid"
            ),
            "SILNE": PatternFill(
                start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"
            ),
            "BARDZO SILNE": PatternFill(
                start_color="92D050", end_color="92D050", fill_type="solid"
            ),
        }

        for idx, item in enumerate(report, start=1):
            _, login = meta_by_id.get(item.id, (item.service, ""))
            notes = "; ".join(item.reasons) if item.reasons else "Brak zastrzeżeń"
            row_idx = idx + 1

            ws.cell(row=row_idx, column=1, value=idx)
            ws.cell(row=row_idx, column=2, value=item.id)

            c_service = ws.cell(row=row_idx, column=3, value=str(item.service))
            c_service.data_type = "s"

            c_login = ws.cell(row=row_idx, column=4, value=str(login))
            c_login.data_type = "s"

            c_status = ws.cell(row=row_idx, column=5, value=str(item.status))
            c_status.alignment = Alignment(horizontal="center")
            if item.status in status_fills:
                c_status.fill = status_fills[item.status]

            ws.cell(row=row_idx, column=6, value=round(float(item.effective_bits), 1))

            c_notes = ws.cell(row=row_idx, column=7, value=notes)
            c_notes.data_type = "s"

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:G{len(report) + 1}"

        for col in ws.columns:
            max_len = max((len(str(cell.value or "")) for cell in col), default=10)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(
                max_len + 4, 55
            )

        try:
            export_dir = ensure_private_dir(get_exports_dir())
            file_path = export_dir / (
                f"onyx_audit_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.xlsx"
            )
            wb.save(file_path)
            TerminalUI.show_success(f"Raport zapisano w: {file_path}")
        except OSError as e:
            TerminalUI.show_error(f"Błąd zapisu pliku Excel: {e}")

        TerminalUI.pause()

    def _clear_vault(self) -> None:
        TerminalUI.clear_screen()

        password = TerminalUI.get_password("Potwierdź hasłem głównym (Enter aby anulować): ")
        if not password:
            return
        credentials = self.db.get_master_credentials()
        if credentials is None or not CryptoEngine().authenticate(password, *credentials):
            TerminalUI.show_error("Nie udało się potwierdzić hasła głównego.")
            TerminalUI.pause()
            return

        print(
            f"Operacja usuwa {TerminalUI.RED}wszystkie{TerminalUI.RESET} zapisane wpisy z bazy."
        )
        if input("(1) aby usunąć, ENTER aby cofnąć: ").strip() != "1":
            return
        try:
            self.db.delete_vault(expected_credentials=credentials)
        except StaleVaultSessionError:
            TerminalUI.show_error("Skarbiec zmienił się w innej sesji. Ponów operację.")
            TerminalUI.pause()
            return
        TerminalUI.clear_screen()
        TerminalUI.show_info("Wszystkie wpisy usunięte pomyślnie")
        TerminalUI.wait(1)

    def _generate_password(self) -> None:
        """Uruchamia generator haseł z modułu Rust (onyx_core)"""
        TerminalUI.clear_screen()

        try:
            length_input = input(
                f"{TerminalUI.GRAY}Długość hasła [ENTER = 16]: {TerminalUI.RESET}"
            ).strip()
            length = int(length_input) if length_input else 16
            if not 4 <= length <= 256:
                raise ValueError("Długość hasła musi wynosić od 4 do 256 znaków.")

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
            if not self.crypto.authenticate(old_pass, auth_salt, auth_hash, enc_salt):
                TerminalUI.show_error("Nieprawidłowe obecne hasło.")
                TerminalUI.pause()
                continue

            new_pass = TerminalUI.get_password("Podaj nowe hasło: ")
            if not new_pass:
                break

            if new_pass == old_pass:
                TerminalUI.show_error("Nowe hasło musi różnić się od obecnego.")
                TerminalUI.pause()
                continue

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

    def change_main_password(self, new_password: str) -> bool:
        """Zmienia hasło główne i ponownie szyfruje cały skarbiec nowym kluczem."""
        if not new_password:
            return False

        credentials = self.crypto.authenticated_credentials
        if credentials is None:
            return False
        encrypted_entries = self.db.get_all_encrypted_entries()
        try:
            decrypted_entries = [
                (entry_id, self.crypto.decrypt_data(enc_pass))
                for entry_id, enc_pass in encrypted_entries
            ]
        except InvalidToken:
            return False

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
            expected_entries=encrypted_entries,
            expected_credentials=credentials,
        ):
            return False

        return self.crypto.authenticate(
            new_password, new_auth_salt, new_auth_hash, new_enc_salt
        )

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

        try:
            seconds = int(raw_value) if raw_value.isdecimal() else -1
        except ValueError:
            seconds = -1
        if seconds < 0:
            TerminalUI.show_error("Podaj poprawną liczbę całkowitą (0 lub więcej).")
            TerminalUI.pause()
            return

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

    def _backup_vault(self) -> None:
        """Tworzy kopię zapasową pliku bazy danych ze znacznikiem czasu."""
        TerminalUI.clear_screen()
        TerminalUI.show_info("Kopia zapasowa skarbca")

        default_dir = get_backups_dir()
        folder_input = (
            input(
                f"{TerminalUI.PURPLE}Folder docelowy (Enter = '{default_dir}', 'q' = anuluj): {TerminalUI.RESET}"
            )
            .strip()
            .strip("\"'")
        )

        if folder_input.lower() == "q":
            return

        if folder_input:
            backup_dir = Path(folder_input).expanduser()
        else:
            try:
                backup_dir = ensure_private_dir(default_dir)
            except OSError:
                TerminalUI.show_error(
                    "Nie udało się utworzyć folderu na kopie zapasowe."
                )
                TerminalUI.pause()
                return

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        backup_path = backup_dir / f"onyx_backup_{timestamp}.db"

        if self.db.create_backup(backup_path):
            TerminalUI.show_success(f"Kopia zapasowa zapisana w: {backup_path}")
        else:
            TerminalUI.show_error("Nie udało się utworzyć kopii zapasowej.")

        TerminalUI.pause()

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

        TerminalUI.clear_screen()

        password = TerminalUI.get_password(
            "Potwierdź hasłem głównym (Enter aby anulować): "
        )
        TerminalUI.clear_screen()
        if not password:
            return

        creds = self.db.get_master_credentials()
        if not creds:
            TerminalUI.show_error("Błąd odczytu danych z bazy.")
            TerminalUI.pause()
            return

        auth_salt, auth_hash, enc_salt = creds
        if not self.crypto.authenticate(password, auth_salt, auth_hash, enc_salt):
            TerminalUI.show_error("Nieprawidłowe hasło główne.")
            TerminalUI.pause()
            return

        entries = self.db.get_all_full_entries()
        if not entries:
            TerminalUI.show_info("Skarbiec jest pusty — brak danych do eksportu.")
            TerminalUI.pause()
            return

        default_dir = get_exports_dir()
        folder_input = (
            input(
                f"{TerminalUI.PURPLE}Folder docelowy (Enter = '{default_dir}', 'q' = anuluj): {TerminalUI.RESET}"
            )
            .strip()
            .strip("\"'")
        )
        if folder_input.lower() == "q":
            return

        use_default = not folder_input
        export_dir = default_dir if use_default else Path(folder_input).expanduser()
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        ext = "json" if fmt_choice == "1" else "csv"
        export_path = export_dir / f"onyx_export_{timestamp}.{ext}"

        try:
            decrypted_entries = [
                {
                    "service": service,
                    "login": login,
                    "password": self.crypto.decrypt_data(enc_pass),
                }
                for service, login, enc_pass in entries
            ]
        except (InvalidToken, TypeError, UnicodeDecodeError):
            TerminalUI.show_error("Nie udało się odszyfrować wszystkich wpisów do eksportu.")
            TerminalUI.pause()
            return

        try:
            if use_default:
                ensure_private_dir(export_dir)
            else:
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

    def _restore_vault(self) -> bool:
        """Przywraca całą bazę danych (wpisy, ustawienia, master password) z pliku .db."""
        TerminalUI.clear_screen()
        TerminalUI.show_info("Przywracanie skarbca z kopii zapasowej (.db)")

        default_dir = get_backups_dir()
        raw_path = (
            input(
            f"{TerminalUI.PURPLE}Ścieżka bezwzględna lub nazwa pliku z katalogu '{default_dir}' "
            f"(Enter = anuluj): {TerminalUI.RESET}"
            )
            .strip()
            .strip("\"'")
        )
        if not raw_path:
            return False

        try:
            backup_path = (default_dir / Path(raw_path).expanduser()).resolve(strict=True)
            active_path = (
                self.db.db_path
                if self.db.db_path == ":memory:"
                else str(Path(self.db.db_path).resolve())
            )
            creds = self.db.read_backup_credentials(backup_path)
        except (OSError, RuntimeError, ValueError):
            TerminalUI.show_error("Nie można otworzyć pliku kopii zapasowej.")
            TerminalUI.pause()
            return False
        if not creds:
            TerminalUI.show_error(
                "Nieprawidłowy lub uszkodzony plik kopii zapasowej ONYX."
            )
            TerminalUI.pause()
            return False

        backup_pass = TerminalUI.get_password(
            "Podaj Master Password dla tego backupu (Enter = anuluj): "
        )
        if not backup_pass:
            return False

        if not CryptoEngine().authenticate(backup_pass, *creds):
            TerminalUI.show_error("Nieprawidłowe hasło dla wybranego pliku backupu.")
            TerminalUI.pause()
            return False

        print(
            f"\n{TerminalUI.RED}UWAGA: Obecna baza danych zostanie całkowicie nadpisana!{TerminalUI.RESET}"
        )
        TerminalUI.show_info(f"Plik do wczytania: {backup_path}\nAktywna baza: {active_path}")
        confirm = input("(1) aby przywrócić, ENTER aby cofnąć: ").strip()
        if confirm != "1":
            return False

        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
        safety_path = default_dir / f"pre_restore_{stamp}.db"
        try:
            ensure_private_dir(default_dir)
            backup_created = self.db.create_backup(safety_path)
        except OSError:
            backup_created = False
        if not backup_created:
            TerminalUI.show_error("Nie udało się utworzyć kopii bezpieczeństwa obecnej bazy.")
            TerminalUI.pause()
            return False

        if not self.db.restore_from_backup(backup_path, expected_credentials=creds):
            TerminalUI.show_error("Nie udało się przywrócić bazy danych.")
            TerminalUI.pause()
            return False

        self.crypto.lock_vault()
        TerminalUI.show_success(
            f"Przywrócono {active_path} z kopii {backup_path}."
        )
        TerminalUI.show_info(f"Kopia sprzed importu: {safety_path}")
        TerminalUI.pause()
        return True

    def run(self) -> None:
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
                    if self._restore_vault():
                        TerminalUI.clear_screen()
                        sys.exit(0)
                case "8":
                    self._set_auto_clear_timer()
                case "9":
                    self._dead_man_switch()
                case "":
                    TerminalUI.clear_screen()
                    return
                case _:
                    TerminalUI.clear_screen()
                    return
