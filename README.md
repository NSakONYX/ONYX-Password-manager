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
├── onyx_core/              # Moduły pisane w języku Rust (kompilowane przez maturin)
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

### Wymagania wstępne
- **Python 3.11+**
- **Rust** (`rustc` oraz `cargo` — instalacja przez [rustup.rs](https://rustup.rs/))
- **Windows dodatkowo:** Visual Studio Build Tools z zaznaczonym pakietem *Desktop development with C++* (wymagane przez kompilator Rusta)

### Szybka instalacja (zalecana)

1. Sklonuj repozytorium i wejdź do katalogu projektu:
   ```bash
   git clone [https://github.com/NSakONYXk/ONYX-Password-manager.git](https://github.com/NSakONYXk/ONYX-Password-manager.git)
   cd ONYX-Password-manager
   ```

2. Uruchom skrypt instalacyjny (bez aktywowania `venv`):

   **Windows (PowerShell):**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

   **Linux / macOS:**
   ```bash
   chmod +x install.sh
   ./install.sh
   ```

Skrypt automatycznie utworzy lokalne `venv`, zainstaluje zależności, skompiluje moduł Rust (`onyx_core`), podepnie paczkę w trybie edytowalnym i wystawi globalną komendę `onyx-keychain` w `~/.local/bin`.

3. **Otwórz nowe okno terminala**, aby załadował się zaktualizowany `PATH` (na Linuksie / macOS upewnij się, że `~/.local/bin` jest w zmiennej `PATH`, np. `export PATH="$HOME/.local/bin:$PATH"` w `~/.bashrc` lub `~/.zshrc`).

<details>
<summary>Instalacja ręczna</summary>

1. Utwórz i aktywuj środowisko wirtualne (`venv`):
   ```bash
   python -m venv venv
   # Linux / macOS:
   source venv/bin/activate
   # Windows:
   venv\Scripts\activate
   ```

2. Zainstaluj zależności Pythona (w tym `maturin`), skompiluj `onyx_core` i zainstaluj paczkę **wewnątrz aktywnego `venv`**:
   ```bash
   python -m pip install -r requirements.txt
   cd onyx_core
   maturin develop --release
   cd ..
   python -m pip install -e .
   ```

3. Wystaw komendę globalnie poza `venv`:
   - **Linux / macOS:**
     ```bash
     mkdir -p ~/.local/bin
     ln -sf "$VIRTUAL_ENV/bin/onyx-keychain" ~/.local/bin/onyx-keychain
     ```
   - **Windows:** utwórz `%USERPROFILE%\.local\bin\onyx-keychain.cmd` z treścią:
     ```bat
     @echo off
     chcp 65001 >nul
     "C:\pelna\sciezka\do\ONYX-Password-manager\venv\Scripts\onyx-keychain.exe" %*
     ```
     i dodaj `%USERPROFILE%\.local\bin` do zmiennej środowiskowej użytkownika `Path`.

</details>

### Użycie

Po instalacji komenda działa z dowolnego katalogu w terminalu (bez aktywowania `venv`):

```bash
onyx-keychain              # Uruchamia interaktywny interfejs TUI
onyx-keychain gen [dł.]    # Generuje hasło (domyślnie 16 znaków)
onyx-keychain gen 20 -c    # Generuje 20-znakowe hasło i kopiuje je do schowka
onyx-keychain --help       # Wyświetla pomoc
```

Alternatywnie, z aktywnym `venv` w katalogu projektu można uruchomić ją przez `python main.py`.

### Testy

Z głównego katalogu projektu (z aktywnym `venv`):

```bash
pytest
```
