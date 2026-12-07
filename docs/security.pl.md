# Bezpieczeństwo i hardening FOD

[Strona główna](../README.pl.md) · [English](security.md) · [Monitoring](monitoring.pl.md)

Punkt odniesienia: źródła FOD 3.4.676, schemat 44. Sprawdź zainstalowaną wersję
i zgodność schematu. To zalecenia wdrożeniowe, nie certyfikat bezpieczeństwa.

## 1. Granice zaufania i role bazy

PostgreSQL jest centralnym punktem koordynacji operacji współdzielonych.
Linux i FUSE egzekwują lokalne reguły dostępu. Bezpośredni SQL do danych FOD
może ominąć kontrolę uprawnień i koordynację systemu plików. Traktuj
poświadczenia bazy, hosty montujące oraz ich administratorów jako zaufaną
infrastrukturę. Nie udostępniaj niezaufanym użytkownikom nieograniczonego SQL
ani nie zakładaj, że wspólne montowanie izoluje niezależnych klientów.

Rozdziel administrację klastra, inicjalizację i aktualizację schematu,
konto runtime, replikację, kopie zapasowe i monitoring. Nadawaj tylko
niezbędne uprawnienia; runtime w utwardzonym wdrożeniu nie powinien wymagać
atrybutów superuser, CREATEROLE, CREATEDB, REPLICATION ani BYPASSRLS.
Dokładne uprawnienia do obiektów i wykonywania funkcji wymagają sprawdzenia
dla zainstalowanej wersji; nie podajemy nieprzetestowanego skryptu GRANT.
Zachowaj własność obiektów i semantykę security-definer. Przetestuj wszystkie
wymagane operacje na ograniczonym koncie przed produkcją.

Przykłady Compose są izolowanymi wdrożeniami demonstracyjnymi, a nie
produkcyjnymi szablonami minimalnych uprawnień. Używają POSTGRES_USER oraz
POSTGRES_PASSWORD do inicjalizacji i pracy FOD; początkowy POSTGRES_USER
może być superużytkownikiem. Usługi bazy nadal otrzymują .env, w tym poświadczenia administracyjne,
i stosują lokalne uwierzytelnianie trust. Usługi runtime i init FOD otrzymują
tylko jawnie skonfigurowane zmienne połączenia; init dostaje dodatkowo sekret
administratora schematu w argumencie polecenia.
Rozdziel poświadczenia usług, ogranicz dostęp do lokalnego gniazda i zastąp
trust odpowiednim uwierzytelnianiem po dostosowaniu healthchecków.
Nie odbieraj uprawnień działającej instalacji bez testów.

Sprawdź role i rzeczywistą tożsamość połączenia:

```sql
SELECT current_user, session_user;
SELECT rolname, rolsuper, rolcreatedb, rolcreaterole,
       rolreplication, rolbypassrls
FROM pg_roles WHERE rolcanlogin;
```

## 2. Sieć i TLS

Utrzymuj PostgreSQL w sieci prywatnej; dopuszczaj tylko wymagane hosty
klientów, kopii zapasowych i replikacji. Przykładowe porty są publikowane
na loopback. Porty Dockera wymagają weryfikacji skutecznych reguł zapory
hosta i sieci. Dla połączeń zdalnych skonfiguruj TLS serwera i sprawdzanie
certyfikatów:

```ini
[database]
host = pg-primary.example.net
port = 5432
dbname = foddbname
user = fod_runtime
sslmode = verify-full
sslrootcert = /etc/fod/tls/ca.crt
```

To przykład: najpierw przygotuj rolę runtime i jej uprawnienia, zastąp
nazwę DNS, zamontuj plik CA tylko do odczytu pod ścieżką widoczną dla FOD.
Każdy endpoint musi odpowiadać swojemu certyfikatowi i należeć do właściwego
klastra. Opcjonalne sslcert i sslkey umożliwiają certyfikaty klienta;
zabezpiecz klucz prywatny. require szyfruje połączenie, ale nie zastępuje
jawnej weryfikacji tożsamości verify-full. Sprawdź priorytet INI i środowiska.

Przykładowy fragment pg_hba.conf dla jednego klienta i fizycznego standby
(adresy dokumentacyjne — zastąp rzeczywistymi adresami i rolami):

```text
hostssl foddbname fod_runtime 192.0.2.10/32 scram-sha-256
hostssl replication fod_repl 192.0.2.20/32 scram-sha-256
```

To nie jest kompletny HBA. Zachowaj sprawdzony dostęp administratora i lokalny,
skontroluj kolejność pierwszego dopasowania i usuń nakładające się zbyt
szerokie reguły, w tym połączenia bez TLS dla ograniczanych klientów.
Ustaw password_encryption=scram-sha-256 i przygotuj zgodne weryfikatory haseł.
Przeładuj HBA zgodnie z procedurą i przetestuj dozwolone oraz odrzucane
połączenia, zachowując możliwość odzyskania dostępu administratora.
W rzeczywistym połączeniu sprawdź:

```sql
SELECT ssl, version, cipher FROM pg_stat_ssl
WHERE pid = pg_backend_pid();
```

Samo użycie TLS nie dowodzi sprawdzania nazwy hosta; w izolacji przetestuj
niezgodną nazwę i niezaufane CA.

