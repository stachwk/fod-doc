# Diagnostyka i rozwiązywanie problemów FOD

[Strona główna](../README.pl.md) · [English](troubleshooting.md) · [Katalog parametrów](parameters.pl.md)

Dotyczy źródeł FOD **3.4.676**, schematu **44**, stan 7 grudnia 2026 r.
Najpierw sprawdź wersję zainstalowanego klienta i wymagany schemat. Obraz
GHCR może być starszy; zobacz [instrukcję instalacji](docker-ghcr.pl.md).

## 1. Zacznij od niedestrukcyjnej diagnostyki

Ustal dokładny mount, INI, profil, bazę i endpoint. Nie inicjalizuj,
nie aktualizuj schematu, nie czyść bazy, nie usuwaj wolumenów ani lease
w ramach diagnostyki. Jeśli integralność lub własność jest niepewna,
wstrzymaj zapisy aplikacji. Zachowaj logi przed restartem. Poniższe polecenia
używają przykładowych ścieżek i nazw usług Compose; dopasuj je do wdrożenia.
Operacje plikowe wykonuj jako użytkownik, którego dotyczy problem.
Nie publikuj haseł, ciągów połączeń, tokenów, kluczy ani surowych logów.

Instalacja natywna:

```bash
uname -r
id
ls -l /dev/fuse
fod-rust-fuse --version
fusermount3 --version
findmnt -T /mnt/fod -o TARGET,SOURCE,FSTYPE,MAJ:MIN,PROPAGATION
```

Instalacja Docker, z katalogu przykładowego wdrożenia Compose:

```bash
docker compose ps
docker compose images
docker compose logs --tail=100 fod
docker compose logs --tail=100 primary
findmnt -T /srv/fod/mount -o TARGET,SOURCE,FSTYPE,MAJ:MIN,PROPAGATION
```

Istnienie katalogu nie oznacza zamontowania FOD. Potwierdź typ systemu
plików i tożsamość urządzenia FUSE. Nie zapisuj do katalogu pod spodem,
jeśli mount FUSE zniknął.

## 2. Montowanie nie działa lub mount jest niewidoczny

| Objaw | Co sprawdzić |
| --- | --- |
| Brak /dev/fuse | Obsługę FUSE w jądrze i dostępność urządzenia. |
| Operation not permitted przy montowaniu | Dostęp do urządzenia, SYS_ADMIN, politykę bezpieczeństwa hosta i helper. |
| Niepusty katalog montowania | Sprawdź zawartość; wybierz inny pusty katalog. Nie usuwaj plików tylko po to, aby zamontować FOD. |
| Mount tylko wewnątrz kontenera | Propagację montowania hosta i kontenera; przykład wymaga rshared. |
| Niezgodne jądro lub helper | Diagnostykę wersji klienta przy starcie i rzeczywiście używany helper. |

Źródła 3.4.676 wymagają Linuksa 6.17.0 lub nowszego, dołączona libfuse3
to 3.18.3, a minimum startowe wynosi 3.18.2. Docker używa biblioteki i
helpera z obrazu, nie z hosta. Zobacz [wymagania Docker](docker-ghcr.pl.md).
Porównaj mount wewnątrz i na zewnątrz kontenera (ścieżki mogą być różne).
Porównuj tożsamość urządzenia FUSE, nie samą liczbę warstw montowania.

## 3. Błędy połączenia i roli PostgreSQL

