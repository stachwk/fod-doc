# Pierwsza instalacja FOD — od zera do sprawdzonego montowania

[Strona główna](../README.pl.md) · [English](first-install.md) · [Szczegóły Docker](docker-ghcr.pl.md) · [Diagnostyka](troubleshooting.pl.md)

**Zakres:** FOD 3.5.22, PostgreSQL 18.7 (obraz 32 KiB), schemat 44. Jest to **instrukcja pierwszego uruchomienia** na pojedynczym hoście Linux x86-64, z jednym PostgreSQL primary i klientem FOD w Docker Compose. Nie służy do aktualizacji istniejącej bazy ani do wdrożenia produkcyjnego.

> **Status weryfikacji:** polecenia opracowano na podstawie opublikowanych plików `examples/docker-single/` i istniejącej instrukcji Docker. Scenariusz przeszedł ręczny test pierwszego uruchomienia na lt7300 (2026-12-17), ale nie na niezależnym czystym hoście. Test restartu wykazał nierozwiązany problem montowania Docker/FUSE; nie jest to certyfikowana instalacja. Nie należy traktować go jako certyfikowanej instalacji.

## 1. Sprawdź wymagania

Potrzebujesz hosta Linux **x86-64**, jądra **6.17.0 lub nowszego**, urządzenia `/dev/fuse`, Docker Engine z Compose v2 oraz uprawnień `sudo`. Docker nie zastępuje wymaganego jądra. Najpierw wykonaj:

```bash
uname -m
uname -r
test -c /dev/fuse && echo 'FUSE_DEVICE_PRESENT'
grep -w fuse /proc/filesystems
sudo docker version
sudo docker compose version
```

**Oczekiwany wynik:** `x86_64`, jądro >= 6.17, `FUSE_DEVICE_PRESENT`, działające polecenia Docker i Compose. Jeżeli któryś warunek nie jest spełniony, **nie przechodź dalej**. Dla Ubuntu instalację Docker Engine opisuje [szczegółowy przewodnik](docker-ghcr.pl.md); nie instaluj przypadkowych binariów FUSE ani nie omijaj kontroli wersji.

## 2. Pobierz oficjalne przykłady

```bash
sudo git clone https://github.com/stachwk/fod-doc.git /opt/fod-doc
sudo install -d -o root -g root -m 0755 /opt/fod
sudo cp -a /opt/fod-doc/examples/docker-single/. /opt/fod/
cd /opt/fod || exit 1
sudo cp .env.example .env
sudo cp fod.ini.example fod.ini
sudo chown root:root .env fod.ini
sudo chmod 0600 .env fod.ini
sudo docker compose config --services
```

**Oczekiwany wynik:** dostępne pliki `/opt/fod/compose.yaml`, `.env` i `fod.ini`. Ostatnie polecenie może zgłosić błąd, dopóki nie ustawisz haseł — w takim przypadku wykonaj krok 3 i ponów kontrolę. Jeśli katalog `/opt/fod-doc` już istnieje, zatrzymaj się i sprawdź, czy nie pracujesz na istniejącej instalacji.

## 3. Skonfiguruj bazę i klienta

Otwórz oba pliki:

```bash
sudoedit /opt/fod/.env
sudoedit /opt/fod/fod.ini
```

W `.env` ustaw **dwa różne, długie losowe hasła** zamiast wartości przykładowych: `POSTGRES_PASSWORD` i `FOD_SCHEMA_ADMIN_PASSWORD`. Losowe wartości można wygenerować osobno poleceniem `openssl rand -hex 32`; nie publikuj ich w zgłoszeniach ani logach. Pozostaw na pierwszy test:

```text
POSTGRES_IMAGE=ghcr.io/stachwk/postgres-18-fod-32k:18.7
FOD_CLIENT_IMAGE=ghcr.io/stachwk/fod-client:3.5.22
POSTGRES_DB=foddbname
POSTGRES_USER=foduser
FOD_MOUNT_DIR=/srv/fod/mount
```

W `fod.ini` pozostaw `[database] host = primary`, `port = 5432`, `dbname = foddbname`, `user = foduser`; w `[fod]` pozostaw `allow_other = false`. Hasło bazy jest przekazywane klientowi przez Compose, nie wpisuj go do `fod.ini`. Upewnij się, że nazwa bazy i użytkownika odpowiadają wartościom w `.env`.

