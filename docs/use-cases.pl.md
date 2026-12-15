# Do czego można wykorzystać FOD?

[Strona główna](../README.pl.md) · [English](use-cases.md) · [Instalacja Linux](linux-installation.pl.md) · [Architektura](architecture.pl.md)

Przewodnik dotyczy FOD 3.5.22, schematu 44, wydania z 15 grudnia 2026 r.
Przykłady przedstawiają możliwe zastosowania istniejących mechanizmów FOD,
a nie listę certyfikowanych aplikacji ani gwarancje wydajności. Przed
wdrożeniem sprawdź wymagania systemowe, zgodność aplikacji i warunki licencji.

## Czym FOD różni się od zwykłego dysku?

FOD (Filesystem On DataBaseEngine) pozwala korzystać z PostgreSQL jako
silnika przechowywania plików. Dla aplikacji linuksowej zasób wygląda jak
zamontowany katalog: można odczytywać i zapisywać pliki, tworzyć katalogi
oraz wykonywać obsługiwane operacje na przestrzeni nazw i metadanych.
Aplikacja nie musi samodzielnie implementować zapisu dokumentu w SQL.

Najważniejsza różnica polega na umieszczeniu trwałych danych, metadanych
i centralnej koordynacji operacji w PostgreSQL. Zamiast utrzymywać oddzielne
lokalne kopie pliku na kilku komputerach można udostępnić im jeden logiczny
system plików. Rozdzielenie hostów aplikacyjnych od hosta bazy umożliwia
niezależną administrację tymi warstwami.

```text
Komputer A (Linux) ---- FOD / FUSE ---+
Serwer B   (Linux) ---- FOD / FUSE ---+--> PostgreSQL primary
Serwer C   (Linux) ---- FOD / FUSE ---+          |
                                                +--> standby (opcjonalnie)
                                                +--> kopie zapasowe i WAL
```

Każdy klient musi mieć dostęp do właściwego klastra, ale nie musi mieć
dostępu do fizycznego katalogu danych PostgreSQL. Kopie zapasowe i standby
wymagają niezależnej konfiguracji administratora. PostgreSQL rozstrzyga
konflikty między mountami; lokalne bufory i cache nadal mają wpływ na
widoczność danych przed synchronizacją. Nie oznacza to atomowej transakcji
obejmującej dowolną sekwencję operacji aplikacji na wielu plikach.

## 1. Wspólne pliki na wielu komputerach z Linuksem

**Problem:** kilka komputerów potrzebuje tych samych dokumentów, raportów
lub wyników przetwarzania. Lokalne kopie trzeba ręcznie porównywać i uzgadniać.

**Zastosowanie:** każdy komputer montuje ten sam system plików FOD.
Użytkownicy korzystają ze zwykłych ścieżek i obsługiwanych uprawnień
plikowych, a PostgreSQL koordynuje m.in. konflikty zmian przestrzeni nazw
oraz własność zapisu.

**Przykład:** stacja robocza przygotowuje pliki wejściowe w katalogu
`/mnt/fod/input`, serwer przetwarzający odczytuje je i zapisuje wyniki do
`/mnt/fod/results`, a druga stacja odczytuje gotowe wyniki. Aplikacje powinny
mieć uzgodniony sposób publikowania ukończonych plików.

**Korzyść:** jeden wspólny zasób zamiast niezależnych kopii i skryptów
synchronizujących je między hostami. Zmiana komputera nie wymaga przenoszenia
całej zawartości systemu plików.

Dla zapisywalnych mountów używaj jednego autorytatywnego primary oraz
`lock_backend=postgres_lease`. Zweryfikuj uprawnienia, UID/GID, zachowanie
cache, widoczność po fsync i reakcje aplikacji na konflikty, w tym EBUSY.
Blokady mounta read-only są lokalne. Mount nie jest kopią offline.

## 2. Centralne repozytorium dokumentów, zdjęć i plików aplikacji

**Problem:** dane znajdują się w katalogach różnych usług i komputerów,
co utrudnia określenie odpowiedzialności za ich przechowywanie i odtwarzanie.

