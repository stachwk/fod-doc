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

## Czym jest FOD?

FOD powstał z myślą o sytuacjach, w których chcemy zarządzać plikami
za pomocą infrastruktury bazodanowej, ale aplikacje nadal oczekują
tradycyjnego systemu plików. Łączy te dwa światy: programy pracują
na plikach i katalogach, natomiast PostgreSQL przechowuje ich trwałą
zawartość, metadane oraz stan potrzebny do wspólnej koordynacji operacji.

Przykładowo aplikacja zapisująca raport w zamontowanym katalogu nie
musi samodzielnie implementować zapisu dokumentu do tabeli SQL. Korzysta
ze zwykłych operacji systemu plików Linuksa przez FUSE. Inny komputer
podłączony do tego samego zasobu FOD może korzystać ze wspólnych plików
zgodnie z zasadami uprawnień i spójności.

Baza danych stanowi właściwą warstwę przechowywania, a nie tylko spis
plików znajdujących się na osobnym dysku. Dzięki temu mechanizmy
kopii zapasowych, odtwarzania, replikacji i administracji PostgreSQL
mają zastosowanie również do przechowywanych plików.

FOD jest skierowany do użytkowników Linuksa, programistów, administratorów
oraz zespołów technicznych, które potrzebują centralnego przechowywania
danych bez tworzenia osobnego interfejsu bazodanowego w każdej aplikacji.

## Jak działa FOD?

```text
Stacja robocza Linux      Serwer obliczeniowy       Serwer aplikacji
        |                         |                        |
     FOD/FUSE                  FOD/FUSE                 FOD/FUSE
        |                         |                        |
        +-------------------------+------------------------+
                                  |
                     PostgreSQL primary
                dane plików | metadane | koordynacja
                        /                    \
             opcjonalny standby       backup / archiwum WAL
```

Każdy klient udostępnia zamontowany katalog, np. `/mnt/fod`.
PostgreSQL przechowuje trwały stan i rozstrzyga konflikty między
hostami. FOD może lokalnie buforować zapis i odczyt, ograniczając liczbę
operacji w bazie. Zapis przyjęty do bufora nie musi być jeszcze trwały:
potrzebna jest właściwa synchronizacja i zatwierdzenie transakcji.
Widoczność zmian zależy od konfiguracji cache i zasad spójności.

Serwer PostgreSQL może działać na innej maszynie niż aplikacje.
Administrator może utrzymywać bazę i jej nośniki niezależnie od
komputerów montujących FOD. Replikację, kopie zapasowe i odtwarzanie
konfiguruje się osobno; samo zamontowanie FOD ich nie uruchamia.

## Dlaczego warto przechowywać pliki w PostgreSQL?

- **Jeden autorytatywny zasób.** Wiele komputerów z Linuksem może
  pracować na wspólnym systemie plików, zamiast utrzymywać niezależne
  kopie. Własność zapisu i konflikty operacji są koordynowane centralnie.
- **Znany interfejs aplikacji.** Programy korzystające z obsługiwanych
  operacji plikowych pracują na zwykłych ścieżkach. Nie muszą
  implementować własnego magazynu BLOB ani protokołu obsługi plików w SQL.
- **Ochrona danych z wykorzystaniem infrastruktury bazy.** Zatwierdzony
  stan plików i metadanych może być objęty procedurami backupu
  i odtwarzania PostgreSQL. Osobna odtworzona instancja może posłużyć
  do odzyskania wcześniejszego zbioru, jeśli istnieją odpowiednie kopie i WAL.
- **Oddzielenie obliczeń od przechowywania.** Zadania mogą działać
  na różnych hostach, korzystając ze wspólnych danych wejściowych
  i repozytorium ukończonych wyników.
- **Centralna obserwacja zasobów.** Administrator może analizować
  wydajność systemu plików razem z połączeniami, transakcjami,
  blokadami, WAL, checkpointami i pojemnością bazy.
- **Kontrolowane porządkowanie danych.** Opcjonalny proces indeksowania
  pozwala katalogować istniejące dostępne zbiory, wykrywać identyczną
  zawartość i planować import bez usuwania oryginałów.

