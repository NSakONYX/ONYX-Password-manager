# Onyx Keychain

![Python](https://img.shields.io/badge/Python-3.11%2B-8A2BE2?style=for-the-badge&logo=python&logoColor=white)
![Rust](https://img.shields.io/badge/Rust-onyx__core-DEA584?style=for-the-badge&logo=rust&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-Lokalna%20Baza-4B0082?style=for-the-badge&logo=sqlite&logoColor=white)
![Cryptography](https://img.shields.io/badge/Kryptografia-Fernet%20%2F%20PBKDF2-6A0DAD?style=for-the-badge)
![Pytest](https://img.shields.io/badge/Testy-Pytest-9370DB?style=for-the-badge&logo=pytest&logoColor=white)

Lekki, w 100% offline'owy menedżer haseł działający w terminalu (komenda CLI: `onyx-vault`), napisany w Pythonie z modułami Rusta i SQLite. Zaprojektowany z naciskiem na czystą architekturę, dobre praktyki kryptograficzne oraz bezpieczne lokalne przechowywanie danych.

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
│   ├── cli.py              # Punkt wejścia CLI (argparse) dla komendy onyx-vault
│   ├── clipboard.py        # Kopiowanie i bezpieczne czyszczenie schowka
│   ├── crypto.py           # Wyprowadzanie kluczy (PBKDF2) i szyfrowanie Fernet
│   ├── database.py         # Warstwa dostępu do bazy SQLite
│   ├── paths.py            # Rozwiązywanie systemowych ścieżek danych (XDG / APPDATA)
│   ├── settings_loop.py    # Ustawienia, backup/restore, eksport i audyt
│   └── ui.py               # Interfejs terminalowy, style ANSI i obsługa wejścia
├── tests/
│   ├── test_crypto.py      # Testy jednostkowe warstwy kryptograficznej
│   └── test_database.py    # Testy jednostkowe operacji na bazie danych
├── main.py                 # Wrapper delegujący do onyx_vault.cli:main
├── pyproject.toml          # Konfiguracja paczki i skryptu CLI (onyx-vault)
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

### Instalacja

1. Sklonuj repozytorium:
   ```bash
   git clone [https://github.com/NSakONYXk/ONYX-Password-manager.git](https://github.com/NSakONYXk/ONYX-Password-manager.git)
   cd ONYX-Password-manager
   ```

2. Utwórz i aktywuj środowisko wirtualne (`venv`):
   ```bash
   python -m venv venv
   # Linux / macOS:
   source venv/bin/activate
   # Windows:
   venv\Scripts\activate
   ```

3. Zainstaluj zależności Pythona (w tym `maturin`):
   ```bash
   pip install -r requirements.txt
   ```

4. Skompiluj rozszerzenie Rust (`onyx_core`):
   ```bash
   cd onyx_core
   maturin develop --release
   cd ..
   ```

5. Zainstaluj aplikację jako paczkę w trybie deweloperskim (rejestruje komendę `onyx-vault`):
   ```bash
   pip install -e .
   ```

6. *(Opcjonalnie — Linux / macOS)* Wystaw komendę globalnie bez konieczności aktywowania `venv`:
   ```bash
   mkdir -p ~/.local/bin
   ln -sf "$VIRTUAL_ENV/bin/onyx-vault" ~/.local/bin/onyx-vault
   ```
   Upewnij się, że `~/.local/bin` znajduje się w zmiennej `PATH` (np. `export PATH="$HOME/.local/bin:$PATH"` w `~/.bashrc`).

### Użycie

Po instalacji komenda działa z dowolnego katalogu w terminalu:

```bash
onyx-vault              # Uruchamia interaktywny interfejs TUI
onyx-vault gen [dł.]    # Generuje hasło (domyślnie 16 znaków)
onyx-vault gen 20 -c    # Generuje 20-znakowe hasło i kopiuje je do schowka
onyx-vault --help       # Wyświetla pomoc
```

Alternatywnie, z aktywnym `venv` w katalogu projektu można uruchomić ją przez `python main.py`.

### Testy

Z aktywnym `venv` w głównym katalogu projektu:

```bash
pytest
```