**Zastosowanie:** utwórz zarządzany przez PostgreSQL zasób na dokumenty PDF,
skany, zdjęcia, eksporty CSV/JSON, pliki projektowe, wyniki raportów i inne
pliki, dla których ważniejsze jest wspólne zarządzanie niż najniższe
opóźnienie dysku. Można rozdzielić kolekcje katalogami, a dostęp kontrolować
na poziomie obsługiwanych uprawnień Linuksa.

**Przykład:** domowe archiwum dokumentów, zdjęć z kilku urządzeń lub
zakończonych projektów, do którego kilka komputerów ma dostęp przez FOD.
Administrator kontroluje pojemność PostgreSQL oraz organizuje backup i
odtwarzanie w ramach jednej procedury.

FOD nie jest samodzielną galerią zdjęć, systemem obiegu dokumentów,
wyszukiwarką pełnotekstową ani usługą wersjonowania plików. Takie funkcje
może zapewnić osobna aplikacja, po sprawdzeniu jej wymagań. Nie zakładaj
izolacji nieufnych użytkowników mających bezpośredni dostęp SQL do bazy.

## 3. Przechowywanie wyników automatyzacji i przetwarzania danych

**Problem:** zadania uruchamiane przez cron, systemd lub inne narzędzia
automatyzacji na różnych serwerach tworzą raporty i pliki wynikowe w
oddzielnych katalogach.

**Zastosowanie:** wspólne katalogi FOD mogą służyć jako miejsce odbioru
plików wejściowych i przechowywania ukończonych wyników. Narzędzia, które
potrafią pracować na zwykłych ścieżkach Linuksa, mogą korzystać z mounta
bez własnego klienta SQL do obsługi plików.

**Przykład:** zadanie pobiera dane, zapisuje plik tymczasowy, synchronizuje
go zgodnie z wymaganiami trwałości i publikuje pod uzgodnioną nazwą po
ukończeniu. Inny host odczytuje wyłącznie wyniki uznane przez aplikację
za gotowe. Jeżeli nie da się potwierdzić mounta, zadanie nie powinno pisać
do znajdującego się pod nim zwykłego katalogu.

**Korzyść:** oddzielenie miejsca uruchamiania obliczeń od miejsca utrzymywania
wyników. FOD nie dostarcza jednak kolejki zadań, harmonogramu, dedykowanego
protokołu ETL ani gwarancji exactly-once. Aplikacja odpowiada za ponowienia,
oznaczanie ukończenia i spójność między własną bazą a plikami.

## 4. Laboratoria, projekty techniczne i zbiory badawcze

**Problem:** kilka hostów wykonuje eksperymenty, a wejścia, konfiguracje,
logi i rezultaty muszą być dostępne także po zakończeniu pracy danego hosta.

**Zastosowanie:** FOD może stanowić trwały wspólny katalog danych wejściowych
i wyników analiz, benchmarków, symulacji czy przetwarzania multimediów.
Każdy eksperyment może zapisywać wyniki w osobnym katalogu. Zewnętrzne
narzędzia zapisują wersje oprogramowania, parametry i sumy kontrolne obok
wyników. W środowisku testowym można odtwarzać wcześniejszy stan bazy do
odizolowanego klastra.

**Korzyść:** niezależność trwałego zbioru danych od lokalnego dysku
stanowiska obliczeniowego. Pliki można udostępnić innym hostom bez budowania
osobnego interfejsu do przechowywania binariów w PostgreSQL.

Dane tymczasowe o bardzo wysokiej intensywności I/O lepiej najpierw
przetestować na lokalnym SSD. FOD nie gwarantuje wydajności równoważnej
lokalnemu NVMe ani gotowego systemu powtarzalności eksperymentów.

## 5. Katalogowanie rozproszonych plików i wykrywanie duplikatów

**Problem:** zdjęcia, dokumenty i archiwa są rozproszone pomiędzy dyskami,
NAS, udziałami SMB i eksportami z urządzeń. Ręczne rozpoznanie identycznych
plików na podstawie nazw bywa zawodne.

**Zastosowanie:** dołączony do wydanych pakietów `fod-indexer` pozwala
zarejestrować źródła, przeskanować ścieżki, obliczyć skróty zawartości,
grupować duplikaty oraz przygotować plan importu do FOD. Źródła muszą być
dostępne jako lokalne ścieżki — bezpośrednie zdalne crawlery nie są częścią
bieżącego kontraktu. Przykładowo udział SMB trzeba wcześniej zamontować,
a pliki z telefonu lub repozytorium udostępnić przez odpowiedni eksport.

