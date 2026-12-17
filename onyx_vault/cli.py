import argparse
import sys

from onyx_vault import onyx_core
from onyx_vault.app import OnyxApp
from onyx_vault.clipboard import ClipboardManager
from onyx_vault.ui import TerminalUI


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="onyx-keychain",
        description="ONYX Vault — menedżer haseł w terminalu.",
    )
    subparsers = parser.add_subparsers(dest="command")

    # Jedyna szybka podkomenda na start (bez logowania do sejfu)
    gen_parser = subparsers.add_parser("gen", help="Generuje losowe hasło")
    gen_parser.add_argument(
        "length", nargs="?", type=int, default=16, help="Długość hasła (domyślnie: 16)"
    )
    gen_parser.add_argument(
        "-c", "--copy", action="store_true", help="Kopiuj wynik do schowka"
    )

    args = parser.parse_args()

    if args.command == "gen":
        try:
            pwd = onyx_core.generate_password(
                length=args.length,
                use_lower=True,
                use_upper=True,
                use_digits=True,
                use_symbols=True,
                easy_to_use=False,
            )
        except ValueError as e:
            print(f"Błąd: {e}", file=sys.stderr)
            raise SystemExit(1)

        print(pwd)
        if args.copy:
            ClipboardManager.copy(pwd)
            print("(Skopiowano do schowka)")
        return

    try:
        app = OnyxApp()
        app.run()
    except (KeyboardInterrupt, EOFError):
        print(f"{TerminalUI.RESET}\n{TerminalUI.GRAY}Przerwano.{TerminalUI.RESET}")
        raise SystemExit(130)
