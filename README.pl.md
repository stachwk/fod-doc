# FOD — Filesystem On DataBaseEngine

<p align="center">
  <img src="assets/logo.png" alt="FOD — Filesystem On DataBaseEngine" width="420">
</p>

**System plików dla Linuksa, przechowujący dane w PostgreSQL i dostępny przez zwykłe operacje na plikach i katalogach.**

[English](README.md) · [Zastosowania](docs/use-cases.pl.md) · [Instalacja Linux](docs/linux-installation.pl.md) · [Docker](docs/docker-ghcr.pl.md) · [Konfiguracja (EN)](docs/configuration.md)

FOD łączy aplikacje linuksowe z trwałymi danymi i metadanymi plików w
PostgreSQL za pośrednictwem FUSE. Aplikacja korzysta z zamontowanego
katalogu, bez konieczności samodzielnej implementacji zapisu plików w SQL.
PostgreSQL koordynuje wspólne operacje klientów FOD.

## Do czego może przydać się FOD?

| Potrzeba użytkownika | Co zapewnia FOD |
| --- | --- |
| Wspólne pliki na komputerach z Linuksem | Jeden system plików w PostgreSQL; centralna koordynacja konfliktów między hostami. |
| Dokumenty, zdjęcia i archiwa projektów | Trwałe kolekcje pod zwykłymi ścieżkami zamiast rozproszonych kopii. |
| Automatyzacja i przetwarzanie danych | Wspólne wejścia, ukończone raporty, eksporty i wyniki zadań uruchamianych na różnych hostach. |
| Badania i projekty techniczne | Zbiory danych i wyniki eksperymentów niezależne od lokalnego dysku stanowiska. |
| Katalogowanie rozproszonych zbiorów | fod-indexer skanuje dostępne ścieżki, oblicza skróty, wykrywa duplikaty i planuje niedestrukcyjny import. |
| Integracja z wyszukiwaniem, OCR lub AI | Wersjonowany katalog metadanych i weryfikowany odczyt źródeł dla odrębnych aplikacji. |
| Kopie zapasowe i odzyskiwanie | Wykorzystanie backupu i PITR PostgreSQL do zatwierdzonych danych plików oraz metadanych. |
| Kontrolowane kopiowanie dużych plików | Dedykowany mechanizm z trwałym postępem, pod warunkiem spełnienia wymagań i dostępności narzędzia. |
| Replikacja i utrzymanie | Jeden autorytatywny primary z administrowanymi replikami, monitoringiem i procedurą odzyskiwania. |

FOD jest przydatny, gdy centralne zarządzanie i koordynacja przez bazę danych
są ważniejsze od prostoty i małych opóźnień lokalnego dysku. Nie jest
uniwersalnym zamiennikiem lokalnego systemu plików, usługą synchronizacji
offline ani rozwiązaniem zapewniającym automatyczne HA typu multi-primary.

[Przeczytaj obszerny przewodnik zastosowań](docs/use-cases.pl.md): dziesięć scenariuszy, przykładowe przebiegi pracy, porównanie z NFS/SMB, S3 i lokalnym dyskiem oraz ograniczenia. Są to możliwe zastosowania, nie lista certyfikowanych aplikacji.

## Zacznij tutaj

| Krok | Przewodnik |
| --- | --- |
| 1. Poznaj działanie | [Architektura](docs/architecture.pl.md) |
| 2. Uruchom pierwszą instancję | [Wymagania Linux i pakiety natywne](docs/linux-installation.pl.md) · [Docker i GHCR](docs/docker-ghcr.pl.md) |
| 3. Zrozum ustawienia | [Katalog parametrów (PL)](docs/parameters.pl.md) · [Konfiguracja (EN)](docs/configuration.md) |
| 4. Przygotuj INI | [Przykładowy plik INI](examples/fod_config.example.ini) · [Profile konfiguracji](docs/profiles.pl.md) |

Konfigurację bazy i wspólne strojenie opisuje [PostgreSQL 18.7 / 32 KiB](docs/postgresql-tuning.pl.md).

Zobacz [diagnostykę FOD](docs/troubleshooting.pl.md) oraz
[kopie zapasowe i odtwarzanie](docs/backup-recovery.pl.md) · [Monitorowanie](docs/monitoring.pl.md) · [Bezpieczeństwo](docs/security.pl.md) · [Aktualizacje i migracje](docs/upgrades.pl.md).

Zacznij od izolowanego wdrożenia z jednym primary i niekrytycznych plików.
Przed użyciem ważnych danych sprawdź zgodność aplikacji, uprawnienia, kopie
zapasowe i odtwarzanie. Standby nie zastępuje kopii zapasowej.

## Wersja i zgodność

Dokumentacja opisuje bieżący kontrakt użytkowy. Wartości domyślne mogą się
zmienić między wydaniami; po aktualizacji sprawdź wersję i przykład INI
dołączone do danego wydania. Aktualne wydanie **FOD 3.5.22** opublikowano 15 grudnia 2026 r.
Pobrano i zweryfikowano obraz `ghcr.io/stachwk/fod-client:3.5.22`.
Wcześniejszy zakres walidacji dokumentacji pozostaje bez zmian poza
jawnie zaktualizowanymi ustawieniami. Dokumentacją
główną jest wersja angielska w [README](README.md).

## Bieżące możliwości i ograniczenia

FOD **3.5.22** wymaga schematu PostgreSQL **44** i obsługuje kopiowanie całego pliku z kontrolowanym wznowieniem lub porzuceniem. Szczegóły: [architektura](docs/architecture.pl.md#kopiowanie-całego-pliku-i-odzyskiwanie). Zmiany 3.4.667–3.4.676 poprawiają atomowość buforowania i ograniczają zbędne kopie pamięci. Wyniki pomiarów PostgreSQL nie oznaczają zmiany ustawień domyślnych. Od FOD 3.5.21 domyślna liczba wątków FUSE wynosi 8, zakres 2–256; wartość 1 jest odrzucana. Obraz 3.5.22 zawiera statyczną libfuse 3.18.3 i prywatną libpq 18.7.

[Wydanie i pakiety](https://github.com/stachwk/fod/releases/tag/v3.5.22) (wymagany dostęp do repozytorium): DEB amd64 zbudowany i sprawdzony instalacyjnie na Ubuntu 25.10 (glibc >= 2.39), RPM EL9 x86_64 zbudowany i sprawdzony instalacyjnie na Rocky Linux 9, oraz SHA256SUMS. Pakiety natywne wymagają zgodnego zewnętrznego fusermount3 (zweryfikowano 3.18.3) oraz jądra Linux >= 6.17. Ubuntu 25.10 to środowisko budowy/testu, nie zalecane nowe wdrożenie (EOL). Standardowe jądro Rocky 9 jest za stare dla FOD. Digest i wymagania obrazu opisano w [instrukcji Docker](docs/docker-ghcr.pl.md).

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
