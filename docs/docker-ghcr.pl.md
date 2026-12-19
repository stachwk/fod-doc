# Instalacja FOD z obrazów Docker w GHCR

Ten przewodnik uruchamia PostgreSQL i klienta FOD z publicznych obrazów GitHub
Container Registry. Obraz klienta FOD nie zawiera serwera PostgreSQL. Przykłady
oddzielają więc serwer bazy od kontenera FUSE.
Zobacz [zgodność hosta Linux](linux-installation.pl.md) i
[strojenie PostgreSQL 18.7 / 32 KiB](postgresql-tuning.pl.md).

## Obrazy i wersje

Klient FOD **3.5.28** został opublikowany w GHCR 18 grudnia 2026 r. Preflight
obrazu zakończył się powodzeniem na amd64. Klient 3.5.27 przeszedł kontrolowany
restart zamontowanego systemu plików i test trwałości SHA-256. W obrazie 3.5.28 sprawdzono zapis i odczyt przez FUSE na dwóch hostach oraz odrzucanie zapisu w trybie `readonly` (EROFS). Prywatna libpq 18.7,
statyczna libfuse 3.18.3.
Digest manifestu klienta: `sha256:328fafa639fbf23e887722ebce85fc9941ea2910cf969ae46b00fbd6a4c94f59`.

Zalecane dokładne tagi:

```text
ghcr.io/stachwk/fod-client:3.5.28
ghcr.io/stachwk/postgres-18-fod-32k:18.7
```

Obraz klienta 3.5.28 zbudowano ze źródeł FOD 3.5.28, których kontrakt schematu bazy to **44**. Preflight obrazu nie sprawdza zamontowanego wdrożenia. Przed aktualizacją sprawdź wersję klienta, stan schematu i kopię zapasową.

Przykłady Compose używają opublikowanego klienta FOD 3.5.28. Tag `3.5` jest
zmiennym aliasem wskazującym obecnie ten sam manifest; do powtarzalnych
wdrożeń używaj dokładnego tagu wersji lub digestu.

Do powtarzalnych wdrożeń przypnij dokładny tag lub digest.
Tagi serii, np. `fod-client:3.5`, są zmiennymi aliasami; sprawdź wersję przed wdrożeniem.

Od FOD 3.4.659 dostępna jest poprawka hang guarda: sondy `statfs` działają również,
gdy kontener nie widzi hostowego `fusectl`. Nie traktuj samego aliasu serii
ani lokalnej wersji źródeł jako dowodu wersji już uruchomionego kontenera;
sprawdź wersję procesu FOD po starcie.

Dostęp zależy od uprawnień pakietów. Pobierz obrazy:

```bash
docker pull ghcr.io/stachwk/fod-client:3.5.28
docker pull ghcr.io/stachwk/postgres-18-fod-32k:18.7
```

Jeśli pakiet wymaga uwierzytelnienia, zaloguj się do
`ghcr.io` tokenem GitHub z prawem odczytu pakietów. Nie umieszczaj tokenu w
Compose ani w pliku INI.

Obraz PostgreSQL zawiera serwer skompilowany z `BLCKSZ=32KiB`. To rozmiar
strony PostgreSQL, niezależny od bloku FOD. Nie zastępuj go standardowym
`postgres:18`, który używa domyślnego bloku 8 KiB.

Przykłady Compose są demonstracyjne, nie są utwardzonymi szablonami
produkcyjnymi. Zobacz [bezpieczeństwo](security.pl.md). Przed wdrożeniem
sprawdź manifesty i architekturę hosta:

```bash
docker buildx imagetools inspect ghcr.io/stachwk/fod-client:3.5.28
docker buildx imagetools inspect ghcr.io/stachwk/postgres-18-fod-32k:18.7
```

Zapisz zwrócone digesty; dokładny tag nie gwarantuje niezmienności obrazu.
Polecenia muszą zakończyć się sukcesem w Twoim środowisku.

## Libfuse w kontenerze FOD

Używaj klienta `ghcr.io/stachwk/fod-client`; to on dostarcza warstwę FUSE FOD.
Obraz buduje libfuse 3.18.3 z przypiętego archiwum upstream. `fod-rust-fuse`
jest skompilowany z tą wersją, a obraz zawiera też zgodny `fusermount3`.