Praktyczny przebieg pracy:

1. Zarejestruj oddzielnie każdy dysk, zamontowany udział lub katalog eksportu.
2. Przeskanuj źródła i oblicz skróty; sprawdź błędy odczytu i zmiany plików.
3. Przejrzyj grupy identycznej zawartości i plan importu w trybie dry-run.
4. Materializuj wybrany zakres dopiero po weryfikacji planu i pojemności.
5. Sprawdź liczbę plików, ścieżki i sumy kontrolne; zachowaj kopie źródłowe.

Import jest zaprojektowany tak, aby nie usuwać, nie przenosić i nie zastępować
plików źródłowych. Duplikaty rozpoznaje się po zawartości, nie po nazwie.
Zwykły zapis przez mount nie oznacza automatycznej globalnej deduplikacji;
możliwe współdzielenie danych zależy od zastosowanego mechanizmu.

**Przykład:** uporządkowanie wielu kopii rodzinnych zdjęć lub archiwów
projektowych bez kasowania oryginalnych dysków. Przed skanem sprawdź
`skip_hidden`, `skip_components`, `skip_prefixes`, `skip_paths` oraz
`allow_extensions`. Nazwy źródłowe muszą spełniać wymagania UTF-8.
Sam katalog indeksu nie jest backupem treści źródeł.

## 6. Integracja katalogu plików z wyszukiwaniem, OCR i AI

Inna aplikacja może potrzebować jednolitego katalogu źródeł, stabilnego
identyfikatora pliku, informacji o ścieżce, rozmiarze i skrócie zawartości,
zamiast samodzielnego skanowania każdego nośnika.

FOD udostępnia przez `fod-indexer` wersjonowane odpowiedzi JSON,
wyszukiwanie po metadanych i odczyt danych z ponowną kontrolą źródła.
Przykładowe polecenia (dla skonfigurowanego katalogu):

```bash
fod-indexer --output json capabilities
fod-indexer --output json file list --limit 100
fod-indexer --output json file search report --extension pdf
```

Konsument powinien sprawdzić wersję API, obsługiwaną paginację i warunki
spójności. Odczyt katalogu może zwrócić aktualny stan, a plik źródłowy może
ulec zmianie lub zniknąć; obsłuż jawne błędy odczytu.

**Korzyść:** wspólny katalog i pochodzenie danych mogą ułatwiać integrację
z oddzielnym narzędziem ekstrakcji tekstu, OCR, klasyfikacji lub analizy AI.
FOD sam nie wykonuje OCR, generowania embeddingów, rozpoznawania zdjęć ani
wyszukiwania semantycznego. Zewnętrzna aplikacja musi realizować te funkcje
oraz własną kontrolę dostępu do zawartości i metadanych.

## 7. Kopie zapasowe, archiwizacja i odzyskiwanie plików

**Problem:** backup danych aplikacyjnych i plików jest prowadzony
oddzielnymi narzędziami, na wielu hostach i w różnych terminach.

**Zastosowanie:** ponieważ trwałe dane FOD są zapisane w PostgreSQL,
administrator może wykorzystać sprawdzone mechanizmy bazy:
backup logiczny, fizyczną kopię klastra i archiwizację WAL z odtwarzaniem
do wybranego punktu czasu (PITR).

**Przykład:** odtworzenie bazy w odizolowanym klastrze po przypadkowej
zmianie zbioru dokumentów. Po weryfikacji odzyskanego systemu plików
administrator może wyeksportować potrzebne dokumenty do bezpiecznej
lokalizacji, bez automatycznego zastępowania bieżącej produkcji.

**Korzyść:** wykorzystanie istniejącej infrastruktury backupu i procedur
DBA również do przechowywanych plików. Trzeba chronić cały wymagany stan
bazy (łącznie z rolami, uprawnieniami i relacjami metadanych), konfigurację
FOD i wymagane źródła zewnętrzne. Kopia bazy obejmuje stan zatwierdzony,
nie dane w brudnych buforach klientów; uzgodnij RPO/RTO, a przy planowanej
kopii aplikacyjnej zatrzymaj zapisy i potwierdź synchronizację.