Są to korzyści wynikające z architektury, a nie gwarancja, że zapis do
bazy będzie zawsze szybszy, zajmie mniej miejsca lub będzie bardziej
niezawodny niż tradycyjny dysk. Wynik zależy od aplikacji, sieci,
konfiguracji PostgreSQL i procedur utrzymaniowych.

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

## Praktyczne przykłady wykorzystania

### Wspólne archiwum domowe lub projektowe

Użytkownik posiada dokumenty, skany i zdjęcia rozproszone pomiędzy
kilkoma dyskami i komputerami. Opcjonalny fod-indexer może skatalogować
dostępne źródła i rozpoznać identyczną zawartość. Po sprawdzeniu planu
importu można skopiować wybrany zbiór do FOD, zachowując oryginały
w dotychczasowym miejscu.
Nowe archiwum można montować na kilku komputerach z Linuksem.
FOD nie jest sam w sobie galerią zdjęć ani systemem obiegu dokumentów;
takie interfejsy mogą zapewnić osobne aplikacje.

### Repozytorium wyników automatyzacji i obliczeń

Jeden host zbiera dane i zapisuje pliki wejściowe we wspólnym katalogu.
Inny generuje raporty, konwertuje dokumenty lub wykonuje analizy.
Ukończone wyniki publikuje pod uzgodnionymi nazwami, dostępnymi dla
kolejnych komputerów. Intensywne operacje na danych tymczasowych mogą
pozostać na lokalnym SSD. FOD zapewnia wspólne przechowywanie, natomiast
aplikacja zarządza zadaniami, oznaczaniem ukończenia, ponowieniami
i synchronizacją.

### Odzyskanie zbioru po przypadkowej zmianie

Administrator utrzymuje kopie PostgreSQL i archiwum WAL. Po niezamierzonym
usunięciu dokumentów może odtworzyć odpowiedni punkt w czasie w osobnej
bazie. Po sprawdzeniu odzyskanego systemu plików eksportuje potrzebne
dokumenty bez nadpisywania działającego środowiska. Wymaga to sprawdzonej
strategii backupu i zgodnej kompilacji PostgreSQL. FOD nie zapewnia
automatycznej historii wersji plików ani niezmiennych kopii.

### Katalog plików dla innych aplikacji

Narzędzie wyszukujące lub analizujące dokumenty może użyć wersjonowanego
interfejsu JSON fod-indexer do poznania indeksowanych plików, ich
metadanych i zweryfikowanego odczytu źródła. Następnie może samodzielnie
wykonać ekstrakcję tekstu, OCR, klasyfikację lub analizę AI. Funkcje te
należą do zewnętrznej aplikacji, a nie do samego FOD.

Więcej scenariuszy, w tym wdrożenia z replikacją i kontrolowane
wznawianie kopiowania dużych plików, opisuje
[pełny przewodnik zastosowań](docs/use-cases.pl.md).

## Czym FOD różni się od innych sposobów przechowywania danych?

| Rozwiązanie | Główne przeznaczenie | Różnica w przypadku FOD |
| --- | --- | --- |
| Lokalny ext4 / XFS | Szybki dostęp do lokalnego nośnika | Trwały stan i koordynacja znajdują się w PostgreSQL, dostępne dla wielu hostów Linux. |
| NFS / SMB | Tradycyjne udostępnianie plików przez sieć | FOD korzysta z bazy jako silnika przechowywania i FUSE jako interfejsu; nie jest serwerem NFS ani SMB. |
| S3 / magazyn obiektowy | Dostęp do obiektów przez API | FOD udostępnia ścieżki i operacje plikowe Linuksa, a nie API S3. |
| BLOB przechowywany przez aplikację | Zapis danych binarnych z wykorzystaniem SQL | Aplikacja może pracować na zamontowanej ścieżce bez implementowania własnego schematu przechowywania plików. |
| Synchronizacja plików | Utrzymywanie oddzielnych kopii na komputerach | Klienci FOD korzystają z jednego autorytatywnego systemu plików zamiast uzgadniania niezależnych kopii. |

FOD warto rozważyć, gdy centralna administracja bazą, wspólna koordynacja
i odzyskiwanie danych są na tyle ważne, by uzasadnić koszt operacji
bazodanowych i sieciowych. Gdy najważniejsze są małe opóźnienia lokalnego
I/O, dostęp offline lub szczególna semantyka systemu plików, tradycyjny
system plików może być lepszym wyborem.

