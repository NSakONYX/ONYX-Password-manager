# ONYX Keychain — TODO

## CLI & Vault (`src/`)
- [x] Dodać opcję dodawania nowego wpisu przez użytkownika w CLI (nazwa usługi, login, hasło własne lub wygenerowane)
- [x] Poprawić wizualia przy pierwszym logowaniu / konfiguracji (czyszczenie ekranu po zakończeniu kroku)
- [x] Dodać wykonanie metody "dead man switch" z ustawień
- [ ] Dodać możliwość usunięcia wszystkich wpisów na raz z vault
- [x] Zmiana wizualna ustawień (kolor w zależności od ustawienia itd)
- [ ] Ujednolicić nazwy metod w `TerminalUI` na `prompt_*` / `show_*` (zamiana `get_input` / `get_password`)
- [ ] Wdrożyć wyszukiwanie / podpowiedzi wpisów (tryb standardowy w pamięci + tryb firmowy pod większą bazę)
- [ ] Poprawić logikę i nazewnictwo metody sprawdzającej pusty skarbiec w `database.py` (`is_vault_empty`)
- [x] Zapętlić metode usuwania przedmiotów
- [ ] Dodanie opcji (on/off), która daje możliwość wymuszenia wpisania hasła głównbego przy krytycznych operacjach


## Rdzeń w Ruście (`onyx_core`)
- [x] Zaimplementować generator haseł w `pass_generator.rs` (CSPRNG, walidacja długości, tryb `easy_to_use`, tasowanie Fisher-Yates)
- [ ] Zaimplementować audytor siły haseł w `pass_auditor.rs`
- [ ] Wystawić funkcje generatora i audytora przez `PyO3` w `lib.rs` i podpiąć je w `app.py`
- [ ] Dopisać testy jednostkowe w Ruście (`cargo test`)

## Bezpieczeństwo & UX
- [ ] Dokończyć walidację integracji kopiowania hasła z automatycznym czyszczeniem schowka (`ClipboardManager`)
- [ ] Domknąć spójne formatowanie komunikatów terminalowych