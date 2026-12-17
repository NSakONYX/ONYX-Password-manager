# Onyx Keychain

![Python](https://img.shields.io/badge/Python-3.11%2B-8A2BE2?style=for-the-badge&logo=python&logoColor=white)
![Rust](https://img.shields.io/badge/Rust-onyx__core-DEA584?style=for-the-badge&logo=rust&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-Lokalna%20Baza-4B0082?style=for-the-badge&logo=sqlite&logoColor=white)
![Cryptography](https://img.shields.io/badge/Kryptografia-Fernet%20%2F%20PBKDF2-6A0DAD?style=for-the-badge)
![Pytest](https://img.shields.io/badge/Testy-Pytest-9370DB?style=for-the-badge&logo=pytest&logoColor=white)

Lekki, w 100% offline'owy menedżer haseł działający w terminalu (komenda CLI: `onyx-keychain`), napisany w Pythonie z modułami Rusta i SQLite. Zaprojektowany z naciskiem na czystą architekturę, dobre praktyki kryptograficzne oraz bezpieczne lokalne przechowywanie danych.

---

## Funkcjonalności

- **100% Offline i Local-First:** Wszystkie dane logowania zostają na Twoim komputerze w lokalnej bazie SQLite w katalogu danych użytkownika (bez chmury i bez połączeń sieciowych).
- **Silne szyfrowanie:** Hasła są szyfrowane za pomocą Fernet (AES-128-CBC + uwierzytelnianie HMAC-SHA256), a klucze wyprowadzane przy użyciu funkcji PBKDF2-HMAC-SHA256.
- **Separacja kluczy (Key Separation):** Aplikacja używa dwóch niezależnych soli kryptograficznych (`auth_salt` i `enc_salt`), rozdzielając weryfikację hasła głównego od szyfrowania skarbca.
- **Bezpieczna obsługa schowka:** Kopiowanie haseł bezpośrednio do schowka bez wypisywania ich w historii terminala, wraz z bezpiecznym czyszczeniem (schowek jest czyszczony tylko wtedy, gdy nadal znajduje się w nim skopiowane hasło).
- **Interfejs TUI i CLI:** Autorski interfejs terminalowy z kolorowaniem ANSI, maskowaniem wpisywanych haseł (`getpass`), prostą nawigacją oraz szybkim generatorem haseł z poziomu terminala.

---

## Architektura bezpieczeństwa

Onyx Keychain został zaprojektowany przy założeniu, że atakujący może uzyskać dostęp do pliku `vault.db` oraz kodu źródłowego:

1. **Brak hasła głównego i kluczy na dysku:** Ani Master Password, ani klucz szyfrujący Fernet nigdy nie są zapisywane w bazie danych. Klucz szyfrujący jest wyliczany w locie przy logowaniu i istnieje wyłącznie w pamięci RAM przez czas trwania sesji.
2. **Separacja kluczy kryptograficznych:**
   - `auth_salt` + Master Password → wylicza `auth_hash` (zapisany w tabeli `master_secrets` wyłącznie do sprawdzania poprawności logowania).
   - `enc_salt` + Master Password → wylicza klucz szyfrujący Fernet (trzymany wyłącznie w pamięci operacyjnej).
   - Znajomość `auth_hash` nie pozwala w żaden sposób wyliczyć klucza szyfrującego skarbiec.
3. **Unikalność każdego wpisu:** Fernet automatycznie generuje losowy wektor inicjalizujący (IV) dla każdego szyfrowanego hasła, dzięki czemu dwa identyczne hasła zapisane w bazie wyglądają zupełnie inaczej.

---

## Struktura projektu

```text
ONYX-Password-manager/
├── onyx_core/              # Kod Rust budowany razem z pakietem Pythona
│   ├── lib.rs
│   ├── pass_audit.rs       # Ocena siły i powtarzalności zapisanych haseł
│   └── pass_generator.rs   # Bezpieczny generator haseł z opcjami użytkownika
├── onyx_vault/             # Główna paczka aplikacji w Pythonie
│   ├── __init__.py         # Inicjalizacja pakietu
│   ├── app.py              # Główny kontroler aplikacji i logika menu
│   ├── authenticate.py     # Logowanie i konfiguracja hasła głównego
│   ├── cli.py              # Punkt wejścia CLI (argparse) dla komendy onyx-keychain
│   ├── clipboard.py        # Kopiowanie i bezpieczne czyszczenie schowka
│   ├── crypto.py           # Wyprowadzanie kluczy (PBKDF2) i szyfrowanie Fernet
│   ├── database.py         # Warstwa dostępu do bazy SQLite
│   ├── paths.py            # Rozwiązywanie systemowych ścieżek danych (XDG / APPDATA)
│   ├── settings_loop.py    # Ustawienia, backup/restore, eksport i audyt
│   └── ui.py               # Interfejs terminalowy, style ANSI i obsługa wejścia
├── tests/
│   ├── test_crypto.py      # Testy jednostkowe warstwy kryptograficznej
│   └── test_database.py    # Testy jednostkowe operacji na bazie danych
├── install.ps1             # Automatyczny instalator dla Windows (PowerShell)
├── install.sh              # Automatyczny instalator dla Linux / macOS
├── main.py                 # Wrapper delegujący do onyx_vault.cli:main
├── pyproject.toml          # Konfiguracja paczki i skryptu CLI (onyx-keychain)
└── requirements.txt        # Zależności projektu
```

### Gdzie zapisywane są dane?

Baza danych, kopie zapasowe i eksporty tworzone są automatycznie **poza katalogiem repozytorium** (na systemach uniksowych katalog otrzymuje uprawnienia `0700`):

- **Linux (XDG):** `~/.local/share/onyx/vault/` (respektuje `$XDG_DATA_HOME`)
- **macOS:** `~/Library/Application Support/onyx/vault/`
- **Windows:** `%APPDATA%\onyx\vault\`

Struktura katalogu danych:
```text
vault/
├── vault.db     # Lokalna baza SQLite (tworzona przy pierwszym uruchomieniu)
├── backups/     # Domyślny folder na kopie zapasowe .db
└── exports/     # Domyślny folder na eksporty (JSON, CSV, raporty audytu .xlsx)
```

Ścieżkę można tymczasowo nadpisać zmienną środowiskową `ONYX_VAULT_DATA_DIR` (przydatne np. do testów na osobnej bazie).

---

## Instalacja i uruchomienie

### Instalacja przez pip

Z katalogu projektu na Windows, Linux lub macOS uruchom:

```bash
python -m pip install .
```

W razie potrzeby użyj `py -3` na Windows lub `python3` na Linux i macOS zamiast `python`. Pip zainstaluje zależności, zbuduje rozszerzenie `onyx_core` i utworzy polecenie `onyx-keychain` w wybranym środowisku Pythona. Jeśli instalujesz w `venv`, uruchamiaj polecenie po jego aktywowaniu.

Instalacja ze źródeł wymaga CPython 3.11+ oraz aktualnego stabilnego Rusta z `cargo` i systemowym linkerem. Na Windows z typowym toolchainem MSVC potrzebujesz Visual Studio Build Tools z pakietem *Desktop development with C++*. Na Linux zainstaluj narzędzia kompilacyjne swojej dystrybucji, a na macOS Xcode Command Line Tools.

Skrypty `install.ps1` i `install.sh` nadal mogą utworzyć lokalne `venv` i dodać launcher dostępny poza nim. Oba instalują pakiet tą samą komendą pip.

### Użycie

Po instalacji komenda działa z dowolnego katalogu, gdy katalog skryptów wybranego środowiska jest w `PATH`:

```bash
onyx-keychain              # Uruchamia interaktywny interfejs TUI
onyx-keychain gen [dł.]    # Generuje hasło (domyślnie 16 znaków)
onyx-keychain gen 20 -c    # Generuje 20-znakowe hasło i kopiuje je do schowka
onyx-keychain --help       # Wyświetla pomoc
```

Do pracy bezpośrednio na plikach projektu użyj instalacji edytowalnej `python -m pip install -e .`. W tym trybie możesz też uruchomić aplikację przez `python main.py`.

### Testy

Z głównego katalogu projektu (z aktywnym `venv`):

```bash
pytest
```