## Najważniejsze wymagania i sposób wdrożenia

| Element | FOD 3.5.22 |
| --- | --- |
| System klienta | Linux z jądrem 6.17.0 lub nowszym; wydane binaria x86-64 |
| Interfejs systemu plików | FUSE, statyczna libfuse 3.18.3 |
| Zewnętrzny program montujący | fusermount3 >= 3.18.2; zweryfikowano 3.18.3 |
| Referencyjna baza | PostgreSQL 18.7 skompilowany ze stroną 32 KiB |
| Geometria FOD | Nowe systemy plików domyślnie mają blok logiczny 32 KiB; istniejąca geometria pozostaje bez zmian |
| Instalacja | Pakiet DEB/RPM lub obraz klienta Docker |
| Koordynacja | Jeden autorytatywny zapisywalny PostgreSQL primary; opcjonalne fizyczne standby |

Rozmiar strony PostgreSQL i bloku logicznego FOD to niezależne parametry.
Wariant PostgreSQL 32 KiB wymaga odpowiedniej kompilacji i zgodnego
katalogu danych. Docker nie omija wymagań jądra hosta. Pomyślna instalacja
pakietu nie stanowi jeszcze dowodu zgodności montowania.

Szczegóły zgodności dystrybucji oraz instalacji opisuje
[przewodnik Linux](docs/linux-installation.pl.md). Dobór ustawień serwera,
pamięci oraz współbieżności FOD opisuje
[strojenie PostgreSQL 18.7 / 32 KiB](docs/postgresql-tuning.pl.md).

## Ważne ograniczenia

FOD nie jest usługą synchronizacji offline, gotowym urządzeniem NAS,
gwarancją pełnej zgodności POSIX, harmonogramem backupu ani automatycznym
systemem HA. Bezpośredni dostęp SQL do wewnętrznych danych może omijać
uprawnienia plikowe; potrzebna jest zaufana infrastruktura i odpowiednio
ograniczone role bazy. Centralna koordynacja transakcji nie oznacza
atomowości dowolnej operacji aplikacji obejmującej wiele plików.

Przed wyborem FOD do dużych archiwów lub wymagających obciążeń zmierz
rozmiar bazy, WAL, koszty backupu, ruch sieciowy i opóźnienia. Pliki
aktywnych baz danych, obrazy maszyn wirtualnych, zapisywalne współdzielone
mmap i inne specjalistyczne zastosowania wymagają osobnej walidacji.
Nie osłabiaj trwałości ani mechanizmów koordynacji zapisu wyłącznie
w celu uzyskania lepszego wyniku wydajnościowego.

## Zacznij tutaj

| Krok | Przewodnik |
| --- | --- |
| 1. Poznaj działanie | [Architektura](docs/architecture.pl.md) |
| 2. Uruchom pierwszą instancję | **[Instalacja krok po kroku](docs/first-install.pl.md)** · [Wymagania Linux i pakiety natywne](docs/linux-installation.pl.md) · [Docker i GHCR](docs/docker-ghcr.pl.md) |
| 3. Zrozum ustawienia | [Katalog parametrów (PL)](docs/parameters.pl.md) · [Konfiguracja (EN)](docs/configuration.md) |
| 4. Przygotuj INI | [Przykładowy plik INI](examples/fod_config.example.ini) · [Profile konfiguracji](docs/profiles.pl.md) |

Konfigurację bazy i wspólne strojenie opisuje [PostgreSQL 18.7 / 32 KiB](docs/postgresql-tuning.pl.md).

Zobacz [diagnostykę FOD](docs/troubleshooting.pl.md) oraz
[kopie zapasowe i odtwarzanie](docs/backup-recovery.pl.md) · [Monitorowanie](docs/monitoring.pl.md) · [Bezpieczeństwo](docs/security.pl.md) · [Aktualizacja krok po kroku](docs/upgrade-walkthrough.pl.md) · [Aktualizacje i migracje](docs/upgrades.pl.md).

Zacznij od izolowanego wdrożenia z jednym primary i niekrytycznych plików.
Przed użyciem ważnych danych sprawdź zgodność aplikacji, uprawnienia, kopie
zapasowe i odtwarzanie. Standby nie zastępuje kopii zapasowej.