```bash
cd /opt/fod || exit 1
sudo docker compose config --quiet
```

**Oczekiwany wynik:** kod zakończenia 0. Uwaga: poprawna składnia Compose **nie potwierdza**, że hasła przykładowe zostały zastąpione. Sprawdź wartości lokalnie, bez wypisywania sekretów. Nie wklejaj wyniku pełnego `docker compose config` do zgłoszeń — może zawierać sekrety.

## 4. Przygotuj pusty punkt montowania

**Nie wykonuj tego na katalogu zawierającym dane.** Sprawdź przed montowaniem:

```bash
sudo install -d -o root -g root -m 0755 /srv/fod/mount
sudo find /srv/fod/mount -mindepth 1 -maxdepth 1 -print -quit
findmnt --mountpoint /srv/fod/mount
```

Jeżeli `find` wypisze jakikolwiek plik albo katalog jest już punktem montowania, **przerwij i wyjaśnij stan**. **Nie powtarzaj `mount --bind` na już zamontowanym katalogu**: tworzy to dodatkowe warstwy montowania. W przypadku aktywnego FUSE nie używaj `umount` bez uprzedniego zatrzymania klienta i sprawdzenia stanu. Tylko dla nowego, pustego katalogu:

```bash
sudo mount --bind /srv/fod/mount /srv/fod/mount
sudo mount --make-rshared /srv/fod/mount
findmnt -T /srv/fod/mount -o TARGET,PROPAGATION
```

