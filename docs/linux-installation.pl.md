# Instalacja FOD w Linuksie

[Strona główna](../README.pl.md) · [English](linux-installation.md) · [Docker](docker-ghcr.pl.md) · [Strojenie PostgreSQL](postgresql-tuning.pl.md)

Przykłady Dockera używają klienta **3.5.28**. Tabela przedstawia wyniki testów wersji **3.5.22** z 15 grudnia 2026 r. Sama instalacja pakietu nie potwierdza działania montowania.

## Wymagania hosta FUSE

- Linux **6.17.0 lub nowszy**, działające FUSE w jądrze i urządzenie `/dev/fuse`.
  Starsze jądro jest odrzucane przy starcie, także gdy klient działa w Dockerze.
- Wydane artefakty są dla **x86-64 (amd64)**. Nie ma zweryfikowanego pakietu ARM64.
- FOD 3.5.22 zawiera statyczną libfuse 3.18.3. Pakiet natywny wymaga niezależnego
  programu `fusermount3` (minimum 3.18.2; zalecana i sprawdzona wersja 3.18.3).
  Docker zawiera odpowiedni helper. Nie zastępuj systemowej libfuse.
- Natywne binaria wymagają zgodnego ABI glibc i libpq. Nie wymagają kompilatora
  Rust na hoście użytkownika. Zalecany model uruchamiania FOD to root;
  dostęp do plików użytkowników nadal zależy od uprawnień, UID/GID i ustawień FOD.
- Dostęp do autorytatywnego PostgreSQL (dla nowych wdrożeń referencja 18.7/32 KiB,
  schemat FOD 44). Serwer bazy może działać na innym systemie; minimum jądra
  6.17 dotyczy klienta montującego FOD, nie odrębnego serwera PostgreSQL.

## Na jakich dystrybucjach

| Dystrybucja / środowisko | Stan dla 3.5.22 i zalecenie |
| --- | --- |
| Ubuntu 25.10 | DEB zbudowany i sprawdzony przez instalację/usunięcie w tym userspace; montowania FOD testowano z jądrem 6.17. Nie wybieraj do nowej produkcji: koniec wsparcia 9.07.2026. |
| Ubuntu 26.04 LTS | Preferowany kandydat do nowej instalacji: jądro 7.0 spełnia minimum wersji. Natywny DEB i montowanie wymagają jeszcze testu na tym wydaniu. |
| Ubuntu 24.04 LTS | Kandydat z aktualnym wspieranym jądrem HWE >= 6.17 (np. 24.04.5 HWE); GA 6.8 jest za stare. Sprawdź ABI i helper. Brak osobnej walidacji wydania. |
| Rocky Linux 9 / EL9 | RPM sprawdzony na userspace Rocky 9; glibc 2.34. Standardowe jądro 5.14 nie spełnia wymagań FOD. Potrzebne zgodne, utrzymywane nowsze jądro lub inny host FUSE. Standardowy helper 3.10.2 jest za stary. Nie deklarujemy zgodności wszystkich EL9. |
| Debian 12 | Bookworm jest bazą zweryfikowanego obrazu klienta, nie potwierdzeniem natywnej instalacji DEB. Standardowe jądro i glibc 2.36 nie spełniają wymagań wydanego natywnego DEB/FUSE. |
| Debian 13 | Standardowa seria jądra 6.12 jest za stara. Kandydat z nowszym wspieranym jądrem, spełnionymi zależnościami i zgodnym helperem; natywny DEB niezweryfikowany. |
| Fedora, Arch, inne 64-bitowe dystrybucje | Wymagania wersji jądra, ABI i FUSE muszą zostać sprawdzone niezależnie. Brak deklaracji zgodności pakietów lub montowania. |
| Docker na zgodnym Linuksie | Zweryfikowany klient 3.5.22 amd64 (Bookworm, libpq 18.7, libfuse/helper 3.18.3); zapis, fsync, odczyt, odmontowanie i SHA-256 po ponownym montowaniu. Propagacja mounta na hosta wymaga osobnego sprawdzenia. |