Host nie musi instalować ani aktualizować `libfuse3`. Nie podmieniaj systemowej
biblioteki hosta, nie montuj jej do kontenera jako volume i nie ustawiaj dla
FOD hostowego `LD_LIBRARY_PATH` ani `PKG_CONFIG_PATH`. Nie należy też
instalować hostowego helpera SUID dla tego wdrożenia. Host dostarcza kernel
FUSE, `/dev/fuse` i obsługę propagacji mountów; helper i biblioteka FOD
pochodzą z obrazu.

Wymagania hosta to 64-bitowy Linux 6.17.0 lub nowszy, rootful Docker Engine z
Compose v2, `/dev/fuse` oraz możliwość przyznania kontenerowi `SYS_ADMIN`.
Przykłady zakładają rootful Docker; wariant rootless nie jest tu opisany.
Mountpoint hosta musi mieć propagację `rshared`. AppArmor jest kontrolowany
przez hosta; jeśli profil Dockera blokuje FUSE, zastosuj własny profil
dopuszczający FUSE albo — jeśli polityka hosta na to pozwala — dodaj
`apparmor=unconfined` do `security_opt` usługi FOD.

## Kompletny host Docker (Ubuntu z systemd)

Poniższy wariant przygotowuje jedną maszynę Linux, która uruchamia FOD i
PostgreSQL z Compose po każdym starcie. Dla innej dystrybucji zainstaluj
Docker Engine z repozytorium dostawcy systemu lub według [oficjalnego
przewodnika Dockera](https://docs.docker.com/engine/install/), a polecenia
systemd dostosuj do jej ścieżek. FOD wymaga jądra Linux 6.17.0 lub nowszego;
wersję Dockera sprawdzisz przez `docker compose version`.

Na Ubuntu zainstaluj Docker Engine z oficjalnego repozytorium zgodnie z
[instrukcją Dockera dla Ubuntu](https://docs.docker.com/engine/install/ubuntu/).
Poniższy zestaw poleceń konfiguruje to repozytorium i instaluje Engine, CLI,
containerd, Buildx oraz Compose v2:

```bash
sudo apt update
sudo apt install ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
```

Instrukcja upstream zawiera też kroki sprawdzające i listę pakietów, które
mogą kolidować ze starszą instalacją. Po instalacji uruchom usługę i sprawdź
wymagane elementy:

```bash
sudo systemctl enable --now docker
uname -r
test -c /dev/fuse && echo '/dev/fuse dostępne'
docker version
docker compose version
```

Uruchamiaj polecenia Docker przez `sudo`, albo dodaj zaufane konto do grupy
`docker` i zaloguj się ponownie. Członkostwo w tej grupie daje uprawnienia
równoważne rootowi.

Skopiuj katalog `examples/docker-single` lub `examples/docker-replicated` na
host, np. do `/opt/fod`. Utwórz katalog danych mounta jako osobny, pusty
punkt montowania i ustaw propagację `rshared`:

```bash
sudo git clone https://github.com/stachwk/fod-doc.git /opt/fod-doc
sudo install -d -o root -g root -m 0755 /opt/fod
sudo cp -a /opt/fod-doc/examples/docker-single/. /opt/fod/
sudo cp /opt/fod/.env.example /opt/fod/.env
sudo cp /opt/fod/fod.ini.example /opt/fod/fod.ini
sudo chown -R root:root /opt/fod
sudo chmod 0600 /opt/fod/.env /opt/fod/fod.ini
sudoedit /opt/fod/.env
sudoedit /opt/fod/fod.ini
sudo install -d -o root -g root -m 0755 /srv/fod/mount-single
sudo mount --bind /srv/fod/mount-single /srv/fod/mount-single
sudo mount --make-rshared /srv/fod/mount-single
findmnt -T /srv/fod/mount-single -o TARGET,PROPAGATION
sudo touch /opt/fod/fod-mount-session.lock
sudo chmod 0666 /opt/fod/fod-mount-session.lock
```

Polecenie `git clone` wymaga, aby `/opt/fod-doc` jeszcze nie istniało. W `.env`
ustaw unikalne, długie wartości `POSTGRES_PASSWORD` i
`FOD_SCHEMA_ADMIN_PASSWORD`; można je wygenerować np. przez
`openssl rand -hex 32`. `fod.ini` powinien wskazywać tę samą bazę i konto co
`POSTGRES_DB` i `POSTGRES_USER` z `.env`. Dla wariantu z repliką skopiuj pliki
z `examples/docker-replicated` zamiast `docker-single` oraz ustaw dodatkowe
`FOD_REPLICATION_USER` i `FOD_REPLICATION_PASSWORD` z tego `.env.example`.

Aby zachować propagację po restarcie, utwórz
`/etc/systemd/system/fod-mount-propagation.service`:

```ini
[Unit]
Description=Przygotowanie propagacji mounta dla FOD
Requires=docker.service
After=docker.service
Before=fod-compose.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStartPre=/usr/bin/install -d -o root -g root -m 0755 /srv/fod/mount-single
ExecStart=/bin/sh -c '/usr/bin/mountpoint -q /srv/fod/mount-single || /usr/bin/mount --bind /srv/fod/mount-single /srv/fod/mount-single'
ExecStart=/usr/bin/mount --make-rshared /srv/fod/mount-single

[Install]
WantedBy=multi-user.target
```

Utwórz plik `/etc/systemd/system/fod-compose.service`, który uruchomi stos po
przygotowaniu hostowego mountpointu:

```ini
[Unit]
Description=FOD Docker Compose
Requires=docker.service fod-mount-propagation.service
After=docker.service fod-mount-propagation.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/fod
ExecStart=/usr/bin/docker compose up --detach
ExecStop=/usr/bin/docker compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
```

Zależność `fod-mount-propagation.service` ustawia kolejność: najpierw Docker,
potem bind mount z `rshared`, a następnie kontenery.

Przed włączeniem `fod-compose.service` wykonaj jednorazową inicjalizację
schematu zgodnie z wariantem poniżej. Dla przykładu single-primary:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now fod-mount-propagation.service
cd /opt/fod
sudo docker compose up -d primary
sudo docker compose --profile init run --rm fod-init && sudo docker compose down
sudo systemctl enable --now fod-compose.service
sudo systemctl status fod-compose.service
```

Polityka restartu Dockera może uruchomić istniejący kontener FOD przed
przygotowaniem propagacji przez systemd. W wariancie zarządzanym przez systemd
użyj lokalnego nadpisania Compose z `services.fod.restart: "no"` (zagnieżdżony
YAML), jawnie nadzoruj odzyskiwanie i przetestuj reboot oraz awarię.
Po utworzeniu jednostek wykonaj `systemctl daemon-reload` przed ich włączeniem.

W wariancie z repliką najpierw uruchom `primary` i `replica1`, a potem
wykonaj `fod-init`, zgodnie z instrukcją wariantu B. Usługa systemd nie
inicjalizuje ani nie usuwa danych FOD. `ExecStop` zatrzymuje kontenery przez
Compose, pozostawiając wolumeny PostgreSQL.

Nie jest potrzebna specjalna konfiguracja `/etc/docker/daemon.json` ani
hostowa instalacja `libfuse3`. Nie włączaj trybu rootless dla tego wdrożenia.
Hostowe jądro, `/dev/fuse`, `SYS_ADMIN`, propagacja mounta i polityka
AppArmor muszą być poprawnie skonfigurowane; biblioteka libfuse3 i
`fusermount3` używane przez FOD znajdują się w obrazie klienta.

## Diagnostyka FUSE w Dockerze

Weryfikacja `fod-container-preflight --runtime` może wypisać ostrzeżenie, że
propagacja w kontenerze ma wartość `shared shared`. Taki komunikat może
wystąpić mimo bind mounta Compose ustawionego jako `rshared`; sprawdź
rzeczywisty mount po stronie hosta przez `findmnt -T /srv/fod/mount-single` i
potwierdź, że wiersz FUSE ma propagację `shared`.

Gdy kontener nie widzi `fusectl`, może pojawić się komunikat:

```text
FOD FUSE hang guard cannot resolve fusectl connection for /mnt/fod;
fusectl abort and waiting diagnostics are unavailable; a timed-out statfs probe will terminate the FUSE frontend
```

W FOD 3.4.659 i nowszych brak widocznego `fusectl` nie wyłącza sond `statfs`.
Jeżeli sonda przekroczy skonfigurowany timeout, `fod-bootstrap` zakończy proces
frontendu i odłączy zawieszony mount. Bez identyfikatora połączenia nie może
jednak wysłać abortu przez `fusectl` ani podać liczby oczekujących żądań. Przy
ustawionej polityce restartu Docker może uruchomić kontener ponownie. Nie
montuj całego hostowego `/sys/fs/fuse/connections` z prawem zapisu, aby
udostępnić kontenerowi dostęp do `fusectl`; taki dostęp obejmowałby również
inne połączenia FUSE hosta. Sam test `fod-container-preflight --runtime` nie
symuluje zawieszonego `statfs` i nie potwierdza działania ścieżki timeoutu.

## Przykładowe pliki

Repozytorium zawiera gotowe przykłady:

- [`examples/docker-single/`](../examples/docker-single/) — jeden PostgreSQL
  primary, bez replik;
- [`examples/docker-replicated/`](../examples/docker-replicated/) — jeden
  primary i jeden fizyczny standby PostgreSQL.

Przykłady używają lokalnego pliku `.env` do sekretów. Skopiuj `.env.example`,
ustaw własne, długie hasła i ogranicz dostęp do pliku:

```bash
cp .env.example .env
chmod 600 .env
```

Plik `.env` i `fod.ini` zawierają sekrety lub dane dostępowe. Nie dodawaj ich
do repozytorium ani kopii publicznych. W przykładach Compose opublikowany port
PostgreSQL jest związany z `127.0.0.1`; nie udostępniaj go na wszystkich
interfejsach bez świadomej konfiguracji firewalla i TLS.

## Wariant A: sam primary

W katalogu `examples/docker-single` przygotuj konfigurację:

```bash
cd examples/docker-single
cp .env.example .env
chmod 600 .env
cp fod.ini.example fod.ini
chmod 600 fod.ini
```

Ustaw hasła w `.env`. W `fod.ini` wpisz tę samą nazwę bazy i użytkownika co w
`.env`; hasło połączenia Compose przekazuje jako `FOD_PG_PASSWORD`.

Przygotuj pusty, stały punkt montowania FOD. Przykład używa `/srv/fod/mount-single`:

```bash
sudo mkdir -p /srv/fod/mount-single
sudo mount --bind /srv/fod/mount-single /srv/fod/mount-single
sudo mount --make-rshared /srv/fod/mount-single
findmnt -T /srv/fod/mount-single -o TARGET,PROPAGATION
```

Katalog musi być pusty; startujący kontener FOD zabezpiecza go jako root-owned
underlay przed utworzeniem mounta. Zmień `FOD_MOUNT_DIR` w `.env`, jeśli
używasz innej ścieżki. Każde wdrożenie z inną bazą musi mieć własny katalog
montowania i odrębny `FOD_FUSE_FSNAME`; nie współdziel jednego punktu montowania
między bazami. Plik blokady sesji pozostaw w katalogu Compose i nie zastępuj go,
gdy działa kontener FOD.

Przykładowy `fod.ini` ustawia `allow_other = false`. Przy rootful Docker mount
wykonuje proces root w kontenerze, więc zwykli użytkownicy hosta nie uzyskają
dostępu. Dla dostępu wielu kont ustaw `allow_other = true` w `[fod]` i
skonfiguruj właścicieli oraz prawa plików; ta opcja pozwala innym użytkownikom
wejść przez mount, ale sama nie nadaje praw do danych.

Uruchom bazę, zainicjalizuj schemat FOD jednorazowym kontenerem i uruchom
mount tylko dla nowej, celowo wybranej bazy. Sprawdzaj kod wyjścia każdego
polecenia; po błędzie inicjalizacji nie uruchamiaj klienta:

```bash
docker compose up -d primary
docker compose --profile init run --rm fod-init && docker compose up -d fod
docker compose ps
```

`fod-init` wykonuje `mkfs.fod init` z rozmiarem bloku FOD `32768` bajtów.
Jest to osobny wymiar niż 32 KiB `BLCKSZ` serwera PostgreSQL. Po starcie
sprawdź log i ścieżkę montowania:

```bash
docker compose logs --tail=100 fod
findmnt -T /srv/fod/mount-single
```

Test zapisu wykonuj tylko na danych testowych po potwierdzeniu tożsamości
właściwego montowania FUSE, nie samego katalogu lub bind mounta. Healthcheck
Compose sprawdza `FSTYPE=fuse` oraz skonfigurowane `FOD_FUSE_FSNAME`, które
identyfikuje wdrożenie korzystające z danej bazy:

```bash
if findmnt -rn -T /srv/fod/mount-single -o TARGET,FSTYPE | grep -Eq '^/srv/fod/mount-single fuse(3|[.].*)?$'; then
  sudo mktemp /srv/fod/mount-single/fod-test.XXXXXXXX
else
  echo 'ERROR: expected FUSE mount not found' >&2
fi
```

## Wariant B: primary i standby PostgreSQL

W katalogu `examples/docker-replicated` przygotuj `.env` i `fod.ini`. Ten
wariant ma osobny punkt `/srv/fod/mount-replicated` i unikalny
`FOD_FUSE_FSNAME`, odrębne od wariantu A. Ma jedną replikę `replica1`;
uruchomienie dodatkowej wymaga osobnego slotu replikacji, wolumenu i usługi
standby.

```bash
cd examples/docker-replicated
cp .env.example .env
chmod 600 .env
cp fod.ini.example fod.ini
chmod 600 fod.ini
sudo install -d -o root -g root -m 0755 /srv/fod/mount-replicated
sudo mount --bind /srv/fod/mount-replicated /srv/fod/mount-replicated
sudo mount --make-rshared /srv/fod/mount-replicated
sudo touch fod-mount-session.lock
sudo chmod 0666 fod-mount-session.lock
findmnt -T /srv/fod/mount-replicated -o TARGET,PROPAGATION
```

Uruchom primary i poczekaj na jego healthcheck. Następnie uruchom standby,
który wykonuje `pg_basebackup` i dołącza do strumieniowej replikacji.
Niepusty katalog danych standby bez PG_VERSION zostanie odrzucony zamiast
usunięty; po przerwanym bootstrapie sprawdź jego stan i przygotuj nowy wolumen:

```bash
docker compose up -d primary
docker compose up -d replica1
docker compose ps
```

Potwierdź stan repliki i rozmiar stron PostgreSQL po obu stronach:

```bash
docker compose exec primary psql -U foduser -d foddbname \
  -c "SELECT application_name, state FROM pg_stat_replication"
docker compose exec primary psql -U foduser -d foddbname \
  -c "SHOW block_size"
docker compose exec replica1 psql -U foduser -d foddbname \
  -c "SELECT pg_is_in_recovery()"
docker compose exec replica1 psql -U foduser -d foddbname \
  -c "SHOW block_size"
```

Oczekuj `state = streaming`, `pg_is_in_recovery() = true` i `block_size =
32768`. Dopiero wtedy zainicjalizuj schemat i uruchom klienta FOD:

```bash
docker compose --profile init run --rm fod-init && docker compose up -d fod
docker compose logs --tail=100 fod
findmnt -T /srv/fod/mount-replicated
```

W `fod.ini.example` konfiguracja FOD wskazuje primary w `primary_hosts` oraz
standby w `replica_hosts`. `pg_endpoint_routing_enabled=true` włącza
rozpoznawanie ról endpointów. `pg_replica_read_routing_enabled=false` pozostaje
wyłączone domyślnie: repliki są standby do odczytu administracyjnego i
odtwarzania po awarii, ale ten przykład nie kieruje do nich odczytów FOD.

FOD nie wybiera ani nie promuje nowego primary. Wariant z repliką nie jest
automatycznym failoverem ani zabezpieczeniem przed awarią hosta, jeśli primary
i standby działają na tym samym komputerze. Failover wymaga zewnętrznego,
przetestowanego mechanizmu promocji i fencing; endpointy FOD muszą nadal
wskazywać jeden logiczny autorytet zapisów.

## FOD na innym hoście niż PostgreSQL

Nazwy `primary` i `replica1` w przykładzie są nazwami DNS wewnątrz jednej
sieci Compose. Nie są rozwiązywane przez klienta FOD uruchomionego na innym
hoście. W takim wdrożeniu w `fod.ini` wpisz osiągalne nazwy DNS lub adresy i
porty opublikowane na hostach bazodanowych, np.:

```ini
[database]
host = pg-primary.example.net
port = 55441
primary_hosts = pg-primary.example.net:55441
replica_hosts = pg-replica1.example.net:55442
```

Ogranicz dostęp do tych portów firewallem do hostów FOD i wymaganych hostów
replikacji. Dla ruchu między hostami skonfiguruj TLS w `[database]` (`sslmode`,
`sslrootcert` i opcjonalnie certyfikat klienta); nie wystawiaj PostgreSQL
publicznie do Internetu. Zwykła sieć bridge Docker Compose nie łączy hostów.

## PostgreSQL na wielu hostach z publicznym instalatorem

Na obu hostach uruchamiaj polecenia z katalogu [fod-install](https://github.com/stachwk/fod-install). Sprawdź w `./fod.install --help` obsługę `master` i `slave`. Bez `--mode` serwer działa samodzielnie. Podstaw własne adresy LAN, konto SSH i katalog domowy. Ogranicz dostęp do portów do zaufanych hostów i skonfiguruj TLS. Na hoście A uruchom primary.

```bash
sudo ./fod.install install pg --mode master --target /opt/fod-pg \
  --publish-port 15432 --bind-address 192.0.2.10 --apply --start
```

Na A przekaż poświadczenia na B do nowego pliku. SSH służy wyłącznie do przesłania pliku. PostgreSQL korzysta bezpośrednio z portów Docker.

```bash
sudo grep -E '^(POSTGRES_DB|POSTGRES_USER|POSTGRES_PASSWORD|FOD_REPLICATION_USER|FOD_REPLICATION_PASSWORD)=' /opt/fod-pg/.env \
  | ssh operator@192.0.2.20 'umask 077; set -C; cat > /home/operator/fod-primary.env'
```

Na B uruchom replikę. Kolejne repliki współdzielą konto replikacji, ale wymagają odrębnych ścieżek target i nazw kontenerów. Na tym samym adresie wybierz różne porty. Replikacja jest asynchroniczna, bez automatycznej promocji.

```bash
sudo ./fod.install install pg --mode slave --target /opt/fod-pg-slave-b \
  --pg-container fod-pg-slave-b --network fod-pg-b \
  --primary-host 192.0.2.10 --primary-port 15432 \
  --replication-env-file /home/operator/fod-primary.env \
  --publish-port 15442 --bind-address 192.0.2.20 --apply --start
```

Na A po potwierdzeniu gotowości serwera zainicjalizuj schemat 44 tylko raz w nowej, pustej bazie. Replika otrzyma schemat przez replikację.

```bash
sudo ./fod.install init pg --target /opt/fod-pg \
  --pg-container fod-pg-primary-1 --network fod-pg-network
```

Na B lokalny kontener dostarcza poświadczenia i narzędzie do sprawdzenia schematu. Oba klienty łączą się z primary na A, bo nawet `readonly` zapisuje stan sesji i dzierżaw otwartych plików. Port repliki `192.0.2.20:15442` obsługuje odczyty SQL. Sam standby nie wystarcza do montowania FOD.

```bash
sudo ./fod.install install client --target /opt/fod-client-rw-b \
  --mode readwrite --pg-container fod-pg-slave-b \
  --pg-host 192.0.2.10 --pg-port 15432 --network fod-pg-b \
  --apply --start

sudo ./fod.install install client --target /opt/fod-client-ro-b \
  --mode readonly --pg-container fod-pg-slave-b \
  --pg-host 192.0.2.10 --pg-port 15432 --network fod-pg-b \
  --apply --start
```

Sprawdź ścieżki przez `sudo ./fod.install status --target /opt/fod-client-rw-b` i analogicznie dla `/opt/fod-client-ro-b`. Po potwierdzeniu obu montowań FUSE zapisz plik testowy przez RW i odczytaj go przez RO. Próba zapisu przez RO powinna zwrócić `EROFS`. Sprawdzono działanie klientów 3.5.28 na dwóch hostach. Pełnej procedury na czystych hostach nie testowano.

## Zatrzymanie i trwałość danych

Zatrzymanie kontenerów zachowuje named volumes PostgreSQL:

```bash
docker compose down
```

Po nieczystym zatrzymaniu kontenera host może nadal pokazywać propagowane
warstwy FUSE. Zarządzany start FOD sprawdza zatrzymany stan kontenera,
konfigurację bazy, dokładny typ/źródło/ścieżkę FUSE i współdzieloną blokadę
cyklu życia przed zwykłym `umount` nieaktywnej warstwy. Blokada sesji frontendu
i startu zapobiega wyścigowi z równoległym uruchomieniem kontenera. Przy
surowym Compose zatrzymaj całe wdrożenie i zweryfikuj dokładną tożsamość sesji
oraz stos mountów przed jakąkolwiek naprawą; jeśli stan jest niejednoznaczny,
pozostaw mounty bez zmian i skontaktuj się z administratorem. Odzyskiwanie
sprawdza identyfikatory rodziców mountów i dokładną tożsamość sesji. Może
usunąć liniowy łańcuch zawierający zweryfikowaną sesję FUSE i warstwy bindu
hosta. Po zwykłym `umount` Linux może zmienić rodziców pozostałych wpisów, ale
ich system plików, urządzenie, źródło, root i grupa propagacji muszą pozostać
zgodne. Nowy wpis, rozgałęzienie lub zmiana tożsamości zatrzymuje odzyskiwanie.
Sprawdź punkt:

Osierocone mounty FOD 3.5.23 i starszych mają ogólne źródło `fod` i nie używają
wspólnej blokady startu. FOD 3.5.25 celowo odmawia ich automatycznego
odmontowania; pozostaw taki mount bez zmian do kontrolowanej migracji przez
administratora. Nowe zarządzane wdrożenia używają ścieżki i źródła przypisanych
do konkretnej bazy.

```bash
findmnt -T /srv/fod/mount-single -o ID,MAJ:MIN,TARGET,SOURCE,FSTYPE,PROPAGATION
```

Nie uruchamiaj ogólnej pętli odmontowującej dla tej ścieżki. Zachowaj hostowy
bind mount i jego propagację `rshared` na potrzeby kolejnego startu.

Bind mount hosta, utworzony wcześniej przez `mount --bind` i
`mount --make-rshared`, jest wymagany do propagacji przy kolejnym uruchomieniu
FOD; pozostaw go na hoście. Zarządzana procedura zatrzymania FOD usuwa
nieaktywne warstwy FUSE i zachowuje ten bind mount. Usuń go osobno tylko wtedy,
gdy świadomie wycofujesz całą hostową konfigurację propagacji i nie działa
żaden kontener FOD.

Nie dodawaj `-v`, chyba że świadomie chcesz usunąć wszystkie dane. `docker
compose down -v` usuwa bazę primary i wszystkie wolumeny replik. Przed
aktualizacją obrazu PostgreSQL lub FOD wykonaj i zweryfikuj kopię zapasową;
aktualizacja schematu FOD jest oddzielną operacją od pobrania obrazu.

## Weryfikacja libfuse w obrazie

Sprawdź wersję statycznie dołączoną do binarki FOD oraz helpera dostępnego w
tym samym obrazie:

```bash
docker run --rm ghcr.io/stachwk/fod-client:3.5.28 /bin/sh -c \
  '/usr/bin/fod-rust-fuse --version; fusermount3 --version'
```

Wynik powinien pokazać `libfuse3: 3.18.3 (static)` i
`fusermount3 version: 3.18.3`. Te polecenia uruchamiają się w kontenerze i nie
odczytują ani nie zmieniają systemowej biblioteki hosta.

Możesz sprawdzić wymagania kontenera przed montowaniem:

```bash
docker run --rm \
  --device /dev/fuse \
  --cap-add SYS_ADMIN \
  --security-opt apparmor=unconfined \
  ghcr.io/stachwk/fod-client:3.5.28 \
  fod-container-preflight --runtime
```

Ta kontrola sprawdza hostowe `/dev/fuse` i uprawnienia kontenera. Nie wymaga
instalacji libfuse na hoście. Jeżeli sprawdzenie przejdzie, a montowanie nadal
jest odrzucane, sprawdź wersję jądra i hostowy profil AppArmor.

## Dalsza diagnostyka

Błędy połączenia, schematu, uprawnień, pojemności i odzyskiwania opisuje
[przewodnik diagnostyczny FOD](troubleshooting.pl.md).