FOD nie jest automatycznym systemem backupu, nie zapewnia samoczynnie
niezmienności kopii, retencji, szyfrowania ani historii każdego pliku.
Replikacja może powielić także przypadkowe usunięcie danych.
Zobacz [kopie zapasowe i odtwarzanie](backup-recovery.pl.md).

## 8. Duże pliki i kontrolowane wznawianie kopiowania

**Problem:** po awarii procesu kopiującego inne aplikacje mogą zobaczyć
niekompletny plik i uznać go za ukończony.

**Zastosowanie:** specjalny mechanizm kopiowania całych plików zapisuje
postęp w PostgreSQL. Po dopuszczeniu operacji przez bazę konkurencyjny
dostęp do częściowego celu kończy się EBUSY. Nazwa pliku pozostaje widoczna.
Po ustaleniu prawidłowej własności i tożsamości źródła możliwe jest jawne
wznowienie od zatwierdzonego postępu albo kontrolowane porzucenie operacji.

Mechanizm dotyczy dedykowanego narzędzia `fod-copy`, a nie każdego polecenia
`cp` lub callbacku copy_file_range. W 3.5.22 standardowe pakiety DEB/RPM
i obraz klienta nie deklarują instalacji osobnego binarium fod-copy;
sprawdź dostępność zgodnego narzędzia przed planowaniem wdrożenia.
Źródło i cel muszą być na tym samym mouncie, nowy cel nie może istnieć,
a wszystkie aktywne mounty muszą spełniać warunki strict direct I/O.
Konkurencyjne uchwyty celu są niedopuszczalne. Nie każdy błąd przed
dopuszczeniem operacji tworzy stan do wznowienia.