**Oczekiwany wynik:** punkt `/srv/fod/mount` i propagacja `shared`. Ta konfiguracja bind mount jest tymczasowa do restartu; dla trwałego uruchamiania zastosuj jednostki systemd z [przewodnika Docker](docker-ghcr.pl.md#complete-ubuntu-host-setup) (angielska sekcja obejmuje także restart).

## 5. Pobierz obrazy i uruchom PostgreSQL

```bash
cd /opt/fod || exit 1
sudo docker compose pull
sudo docker compose up -d --wait primary
sudo docker compose ps
sudo docker compose exec -T primary psql -X -U foduser -d foddbname -Atqc 'SHOW block_size'
```

**Oczekiwany wynik:** usługa `primary` jest zdrowa, a `SHOW block_size` zwraca **32768**. Jeżeli baza nie jest zdrowa, sprawdź `sudo docker compose logs --tail=100 primary`; nie inicjalizuj FOD, dopóki baza nie działa. Zwróć uwagę, że PostgreSQL 32 KiB i blok logiczny FOD 32 KiB to **dwa niezależne ustawienia**.

## 6. Zainicjalizuj FOD tylko raz

**Ten krok wykonaj wyłącznie na nowej, celowo pustej bazie.** Nie powtarzaj inicjalizacji jako sposobu naprawy istniejącej instalacji.

```bash
cd /opt/fod || exit 1
sudo docker compose --profile init run --rm fod-init
```

**Oczekiwany wynik:** polecenie kończy się kodem 0 i potwierdza inicjalizację schematu FOD. Jeżeli zakończy się błędem, **nie uruchamiaj go w pętli** — sprawdź przyczynę w logach i [diagnostyce](troubleshooting.pl.md).

## 7. Uruchom FOD i sprawdź rzeczywiste montowanie

```bash
cd /opt/fod || exit 1
sudo docker compose up -d --wait fod
sudo docker compose ps
sudo docker compose logs --tail=80 fod
findmnt -T /srv/fod/mount -o TARGET,SOURCE,FSTYPE,PROPAGATION
sudo docker exec fod-client /bin/sh -c 'awk '\''$2 == "/mnt/fod" && $3 ~ /^fuse/ {found=1} END {exit !found}'\'' /proc/mounts'
```

**Oczekiwany wynik:** kontener `fod` jest zdrowy; wewnątrz kontenera `/mnt/fod` jest montowaniem FUSE, a na hoście `/srv/fod/mount` wskazuje rzeczywisty FUSE (nie tylko bazowy bind mount). Jeśli montowanie widać tylko w kontenerze, sprawdź propagację `rshared`; **nie zapisuj danych testowych do katalogu hosta, dopóki nie potwierdzisz montowania**.

## 8. Test zapisu, odczytu i sumy kontrolnej

Poniższy test tworzy mały plik wyłącznie w **potwierdzonym** montowaniu wewnątrz kontenera. Nie wykonuj go, jeżeli krok 7 nie przeszedł.

```bash
sudo docker exec fod-client /bin/sh -c '
  awk '\''$2 == "/mnt/fod" && $3 ~ /^fuse/ {found=1} END {exit !found}'\'' /proc/mounts || exit 1
  printf "FOD first install verification\n" > /mnt/fod/fod-first-install-check.txt || exit 1
  sync
  sha256sum /mnt/fod/fod-first-install-check.txt
  cat /mnt/fod/fod-first-install-check.txt
'
```

**Oczekiwany wynik:** tekst `FOD first install verification` i suma SHA-256 bez błędów. To test podstawowy, **nie** dowód trwałości po ponownym montowaniu ani kompletnej zgodności POSIX. Pełny test odmontowania, ponownego montowania i zgodności sum wykonaj zgodnie z [instrukcją Docker](docker-ghcr.pl.md), na niekrytycznych danych.

## 9. Gdy coś nie działa

| Objaw | Co sprawdzić |
| --- | --- |
| Za stare jądro lub brak `/dev/fuse` | Wymagania hosta w kroku 1; nie omijaj kontroli wersji. |
| `docker compose config` zgłasza błąd | Hasła, składnia `.env`, obecność `fod.ini`. |
| PostgreSQL nie jest healthy | `sudo docker compose logs --tail=100 primary`; połączenie i rozmiar strony. |
| Inicjalizacja się nie powiodła | Log `fod-init`, zgodność schematu i hasła; nie kasuj wolumenu. |
| FOD działa, ale host nie widzi montowania | `rshared`, bind mount, `findmnt`, `/proc/mounts`. |
| Restart FOD: `mkdir /srv/fod/mount: file exists` | Możliwe osierocone FUSE przy `rshared`. Nie powtarzaj restartu i nie odmontowuj aktywnego klienta. Sprawdź `docker inspect`, `findmnt --kernel --mountpoint /srv/fod/mount` i logi; patrz poniżej. |
| `Transport endpoint is not connected` | Rozłączone montowanie FUSE po zakończeniu klienta. Nie zapisuj danych do ścieżki; przed ewentualnym `umount` potwierdź, że klient nie działa. |
| `Permission denied` | `allow_other=false`, UID/GID i prawa dostępu; nie ustawiaj `chmod 777`. |

**Uwaga dotycząca restartu (potwierdzony przypadek lt7300, 2026-12-17):** `docker compose restart fod` nie uruchomił klienta ponownie; Docker zgłosił `mkdir /srv/fod/mount: file exists`, a na hoście pozostał rozłączony FUSE. Po potwierdzeniu zatrzymania klienta pojedyncze kontrolowane `umount /srv/fod/mount` usunęło powiązane wpisy FUSE, a `docker compose start fod` przywróciło montowanie i zgodność SHA-256. To **opis jednego odzyskania**, nie ogólna instrukcja automatycznego odmontowania: przed takim działaniem należy zbadać drzewo montowań i upewnić się, że nie istnieje aktywny klient. Nie stosuj `umount -l`, nie kasuj wolumenów PostgreSQL i nie wykonuj ponownie `mkfs.fod init`.

**Stan:** przyczyna źródłowa restartu pozostaje niepotwierdzona. `rshared` jest potrzebne do propagacji FUSE z kontenera na host; nie zastępuj go `rslave` bez zmiany architektury.

Więcej: [diagnostyka](troubleshooting.pl.md), [bezpieczeństwo](security.pl.md), [kopie zapasowe](backup-recovery.pl.md).

## 10. Co dalej?

Pierwsze uruchomienie jest zakończone, gdy baza jest zdrowa, schemat został zainicjalizowany, FUSE jest widoczny, a testowy zapis i odczyt działają. **Przed danymi produkcyjnymi** sprawdź ponowne montowanie, backup i odtwarzanie, zabezpieczenie haseł, restart hosta i zgodność aplikacji. Nie usuwaj wolumenu PostgreSQL w ramach diagnostyki.

Dalsze instrukcje: [Docker i trwały start](docker-ghcr.pl.md), [parametry](parameters.pl.md), [aktualizacje](upgrades.pl.md).
