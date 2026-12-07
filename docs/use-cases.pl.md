# Kiedy warto użyć FOD

[Strona główna](../README.pl.md) · [English](use-cases.md)

Przewodnik dotyczy źródeł FOD 3.4.676 (schemat 44), sprawdzonych 7 grudnia
2026 r. Obrazy mogą być starsze od źródeł; zweryfikowane tagi podaje
[instrukcja instalacji](docker-ghcr.pl.md).

## 1. Wspólne pliki na wielu komputerach z Linuksem

Kilka aplikacji lub komputerów potrzebuje wspólnego zbioru dokumentów albo
generowanych plików bez utrzymywania osobnych kopii. Każdy host montuje FOD
i łączy się z tym samym autorytatywnym systemem plików w PostgreSQL.
Baza koordynuje zmiany przestrzeni nazw i współdzieloną własność.

Dla zapisywalnych mountów zacznij od `lock_backend=postgres_lease`, zachowaj kontrolę uprawnień i
używaj jednego autorytatywnego primary. Sprawdź operacje współbieżne i cache
z docelowymi aplikacjami. Blokady mounta tylko do odczytu są lokalne, nie
koordynują zdalnych zapisów. Mount nie jest kopią offline.

## 2. Centralne przechowywanie dokumentów i plików aplikacji

Zespół utrzymujący PostgreSQL może przechowywać pliki w zarządzanej bazie,
zachowując zwykłe ścieżki Linuksa. FOD zapisuje trwałą zawartość i metadane
w PostgreSQL. Administrator może monitorować pojemność bazy, połączenia
i WAL wraz z wydajnością FOD.

Zacznij od [przykładowego INI](../examples/fod_config.example.ini) i poznaj
`max_fs_size_bytes`, `pool_max_connections` oraz ustawienia buforów zapisu
w [przewodniku konfiguracji](configuration.md). Uwzględnij miejsce na
indeksy, WAL i utrzymanie bazy: limit FOD nie jest limitem fizycznego
zajęcia dysku. Samo FOD nie oznacza systemu obiegu dokumentów, wyszukiwania
pełnotekstowego ani historii wersji plików.

## 3. Kopie zapasowe, archiwizacja i odtwarzanie

Narzędzia backupu i odtwarzania PostgreSQL mogą stanowić część strategii
ochrony plików, ponieważ trwałe dane znajdują się w bazie. Przygotuj spójną
kopię całego wymaganego stanu bazy, bezpiecznie zachowaj konfigurację i
przetestuj odtworzenie w izolacji. Określ wymagane punkty odtwarzania.
Zapis buforowany nie musi być trwały przed zakończeniem wymaganej
synchronizacji i zatwierdzenia.

Pozostaw `synchronous_commit=on`, chyba że świadomie akceptujesz słabszą
trwałość. Replikacja nie chroni sama przed przypadkowym usunięciem lub
uszkodzeniem danych. FOD nie zapewnia automatycznie niezmiennych kopii,
polityki retencji ani historii wersji plików.

## 4. Katalogowanie rozproszonych plików i wykrywanie duplikatów

Opcjonalny `fod-indexer` skanuje ścieżki plikowe, oblicza skróty zawartości,
grupuje duplikaty i przygotowuje plany importu. Źródłem mogą być lokalne
dyski, zamontowane udziały i katalogi eksportu; ścieżka musi być już
dostępna lokalnie. Rodzaj źródła nie oznacza bezpośredniego zdalnego
skanera. Przed materializacją w FOD sprawdź plan dry-run. Import
zaprojektowano tak, aby nie usuwać, nie przenosić i nie zastępować źródeł.

Duplikaty rozpoznawane są po zawartości, a nie nazwie; nie oznacza to
automatycznej deduplikacji każdego zwykłego zapisu. Przed skanowaniem
sprawdź `skip_hidden`, `skip_components`, `skip_prefixes`, `skip_paths`
i `allow_extensions`. Zachowaj osobne kopie źródeł i sprawdź dostępność
indeksera w swoim wydaniu.

## 5. Kopiowanie dużych plików z możliwością odzyskania

Dedykowany `fod-copy` zapisuje trwały postęp w PostgreSQL. Po przyjęciu operacji w bazie konkurencyjny dostęp do częściowego celu
zwraca EBUSY. Źródło i cel muszą być na tym samym mouncie; nowy cel nie może
istnieć. Błąd przed przyjęciem operacji może pozostawić zwykły pusty plik. Wznowienie wymaga zgodnej
tożsamości źródła oraz prawidłowej nowej własności po wygaśnięciu
poprzedniej. Porzucenie jest jawnym, kontrolowanym usunięciem niepełnej kopii.

Wszystkie aktywne mounty systemu plików muszą spełniać warunki strict
direct I/O, a konkurencyjne uchwyty celu nie mogą istnieć. Zwykłe `cp`
i `copy_file_range` nie zapewniają tego samego kontraktu. Zobacz
[architekturę i przykłady odzyskiwania](architecture.pl.md#kopiowanie-całego-pliku-i-odzyskiwanie).

## 6. Replikacja PostgreSQL i kontrolowane odzyskiwanie

FOD może wybierać endpointy według ról i korzystać z wybranych ścieżek
odczytu replik przy jednym zapisywalnym primary i fizycznych standby.
Replikację i promocję administruje się oddzielnie. Standby może mieć
opóźnienie replay, a lokalna bariera odczytu klienta nie jest globalną
gwarancją aktualności.

Używaj wyłącznie endpointów tego samego autorytatywnego klastra. Zewnętrzny
fencing i procedury promocji oraz odzyskiwania muszą zapobiegać istnieniu
niezależnych zapisywalnych primary. Nie zakładaj zachowania starych
deskryptorów po ponownym montowaniu ani automatycznego odzyskania każdej
przerwanej operacji.

## Kiedy inne rozwiązanie może być lepsze

| Wymaganie | Na co zwrócić uwagę |
| --- | --- |
| Najniższe opóźnienia lokalnego lub losowego I/O | Lokalny system plików nie wymaga komunikacji z bazą. |
| Praca offline i synchronizacja | FOD wymaga łączności z bazą dla autorytatywnych operacji. |
| Zapisywalne MAP_SHARED | Strict direct I/O odrzuca mmap dla odpowiednich uchwytów; sprawdź aplikację. |
| Pełna zgodność POSIX | FOD nie deklaruje pełnej zgodności ze wszystkimi operacjami i opcjami jądra. |
| Automatyczne multi-primary lub transparentne HA | Fencing klastra i odzyskiwanie wdrożenia wymagają osobnej weryfikacji. |
| Bardzo duża pojemność przy minimalnym koszcie | Oceń rozmiar bazy, WAL, utrzymanie, czas backupu i koszty sieci. |

## Bezpieczna pierwsza ocena

Użyj izolowanej bazy z jednym primary i plików testowych. Sprawdź odczyt,
zapis, zmianę nazw, uprawnienia, współbieżność, pojemność i odtwarzanie.
Zmierz opóźnienia i przepustowość realistycznego obciążenia przed zmianą
cache, liczby workerów czy trwałości zapisu. Przetestuj odpowiednie
scenariusze awarii przed wdrożeniem współdzielonym lub replikowanym.

Dalej: [instalacja](docker-ghcr.pl.md) · [konfiguracja (EN)](configuration.md).