## Wersja i zgodność

Dokumentacja opisuje bieżący kontrakt użytkowy. Wartości domyślne mogą się
zmienić między wydaniami; po aktualizacji sprawdź wersję i przykład INI
dołączone do danego wydania. Aktualne wydanie źródeł to **FOD 3.5.37**
(18 grudnia 2026 r.), schemat **44**. Pakiety natywne pozostają w wersji
**FOD 3.5.22** (15 grudnia 2026 r.). Opublikowano obraz klienta **3.5.28**,
digest
`sha256:328fafa639fbf23e887722ebce85fc9941ea2910cf969ae46b00fbd6a4c94f59`.
Preflight obrazu zakończył się powodzeniem. Klient 3.5.27 przeszedł kontrolowany
restart zamontowanego systemu plików i test trwałości SHA-256; obrazu 3.5.28
nie testowano jeszcze na zamontowanym wdrożeniu. Wcześniejszy zakres
walidacji dokumentacji pozostaje bez zmian poza jawnie zaktualizowanymi ustawieniami. Dokumentacją
główną jest wersja angielska w [README](README.md).

Instalator `fod.install` z wydania 3.5.37 domyślnie wybiera klienta 3.5.28. Opcja `--version 3.5.27` wybiera poprzedni obraz. Tryb próbny pokazuje przypięty digest bez łączenia z GHCR.

Nowa instalacja klienta używa ścieżki `/srv/fod/mounts/fod/<projekt>/<sesja>`. Identyfikator sesji zależy od katalogu instalacji i parametrów połączenia z bazą. Przy nowej instalacji `--mount-dir` wskazuje dokładną, niezajętą ścieżkę.

Dla istniejącej bazy FOD wybierz `./fod.install install client` (lub `install`). Polecenie `./fod.install install pg` pokazuje plan nowego serwera PostgreSQL 18.7 ze stronami 32 KiB. Dodaj `--apply --start`, aby go utworzyć i uruchomić. Domyślnie wymagane są nowy katalog `/opt/fod-pg`, kontener `fod-pg-primary-1` i sieć `fod-pg-network`. Instalator może ponownie użyć pustej lokalnej sieci bridge instalatora PostgreSQL lub oznaczonej dla tej instalacji. Nie podłącza wcześniejszych wolumenów bazy. Dane dostępowe trafiają do `.env`, a dane serwera do `data/`. Przed montowaniem trzeba osobno zainicjalizować schemat FOD.

Polecenie `sudo ./fod.install status` pokazuje stan usług, kontenera i montowania. Jeśli po instalacji w istniejącym katalogu widzisz `PREPARED`, uruchom `sudo ./fod.install install --in-place --apply --start` z opcjami użytymi podczas instalacji.

Polecenie `sudo ./fod.install uninstall --dry-run` wskazuje zarządzanego klienta. Po zatrzymaniu klienta użyj `sudo ./fod.install uninstall --apply`, aby usunąć jego kontener i obie jednostki systemd FOD. Konfiguracja, współdzielone montowanie bind i dane PostgreSQL zostają zachowane.

Opcja `sudo ./fod.install uninstall client --stop --apply` pozwala zatrzymać klienta przez SIGTERM przed usunięciem. Zamiast `client` można użyć `fod`. Polecenie `sudo ./fod.install uninstall pg --apply` usuwa wyłącznie zatrzymany kontener zgodny z obrazem i katalogiem danych z `install pg`. Zachowuje sieć i katalog danych.

## Bieżące możliwości i ograniczenia

FOD **3.5.28** wymaga schematu PostgreSQL **44** i obsługuje kopiowanie całego pliku z kontrolowanym wznowieniem lub porzuceniem. Szczegóły: [architektura](docs/architecture.pl.md#kopiowanie-całego-pliku-i-odzyskiwanie). Zmiany 3.4.667–3.4.676 poprawiają atomowość buforowania i ograniczają zbędne kopie pamięci. Wyniki pomiarów PostgreSQL nie oznaczają zmiany ustawień domyślnych. Od FOD 3.5.21 domyślna liczba wątków FUSE wynosi 8, zakres 2–256; wartość 1 jest odrzucana. Obraz klienta 3.5.28 zawiera statyczną libfuse 3.18.3 i prywatną libpq 18.7.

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
