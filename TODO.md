# ONYX Keychain — TODO

## CLI & Vault (`src/`)
- [x] Dodać opcję dodawania nowego wpisu przez użytkownika w CLI (nazwa usługi, login, hasło własne lub wygenerowane)
- [x] Poprawić wizualia przy pierwszym logowaniu / konfiguracji (czyszczenie ekranu po zakończeniu kroku)
- [x] Dodać wykonanie metody "dead man switch" z ustawień
- [x] Dodać możliwość usunięcia wszystkich wpisów na raz z vault
- [x] Zmiana wizualna ustawień (kolor w zależności od ustawienia itd)
- [ ] Ujednolicić nazwy metod w `TerminalUI` na `prompt_*` / `show_*` (zamiana `get_input` / `get_password`)
- [x] Wdrożyć wyszukiwanie 
- [ ] Poprawić logikę i nazewnictwo metody sprawdzającej pusty skarbiec w `database.py` (`is_vault_empty`)
- [x] Zapętlić metode usuwania przedmiotów
- [ ] Dodanie opcji (on/off), która daje możliwość wymuszenia wpisania hasła głównego przy krytycznych operacjach
- [ ] Dodanie trybu dla firm/managera urządzeń
- [ ] Dodanie możliwości expportu audytu hasel do excela wraz z mozliwoscia skopiowania hasla danego wpisu w tym samym miejscu
- [ ] Doddanie import database


## Rdzeń w Ruście (`onyx_core`)
- [x] Zaimplementować generator haseł w `pass_generator.rs` (CSPRNG, walidacja długości, tryb `easy_to_use`, tasowanie Fisher-Yates)
- [x] Zaimplementować audytor siły haseł w `pass_auditor.rs`
- [x] Wystawić funkcje generatora i audytora przez `PyO3` w `lib.rs` i podpiąć je w `app.py`
- [ ] Dopisać testy jednostkowe w Ruście (`cargo test`)

## Bezpieczeństwo & UX
- [ ] Dokończyć walidację integracji kopiowania hasła z automatycznym czyszczeniem schowka (`ClipboardManager`)
- [ ] Domknąć spójne formatowanie komunikatów terminalowych