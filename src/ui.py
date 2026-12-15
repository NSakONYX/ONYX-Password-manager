import getpass
import os
import time


class TerminalUI:
    PURPLE = "\033[95m"
    DARK_PURPLE = "\033[35m"
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    GRAY = "\033[90m"
    RESET = "\033[0m"

    @staticmethod
    def type_print(text: str, delay: float = 0.002):
        for char in text:
            print(char, end="", flush=True)
            time.sleep(delay)
        print()

    @staticmethod
    def show_banner():
        banner = r"""
 ██████╗ ███╗   ██╗██╗   ██╗██╗  ██╗
██╔═══██╗████╗  ██║╚██╗ ██╔╝╚██╗██╔╝
██║   ██║██╔██╗ ██║ ╚████╔╝  ╚███╔╝ 
██║   ██║██║╚██╗██║  ╚██╔╝   ██╔██╗ 
╚██████╔╝██║ ╚████║   ██║   ██╔╝ ██╗
 ╚═════╝ ╚═╝  ╚═══╝   ╚═╝   ╚═╝  ╚═╝"""

        subtitle = "     ━━━  K E Y C H A I N  ━━━"

        TerminalUI.type_print(f"{TerminalUI.PURPLE}{banner}{TerminalUI.RESET}")
        TerminalUI.type_print(
            f"{TerminalUI.DARK_PURPLE}{subtitle}{TerminalUI.RESET}\n", 0.04
        )

    @staticmethod
    def clear_screen():
        os.system("cls" if os.name == "nt" else "clear")

    @staticmethod
    def show_main_menu():
        """
        1: pokaz hasla
        2: ustawienia
        3: wyjdz
        """

        print(f"   {TerminalUI.PURPLE}[1]{TerminalUI.RESET} Pokaż zapisane hasła")
        print(f"   {TerminalUI.PURPLE}[2]{TerminalUI.RESET}     Ustawienia")
        print(f"   {TerminalUI.PURPLE}[3]{TerminalUI.RESET}       Wyjdź\n")

    @staticmethod
    def get_input(prompt: str = "Wybierz opcję: ") -> str:
        return input(f"{TerminalUI.PURPLE}❯ {TerminalUI.RESET}{prompt}").strip()

    @staticmethod
    def get_password(prompt: str = "Hasło główne: ") -> str:
        return getpass.getpass(f"{TerminalUI.PURPLE}❯ {TerminalUI.RESET}{prompt}")

    @staticmethod
    def show_success(message: str):
        print(f"{TerminalUI.GREEN}[✓] {message}{TerminalUI.RESET}")

    @staticmethod
    def show_error(message: str):
        print(f"{TerminalUI.RED}[✗] {message}{TerminalUI.RESET}")
        time.sleep(1)

    @staticmethod
    def show_info(message: str):
        print(f"{TerminalUI.YELLOW}[i] {message}{TerminalUI.RESET}")

    @staticmethod
    def pause():
        input(f"{TerminalUI.GRAY}Naciśnij Enter, aby kontynuować...{TerminalUI.RESET}")

    @staticmethod
    def wait(val: int):
        time.sleep(val)

    @staticmethod
    def show_entries(entries: list[tuple]):
        if not entries:
            TerminalUI.show_info("Skarbiec jest pusty.")
            return

        print(
            f"\n{TerminalUI.PURPLE}{'ID':<5} {'SERWIS':<20} {'LOGIN':<25}{TerminalUI.RESET}"
        )
        print(f"{TerminalUI.GRAY}{'─' * 52}{TerminalUI.RESET}")
        for entry_id, service, login in entries:
            print(
                f"{TerminalUI.PURPLE}{entry_id:<5}{TerminalUI.RESET} {service:<20} {login:<35}\n"
            )
            print(f"{TerminalUI.GRAY}{'─' * 52}{TerminalUI.RESET}")

    @classmethod
    def show_vault_menu(cls):
        """
        1. kopiuj haslo
        2. pokaz haslo
        3. edytuj
        4. usun
        5. wyszukaj
        """

        options = [
            ("[1]", "Dodaj wpis", cls.GREEN),
            ("[2]", "Kopiuj hasło", cls.YELLOW),
            ("[3]", "Pokaż hasło", cls.DARK_PURPLE),
            ("[4]", "Edytuj", cls.PURPLE),
            ("[5]", "Usuń", cls.RED),
            ("[6]", "Wyszukaj", cls.GRAY),
        ]

        menu = "   ".join(
            f"{color}{key}{cls.RESET} {label}" for key, label, color in options
        )
        print(f"\n{menu}")

    @classmethod
    def show_empty_vault_menu(cls):
        """
        1. kopiuj haslo
        2. pokaz haslo
        3. edytuj
        4. usun
        5. wyszukaj
        """

        options = [
            ("[1]", "Dodaj wpis", cls.GREEN),
            ("[2]", "Kopiuj hasło", cls.GRAY),
            ("[3]", "Pokaż hasło", cls.GRAY),
            ("[4]", "Edytuj", cls.GRAY),
            ("[5]", "Usuń", cls.GRAY),
            ("[6]", "Wyszukaj", cls.GRAY),
        ]

        menu = "   ".join(
            f"{color}{key}{cls.RESET} {label}" for key, label, color in options
        )
        print(f"\n{menu}")

    @classmethod
    def settings_menu(
        cls,
        clipboard_timeout: int,
        dead_man_switch: bool,
        business_mode: bool = False,
    ) -> None:
        """Wyświetla pełne menu ustawień skarbca."""
        cls.clear_screen()
        cls.settings_menu_first_piece()
        cls.settings_menu_second_piece(
            clipboard_timeout=clipboard_timeout,
            dead_man_switch=dead_man_switch,
            business_mode=business_mode,
        )

    @classmethod
    def _color_tag(cls, tag: str, enabled: bool) -> str:
        color = cls.GREEN if enabled else cls.RED
        return f"{color}{tag}{cls.RESET}"

    @classmethod
    def settings_menu_second_piece(
        cls,
        clipboard_timeout: int,
        dead_man_switch: bool,
        business_mode: bool = False,
    ) -> None:
        """Wyświetla drugi człon menu opcji z kolorowym statusem włączenia."""

        options = [
            (
                cls._color_tag("[7]", clipboard_timeout > 0),
                " Czas aut. czyszczenia schowka",
            ),
            (cls._color_tag("[8]", dead_man_switch), " Dead man switch"),
            (cls._color_tag("[9]", False), " Tryb dla firm / menager urządzeń"),
        ]

        print(f"{cls.PURPLE}{'━' * 10} Opcje (on/off) {'━' * 13}{cls.RESET}")
        for badge, label in options:
            print(f"{badge}{label}")
        print(f"{cls.PURPLE}{'━' * 10}{'━' * 29}{cls.RESET}")

    @classmethod
    def settings_menu_first_piece(cls):
        """Wyświetla pierwszy człon menu opcji, z funkcjami do wykonania"""

        options = [
            (
                "[1] ",
                "Zmiana hasla glownego",
            ),
            ("[2] ", "Audyt siły haseł"),
            ("[3] ", "Generator haseł"),
            ("[4] ", "Kopia zapasowa skarbca"),
            ("[5] ", "Eksport danych (JSON/CSV)"),
            ("[6] ", "Zerowanie bazy wpisów"),
        ]

        print(f"{cls.PURPLE}{'━' * 10} Funkcje dodatkowe {'━' * 10}{cls.RESET}")
        for index, menu_option in options:
            print(f"{cls.PURPLE}{index}{cls.RESET}{menu_option}")

    @classmethod
    def show_edit_entry_menu(cls):
        """
        1. nazwa serwisu
        2. login
        3. haslo
        """

        options = [
            ("[1]", "Nazwa serwisu", cls.PURPLE),
            ("[2]", "Login", cls.GREEN),
            ("[3]", "Haslo", cls.YELLOW),
        ]

        menu = "   ".join(
            f"{color}{key}{cls.RESET} {label}" for key, label, color in options
        )
        print(f"{TerminalUI.GRAY}Mozliwe opcje edycji: {TerminalUI.RESET}\n{menu}")