To przydatna opcja dla kontrolowanego kopiowania dużych plików wewnątrz
FOD, nie ogólny mechanizm automatycznego wznawiania transferów sieciowych.
Szczegóły: [kopiowanie całego pliku i odzyskiwanie](architecture.pl.md#kopiowanie-całego-pliku-i-odzyskiwanie).

## 9. Replikacja PostgreSQL i infrastruktura odporna na awarie

**Problem:** awaria serwera przechowującego dane może zatrzymać wiele
aplikacji korzystających z tych samych plików.

**Zastosowanie:** FOD może pracować z jednym writable primary oraz jego
fizycznymi replikami PostgreSQL. Administrator organizuje replikację,
monitoruje replay WAL, przygotowuje procedurę promocji i zapewnia fencing
poprzedniego primary. FOD może w obsługiwanych konfiguracjach wybierać
endpointy według ról i korzystać z wybranych ścieżek odczytu repliki.

**Korzyść:** warstwa plikowa może korzystać z infrastruktury HA bazy
bez budowania oddzielnego systemu synchronizacji fizycznych plików.

Standby może mieć opóźnienie replay, a lokalna bariera odczytu nie gwarantuje
globalnej świeżości. FOD nie jest narzędziem do automatycznej promocji,
konsensusu ani synchronizacji niezależnych primary. Przełączenie roli
nie gwarantuje zachowania otwartych deskryptorów ani ukończenia wszystkich
przerwanych operacji. Po awarii może być konieczny remount i ponowne
otwarcie plików przez aplikację. RPO/RTO zależą od konfiguracji i pomiarów.
Zobacz [architekturę](architecture.pl.md) i [aktualizacje](upgrades.pl.md).

## 10. Utrzymanie i centralne monitorowanie zasobu

W środowisku, w którym administrator już zarządza PostgreSQL, połączenie
warstwy plikowej z bazą umożliwia wspólną obserwację pojemności, WAL,
połączeń, opóźnień replik i zdarzeń oczekiwania. Po stronie FOD trzeba
jednocześnie monitorować mounty, błędy operacji, kolejki, pamięć i opóźnienia.

**Przykład:** administrator obserwuje wzrost opóźnienia fsync i sprawdza,
czy przyczyną jest fizyczny storage, checkpoint, presja transakcji,
cache lub konflikt własności. Zamiast zwiększać wszystkie limity,
porównuje metryki obu warstw.

FOD nie zapewnia automatycznego dostrojenia serwera ani gotowego systemu
alertowania. Zobacz [monitorowanie](monitoring.pl.md) oraz
[strojenie PostgreSQL 18.7 / 32 KiB](postgresql-tuning.pl.md).

## Porównanie z innymi rozwiązaniami

| Rozwiązanie | Kiedy jest naturalnym wyborem | Co wyróżnia FOD |
| --- | --- | --- |
| ext4 / XFS i lokalny SSD | Niskie opóźnienia, praca offline, pliki tymczasowe | Wspólny zasób utrzymywany w bazie zamiast lokalnego dysku |
| NFS / SMB | Tradycyjne udostępnianie plików, także klientom innych systemów | Bezpośrednie zarządzanie trwałym stanem i koordynacją w PostgreSQL; FOD nie jest serwerem NFS/SMB |
| S3 / magazyn obiektowy | Aplikacje korzystające z API obiektów, skala i odpowiednia polityka retencji | Interfejs ścieżek i operacji Linux przez FUSE; nie API S3 |
| Bezpośredni zapis BLOB/bytea w aplikacji | Ścisła integracja własnego modelu SQL i logiki transakcyjnej | Aplikacja może pracować na zamontowanej ścieżce zamiast implementować własny model danych plików |
| rsync / synchronizacja kopii | Oddzielne kopie, transfer przy zmianach, zadania offline | Jeden autorytatywny zasób zamiast uzgadniania niezależnych kopii |

To porównanie architektury, nie ranking wydajności. FOD nie zastępuje
automatycznie istniejących systemów, a jego użyteczność zależy od aplikacji
i kosztów zarządzania bazą.

## Kiedy FOD może nie być właściwym wyborem?

- Praca bez łączności z bazą albo najniższe możliwe opóźnienie lokalnego I/O.
- Obciążenia wymagające pełnej zgodności POSIX, zapisywalnego współdzielonego
  mmap lub innych specyficznych operacji. Strict direct I/O odrzuca mmap
  dla odpowiednich uchwytów. Uruchamianie baz danych, obrazów VM i krytycznych
  aplikacji na FOD wymaga odrębnej kwalifikacji; nie jest ogólnym zaleceniem.
- Publiczna wielodostępna usługa z nieufnymi użytkownikami mającymi
  bezpośredni dostęp SQL. Potrzebny jest osobny model izolacji.
- Bardzo duże archiwa przy najniższym koszcie za TB. Policz pojemność bazy,
  indeksów, WAL, kopii, replik, koszty CPU, sieci i czas odtwarzania.
  `max_fs_size_bytes` nie jest fizycznym limitem zajęcia dysku.
- Wymagania bezprzerwowego HA lub synchronizacji wielu niezależnych primary.
- Zastosowania wymagające gotowego DMS, OCR, wersjonowania, S3, szyfrowania
  end-to-end albo backupu bez dodatkowych narzędzi.

## Bezpieczna pierwsza ocena

Zacznij od jednego primary PostgreSQL, dwóch testowych hostów Linux
(jeśli potrzebujesz współdzielenia) i niekrytycznych danych. Referencją
wydania jest PostgreSQL 18.7 z BLCKSZ=32 KiB; logiczny blok nowego
filesystemu FOD również domyślnie wynosi 32 KiB.

1. Sprawdź zgodność hosta i pakietu w [instrukcji instalacji](linux-installation.pl.md).
2. Przygotuj odrębną bazę i konfigurację, zabezpiecz połączenia i poświadczenia.
3. Upewnij się, że zasób jest faktycznie zamontowany przed zapisem.
4. Sprawdź odczyt, zapis, fsync, rename, uprawnienia i konflikty między
   hostami. Zweryfikuj sumy SHA-256 po prawidłowym remount.
5. Przetestuj zachowanie aplikacji przy utracie połączenia, kopie zapasowe
   i odtwarzanie w izolacji. Zdefiniuj oczekiwane opóźnienia i RPO/RTO.
6. Zmierz wydajność i pojemność przed zmianą ustawień. Korzystaj z
   [konfiguracji](configuration.md), [profili](profiles.pl.md) oraz
   [strojenia PostgreSQL](postgresql-tuning.pl.md).

Dostęp do pakietów zależy od uprawnień repozytorium. Zastosowania komercyjne
wymagają odrębnej pisemnej umowy zgodnie z warunkami licencji FOD opisanymi
w [README](../README.pl.md).