Sprawdź aktualny cykl wsparcia i jądro: [Ubuntu kernel lifecycle](https://ubuntu.com/kernel/lifecycle),
[Ubuntu 25.10 EOL](https://lists.ubuntu.com/archives/ubuntu-announce/2026-July/000325.html),
[Rocky Linux](https://docs.rockylinux.org/latest/releases/),
[Debian 13](https://www.debian.org/releases/trixie/release-notes/).
Nowsze jądro to warunek konieczny, ale nie gwarancja negocjacji wszystkich
capability FUSE. Nie obchodź kontroli wersji i nie podmieniaj systemowej glibc.

## Kontrola przed instalacją

```bash
cat /etc/os-release
uname -m
uname -r
getconf GNU_LIBC_VERSION
test -c /dev/fuse && echo FUSE_DEVICE_PRESENT
grep -w fuse /proc/filesystems
command -v fusermount3
fusermount3 --version
```

Jeżeli moduł FUSE nie jest załadowany, administrator może sprawdzić konfigurację
jądra i użyć `sudo modprobe fuse`. Po instalacji sprawdź zależności przez
`ldd "$(command -v fod-rust-fuse)"` (nie może być `not found` ani dynamicznej
libfuse3) oraz `fod-rust-fuse --version`. W przypadku VM lub kontenera
sprawdź rzeczywiste jądro i urządzenie widoczne przez klienta.

## Pakiety natywne

Jeśli masz dostęp do pakietów natywnych, umieść jeden pakiet i `SHA256SUMS` z tego samego wydania w pustym katalogu. Uruchom w nim odpowiedni blok w Bash. Bez dostępu do pakietów skorzystaj z [publicznego instalatora Docker](https://github.com/stachwk/fod-install).

DEB (`libc6 >= 2.39`, libpq5, libgcc-s1, bash, fuse3):

```bash
(
  packages=(fod_*_amd64.deb)
  (( ${#packages[@]} == 1 )) && [[ -f "${packages[0]}" ]] || exit 1
  pkg=${packages[0]}
  awk -v file="$pkg" '$2 == file || $2 == "*" file' SHA256SUMS | sha256sum -c - || exit 1
  dpkg-deb -I "./$pkg" || exit 1
  sudo apt install "./$pkg"
)
```

RPM (EL9, automatycznie wygenerowane zależności ABI glibc/libpq, bash, fuse3):

```bash
(
  packages=(fod-*.el9.x86_64.rpm)
  (( ${#packages[@]} == 1 )) && [[ -f "${packages[0]}" ]] || exit 1
  pkg=${packages[0]}
  awk -v file="$pkg" '$2 == file || $2 == "*" file' SHA256SUMS | sha256sum -c - || exit 1
  rpm -qpR "./$pkg" || exit 1
  sudo dnf install "./$pkg"
)
```

Pakiety instalują `fod-rust-fuse`, `fod-bootstrap`, `fod-change`,
`fod-indexer`, `fod-monitor`, `mkfs.fod`, `mount.fod` i libfod.
Używają dystrybucyjnej libpq (nie prywatnej libpq 18.7 z Dockera).
Pakiety zachowują lokalnie zmienioną konfigurację przy aktualizacji;
sprawdź ewentualny plik dpkg/rpm z nową konfiguracją.

Jeżeli systemowy helper jest za stary, preferuj zgodny pakiet dostawcy
systemu lub instalację zweryfikowanego [upstream libfuse 3.18.3](https://github.com/libfuse/libfuse/releases/tag/fuse-3.18.3)
obok narzędzia systemowego, np. w `/usr/local/libexec/fod/libfuse-3.18.3/`.
Administrator odpowiada za pochodzenie, prawa własności i politykę setuid
helpera; nie kopiuj przypadkowego binarium z innej dystrybucji. Ustaw
`FUSERMOUNT_PATH` oraz `PATH` procesu FOD na zgodny helper i sprawdź wersję.
W usługach ustaw środowisko również w jednostce uruchamiającej, nie tylko
w terminalu. Jeżeli nie da się bezpiecznie zapewnić helpera, wybierz Docker
na zgodnym hoście. Nie włączaj niepotrzebnie `allow_other`.

## Konfiguracja i pierwszy mount

Uzupełnij `/etc/fod/fod_config.ini` zgodnie z [katalogiem parametrów](parameters.pl.md).
Ustaw rzeczywisty endpoint PostgreSQL i zabezpiecz hasła (np. plik root:root
0600). Najpierw sprawdź bazę już zainicjalizowaną dla FOD:

```bash
sudo env FOD_CONFIG=/etc/fod/fod_config.ini mkfs.fod status
```

Do nowej bazy użyj jawnej procedury inicjalizacji z [instrukcji Docker](docker-ghcr.pl.md),
zapisując właściwy rozmiar bloku FOD. Nie inicjalizuj ani nie czyść istniejącej
bazy podczas aktualizacji. Dla gotowej bazy i pustego katalogu montowania:

```bash
sudo mkdir -p /mnt/fod
if ! mountpoint -q /mnt/fod && [ -z "$(sudo find /mnt/fod -mindepth 1 -maxdepth 1 -print -quit)" ]; then
    sudo mount -t fod none /mnt/fod -o ini=/etc/fod/fod_config.ini
fi
findmnt --mountpoint /mnt/fod
# Po zamknieciu plikow:
sudo umount /mnt/fod
```

Przy helperze side-by-side przekaż jego ścieżkę w środowisku procesu root.
Sprawdź negocjowane capability, efektywne opcje montowania, uprawnienia
oraz zapis i SHA-256 po odmontowaniu i ponownym montowaniu na danych testowych.
Przy aktualizacji stosuj [procedurę migracji](upgrades.pl.md).

## Docker

```bash
docker pull ghcr.io/stachwk/fod-client:3.5.28
docker run --rm --entrypoint fod-rust-fuse ghcr.io/stachwk/fod-client:3.5.28 --version
```

Kontener montujący wymaga przekazania `/dev/fuse`, `SYS_ADMIN` i odpowiedniej
polityki LSM (AppArmor/SELinux). Nie używaj pełnego trybu privileged tylko po to,
aby obejść diagnostykę. Dla mounta widocznego na hoście potrzebna jest poprawna
propagacja bind mounta (rshared). Szczegóły: [Docker](docker-ghcr.pl.md) i
[bezpieczeństwo](security.pl.md).