## 3. Sekrety i kontenery

Ogranicz dostęp do INI, .env, kluczy, kopii i logów do właściwych tożsamości;
stosuj tryb 0600 dla plików sekretów, gdy jest odpowiedni. Nie zapisuj
poświadczeń w git ani w materiałach diagnostycznych. Zmienne środowiskowe
i argumenty poleceń mogą być widoczne w inspekcji kontenerów, procesów
i logach. Przykładowe polecenie init zawiera hasło administratora schematu;
ogranicz dostęp podczas inicjalizacji. Dostosuj przekazywanie sekretów
do rozwiązania przetestowanego z klientem; nie zakładaj automatycznej
obsługi Docker secrets ani zmiennych _FILE. Rotuj poświadczenia według
skoordynowanego planu ponownego łączenia klientów.

Referencyjny rootful Docker używa /dev/fuse, SYS_ADMIN i propagacji rshared.
SYS_ADMIN daje szerokie uprawnienia, a apparmor=unconfined osłabia izolację.
Preferuj dedykowany zaufany host lub VM i węższy, przetestowany profil
AppArmor. Nie udostępniaj trybu privileged, gniazda Docker, zbędnych urządzeń,
katalogu głównego hosta ani zapisywalnego fusectl całego hosta. Ogranicz
zakres bind mountów i montuj konfigurację tylko do odczytu. Członkostwo
w grupie docker odpowiada uprawnieniom root. Sprawdzaj pochodzenie obrazów
i zapisuj dokładne digesty; tag nie dowodzi podpisu ani atestacji.

## 4. Uprawnienia FUSE i bezpieczeństwo wielu hostów

Zachowaj default_permissions=true oraz allow_other=false, chyba że inni
lokalni użytkownicy potrzebują dostępu. Włącz allow_other dopiero po
zaprojektowaniu uprawnień i testach rzeczywistych UID/GID na wszystkich
hostach. Ujednolić należy identyfikatory numeryczne. Zachowaj ochronę
SELinux/AppArmor tam, gdzie jest zgodna; integrację ACL/SELinux włączaj
po sprawdzeniu klienta, opcji montowania i polityki hosta. Referencyjne
polecenie Compose jawnie wyłącza integrację FOD z SELinux i ACL — nie
dowodzi ich egzekwowania. Rozważ nosuid/nodev/noexec według potrzeb
aplikacji i sprawdź efektywne flagi oraz zachowanie; nie przedstawiamy ich
jako potwierdzonych kluczy INI FOD.

Użyj force_read_only dla celowo montowanych zasobów tylko do odczytu,
ale nie traktuj tego jako granicy autoryzacji bazy. Testuj odrzucenie zapisu,
przechodzenia po ścieżkach, rename i dostępu nieuprawnionych użytkowników.
Nie wyłączaj kontroli uprawnień ani własności dla wydajności.

Zachowaj postgres_lease dla współdzielonych blokad POSIX na zapisywalnych mountach. Mounty tylko do odczytu używają lokalnych blokad memory; nie polegaj na nich przy koordynacji zdalnych zapisów. Stosuj jeden
autorytatywny primary; zewnętrzne HA musi odciąć starego primary przed
promocją. Routing endpointów nie jest konsensusem ani fencingiem.
Wygaśnięcie lease nie dowodzi izolacji hosta. Nie usuwaj rekordów własności
w ramach doraźnej naprawy. Wstrzymaj nowe zapisy przy niepewnej własności
i postępuj według przewodnika odzyskiwania.

## 5. Ochrona danych i lista przed produkcją

TLS chroni transport, nie dane na dysku. Stosuj szyfrowanie nośników i
chronione kopie według wymagań, uwzględniając WAL, tablespace, pliki
tymczasowe, swap i kopie; zarządzaj kluczami oddzielnie. Ogranicz SQL
i audytuj zmiany administracyjne bez zapisywania sekretów. Monitoruj
aktualizacje bezpieczeństwa Linuksa, FUSE, PostgreSQL, runtime kontenerów
i zależności FOD; testuj aktualizacje i odtwarzanie przed zmianami produkcyjnymi.

- [ ] Sprawdzone ograniczone uprawnienia runtime i osobne poświadczenia usług.
- [ ] Przetestowane reguły sieciowe, SCRAM i weryfikacja tożsamości TLS.
- [ ] Odrzucany nieuprawniony dostęp do plików i bazy.
- [ ] Sprawdzone urządzenia, capabilities, propagacja i profile kontenera.
- [ ] Zweryfikowana zgodność schematu i dokładna tożsamość obrazu.
- [ ] Przećwiczone odtwarzanie, fencing i rotacja poświadczeń.
- [ ] Wyznaczona odpowiedzialność za monitoring, incydenty i aktualizacje.

Zobacz [konfigurację](configuration.md), [instalację](docker-ghcr.pl.md),
[kopie i odtwarzanie](backup-recovery.pl.md) oraz [monitoring](monitoring.pl.md).
Dokumentacja PostgreSQL: [HBA](https://www.postgresql.org/docs/18/auth-pg-hba-conf.html),
[TLS](https://www.postgresql.org/docs/18/libpq-ssl.html).
