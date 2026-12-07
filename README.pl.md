# FOD — dokumentacja użytkownika

FOD (Filesystem On DataBaseEngine) udostępnia system plików przez Linux FUSE,
a jego trwałe metadane i zawartość przechowuje w PostgreSQL. To repozytorium
zawiera publiczną dokumentację użytkową; kod projektu i dokumentacja
inżynierska pozostają w oddzielnym, prywatnym repozytorium.

## Zacznij tutaj

- [Jak działa FOD](docs/architecture.pl.md) — architektura, przepływ danych i
  granice działania systemu.
- [Docker i obrazy GHCR](docs/docker-ghcr.pl.md) — pełna konfiguracja hosta,
  uruchomienie PostgreSQL i klienta FOD, sam primary albo primary ze standby.
- [Konfiguracja](docs/configuration.md) — sekcje INI, priorytet źródeł i opis
  parametrów.
- [Przykładowy plik INI](examples/fod_config.example.ini) — szablon bez
  rzeczywistych haseł.

Dokumentacja opisuje bieżący kontrakt użytkowy. Wartości domyślne mogą się
zmienić między wydaniami; po aktualizacji sprawdź wersję i przykład INI
dołączone do danego wydania. Ten zestaw jest sprawdzony z konfiguracją źródeł
FOD 3.4.670 (2026-12-07). W GHCR zweryfikowanym tagiem dokładnego obrazu
klienta pozostaje 3.4.659; obraz może być starszy od źródeł. Dokumentacją
główną jest wersja angielska w [README](README.md).

## Zakres repozytorium

Znajdują się tu opisy architektury, konfiguracji i użycia. Nie publikujemy tu
źródeł, dzienników testów, nazw prywatnych hostów ani wewnętrznych planów i
audytów.

FOD jest udostępniany na warunkach BSL 1.1. Użycie niekomercyjne jest
dozwolone; użycie komercyjne wymaga osobnej pisemnej umowy z posiadaczem praw.
Ta dokumentacja nie przyznaje dodatkowych praw do kodu. Kod i pełny tekst
licencji nie znajdują się w tym publicznym repozytorium.

## Aktualizacja dokumentacji

Publiczne strony utrzymujemy równolegle ze zmianami konfiguracji i zachowania
FOD. Przy zmianie ustawień aktualizujemy opis, przykład INI i tabelę
parametrów w tym samym cyklu. Parametry bez odpowiednika w publicznym
kontrakcie — np. przełączniki testowe i diagnostyczne — nie trafiają do
przykładowego pliku.