Typowe przyczyny: błędny host/port, DNS, firewall, TLS, uwierzytelnianie,
nazwa bazy lub sprzeczne zmienne środowiskowe. Sprawdź
[priorytety konfiguracji](configuration.md#precedence) i [parametry bazy](parameters.pl.md).
Nazwa usługi Compose zwykle nie jest rozwiązywana z innego hosta.
Dla TLS verify-full sprawdź łańcuch certyfikatów i nazwę hosta.

Sprawdź połączenie z tego samego kontekstu sieciowego co FOD. Przykład
dla dostępnego psql, z pytaniem o hasło lub chronionym plikiem poświadczeń:

```bash
psql -X -h pg.example.invalid -p 5432 -U foduser -d foddbname \
  -v ON_ERROR_STOP=1 \
  -c "SELECT current_database(), current_user, pg_is_in_recovery(), current_setting('transaction_read_only'), current_setting('block_size');"
```

Zastąp przykładowy host i dane logowania właściwymi, dopasuj TLS do FOD.
Zapytanie nie zapisuje danych. Zapisywalny primary powinien mieć
recovery=false i transaction_read_only=off; fizyczne standby recovery=true
i transakcje read-only. Przykładowy build PostgreSQL ma strony 32768 bajtów,
niezależne od rozmiaru bloku FOD. Nie zmieniaj roli serwera tylko po to,
aby przejść kontrolę startową. Przy listach endpointów sprawdź rzeczywiste
role i przynależność do tego samego klastra. Nie łącz hosts z listami ról.

## 4. Niezgodny schemat lub przerwana aktualizacja

Użyj zainstalowanego narzędzia administracyjnego z właściwym INI:

```bash
FOD_CONFIG=/etc/fod/fod_config.ini mkfs.fod status
```

Sprawdź kod wyjścia, wersję schematu, minimalną wersję klienta, znacznik
aktualizacji oraz FOD ready. Samo połączenie nie oznacza gotowości.
Źródła 3.4.676 wymagają schematu 44; starsze klienty mogą mieć inne
wymagania. Jeśli status zwraca błąd, najpierw napraw połączenie lub
konfigurację. Przy FOD ready: no rozróżnij pustą nową bazę od istniejącego,
niezgodnego lub częściowo zainicjalizowanego schematu.

Nie uruchamiaj init na istniejącej bazie w celu naprawienia statusu.
Planowana aktualizacja wymaga zweryfikowanej kopii, zgodnego narzędzia,
poświadczeń administratora schematu, zatrzymania wszystkich mountów na
każdym hoście i braku aktywnych sesji. Przerwana aktualizacja utrzymuje
blokadę dopuszczenia do zakończenia obsługiwanej procedury upgrade;
nie zmieniaj znacznika ręcznie. Przed dopuszczeniem klientów sprawdź,
czy standby odtworzyło wymagane zmiany. Zobacz [instalację](docker-ghcr.pl.md).

## 5. Brak uprawnień, read-only lub zajęty zasób

| Błąd | Znaczenie i dalsza diagnostyka |
| --- | --- |
| EACCES / EPERM | UID/GID, właściciel i tryb katalogu, przechodzenie ścieżki, ACL/SELinux, allow_other. |
| EROFS | Rzeczywista rola mounta, force_read_only, tryb zdegradowany i rola PostgreSQL. |
| EBUSY | Konkurencyjny uchwyt, własność, blokada lub niepełne kopiowanie całego pliku. |
| ENOENT | Tożsamość mounta, dokładna ścieżka, równoległy rename/unlink; nazwa mogła przestać istnieć. |
| ENOSPC | Logiczny limit FOD, rezerwacje i fizyczna pojemność PostgreSQL. |
| EIO | Logi połączenia, schematu, zapisu, spójności cache oraz utraty sesji/lease. Nie oznacza sukcesu zapisu. |

Na odpowiadającym mouncie sprawdź uprawnienia jako właściwy użytkownik:

```bash
id
namei -l /mnt/fod
stat -c '%A %a %u:%g %n' /mnt/fod
```

Sprawdź też rzeczywisty katalog nadrzędny ścieżki powodującej błąd.
Jeśli mount nie odpowiada, nie ponawiaj wielokrotnie stat i innych operacji.
Pozostaw default_permissions włączone. Nie stosuj chmod 777 ani roota
w celu zamaskowania problemu. allow_other dopuszcza innych lokalnych
użytkowników zgodnie z polityką hosta i uprawnieniami; nie nadaje prawa
zapisu. Przy EBUSY ustal właściciela i normalnie zamknij jego uchwyty.
Dla niepełnej kopii zobacz
[kopiowanie i odzyskiwanie](architecture.pl.md#kopiowanie-całego-pliku-i-odzyskiwanie).
Nie porzucaj operacji tylko dlatego, że zerwało się połączenie klienta.

## 6. Pojemność i błędy zapisu

Na odpowiadającym mouncie:

```bash
df -h /mnt/fod
df -i /mnt/fod
```

Dla konkretnego pliku porównaj rozmiar logiczny i przydzielone bloki:

```bash
stat -c 'size=%s blocks=%b block-unit=%B' /mnt/fod/example.bin
```

Kanoniczny limit danych FOD jest zapisany w PostgreSQL i egzekwowany
między mountami. Zakresy sparse i współdzielone obiekty oznaczają,
że rozmiar logiczny, przydzielone miejsce i unikalne zapisane dane
nie muszą być równe. Indeksy, WAL, TOAST, martwe krotki i wolne miejsce
systemu plików wpływają na pojemność fizyczną. Zmiana INI klienta
nie migruje limitu. Sprawdź z administratorem nośniki danych i WAL
na hoście bazy. Nie usuwaj plików PostgreSQL, segmentów WAL ani wierszy FOD
w celu odzyskania miejsca. Po ENOSPC lub EIO sprawdź zatwierdzone dane
przed ponowieniem operacji.

## 7. Niska wydajność

Zacznij od [profilu balanced](profiles.pl.md) i izolowanego, reprezentatywnego
obciążenia. Rozdziel odczyt/zapis sekwencyjny i losowy, operacje metadanych
małych plików oraz opóźnienie fsync. Porównaj zimny i rozgrzany cache.
Zapisuj RSS/CPU klienta, połączenia, oczekiwania, WAL i opóźnienia dysku.
Nie wykonuj benchmarku przez zapis do katalogu działającej aplikacji.

```sql
SELECT state, wait_event_type, wait_event, count(*)
FROM pg_stat_activity
WHERE datname = current_database()
GROUP BY state, wait_event_type, wait_event;
```

Uruchom na właściwej bazie z odpowiednimi prawami monitorowania.
Część szczegółów może być niedostępna dla zwykłej roli. Sprawdź negocjowane
rozmiary FUSE w logach startowych, nie tylko INI. Zmieniaj jeden parametr:
cache, prefetch, liczba workerów, limity zadań, transakcji i budżet payload
to oddzielne mechanizmy. Zobacz [katalog parametrów](parameters.pl.md).
Nie wyłączaj synchronous_commit, uprawnień ani kontroli własności
w celu poprawienia benchmarku. Profile są przykładami, nie konfiguracjami
zakwalifikowanymi wydajnościowo.

## 8. Zawieszony mount, awaria bazy lub utrata sesji

Wstrzymaj nowe I/O aplikacji. Zachowaj logi FOD i bazy, sprawdź stan
mounta i usług. Timeout nie dowodzi, że zapis nie został zatwierdzony.
Nie ponawiaj w ciemno operacji nieidempotentnych. FOD może odrzucać
operacje i odłączyć mount po utracie zaufania do sesji lub własności;
hang guard może zakończyć nieodpowiadający frontend. Nie dowodzi to
unieważnienia istniejących deskryptorów lub mapowań pamięci. Restart
kontenera nie gwarantuje odzyskania aplikacji.

Zamknij aplikacje i użyj normalnej procedury zatrzymania usługi.
Jeśli mount jest zajęty, ustal i zatrzymaj korzystające z niego procesy
przed kontrolowanym odmontowaniem. Nie stosuj wymuszonego ani leniwego
odmontowania jako zwykłej procedury. Nie usuwaj bazowego współdzielonego
bind mounta przy działającej usłudze FOD. Zobacz [instrukcję Docker](docker-ghcr.pl.md).

Przed ponownym montowaniem potwierdź autorytatywny primary, zgodność
schematu, zdrowe połączenie i brak konfliktu własności. Zewnętrzny HA
musi odgrodzić stary primary przed promocją. Nie usuwaj ręcznie sesji,
lease ani watermarków. Wygaśnięcie lub brak procesu lokalnego nie dowodzi
odgrodzenia klienta zdalnego. W razie potrzeby uzyskaj dowód fencing
i użyj obsługiwanej procedury administracyjnej. Po odzyskaniu sprawdź
zatwierdzone dane i otwórz uchwyty aplikacji ponownie.

## 9. Dane potrzebne do zgłoszenia problemu

Podaj wersję klienta/obrazu, jądra i helpera, zanonimizowaną konfigurację
i profil, wersję bazy/rozmiar strony/rolę, status schematu, tożsamość
mounta, dokładną operację i errno, logi z czasem oraz minimalną reprodukcję
na danych testowych. Wskaż, czy występuje wiele hostów, strict I/O,
mmap lub replikacja. Usuń wrażliwe ścieżki, użytkowników, adresy i sekrety
zgodnie z potrzebą. Nie dołączaj surowych zrzutów produkcyjnych baz ani
kluczy prywatnych.

Dalej: [profile konfiguracji](profiles.pl.md) · [katalog parametrów](parameters.pl.md).

Planowanie ochrony danych i walidację odtwarzania opisuje [przewodnik backupu](backup-recovery.pl.md).
