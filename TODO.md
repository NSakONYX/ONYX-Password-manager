# ONYX Keychain — TODO

## CLI & Vault (`src/`)
- [x] Dodać opcję dodawania nowego wpisu przez użytkownika w CLI (nazwa usługi, login, hasło własne lub wygenerowane)
- [x] Poprawić wizualia przy pierwszym logowaniu / konfiguracji (czyszczenie ekranu po zakończeniu kroku)
- [x] Dodać wykonanie metody "dead man switch" z ustawień
- [x] Dodać możliwość usunięcia wszystkich wpisów na raz z vault
- [x] Zmiana wizualna ustawień (kolor w zależności od ustawienia itd)
- [x] Wdrożyć wyszukiwanie 
- [x] Zapętlić metode usuwania przedmiotów
- [x] Dodanie trybu dla firm/managera urządzeń (zmiana planów - będzie to osobna aplikacja)
- [x] Dodanie możliwości exportu audytu hasel do excela wraz z mozliwoscia skopiowania hasla danego wpisu w tym samym miejscu
- [x] Doddanie import database


## Rdzeń w Ruście (`onyx_core`)
- [x] Zaimplementować generator haseł w `pass_generator.rs` (CSPRNG, walidacja długości, tryb `easy_to_use`, tasowanie Fisher-Yates)
- [x] Zaimplementować audytor siły haseł w `pass_auditor.rs`
- [x] Wystawić funkcje generatora i audytora przez `PyO3` w `lib.rs` i podpiąć je w `app.py`


## Bezpieczeństwo & UX
- [ ] Dokończyć walidację integracji kopiowania hasła z automatycznym czyszczeniem schowka (`ClipboardManager`)
- [ ] Domknąć spójne formatowanie komunikatów terminalowych