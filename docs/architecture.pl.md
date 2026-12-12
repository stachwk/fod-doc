# Jak działa FOD

[Strona główna](../README.pl.md) · [English](architecture.md)

Dotyczy źródeł FOD 3.5.12, schemat 44 (2026-12-12).

## W skrócie

FOD udostępnia katalogi i pliki jako system plików montowany w Linuksie.
Aplikacje korzystają ze zwykłych operacji systemu plików, a Linux przekazuje
żądania do procesu FOD przez FUSE. FOD zapisuje trwały stan w PostgreSQL.

```text
aplikacja
   ↓ operacje plikowe
Linux VFS i FUSE
   ↓ żądania systemu plików
proces FOD
   ↓ transakcje i zapytania
PostgreSQL
```

## Główne elementy

- **Linux VFS i FUSE** — udostępniają zamontowany system plików aplikacjom i
  przekazują operacje do procesu FOD.
- **Proces FOD** — obsługuje operacje na plikach, katalogach, atrybutach,
  blokadach oraz odczycie i zapisie danych.
- **PostgreSQL** — przechowuje metadane i zawartość plików, a także stan
  potrzebny do koordynacji operacji między mountami.
- **Narzędzia pomocnicze** — inicjalizują bazę i system plików, pokazują
  konfigurację i stan, monitorują wdrożenie oraz opcjonalnie katalogują
  zewnętrzne źródła plików.

## Zapis i odczyt

Zapis przechodzi przez FUSE do FOD, a następnie do PostgreSQL. FOD może
buforować dane i grupować bloki, aby ograniczyć liczbę operacji bazodanowych.
Parametry buforowania, ich domyślne wartości i znaczenie wartości `0` opisuje
[przewodnik konfiguracji](configuration.md#buffering-and-cache-settings).

Odczyt również przechodzi przez FOD i PostgreSQL. W zależności od konfiguracji
Linux, FUSE i FOD mogą buforować dane lub metadane. Ustawienia `fopen_direct_io`,
FUSE writeback cache, read-ahead i cache TTL sterują różnymi warstwami; nie są
one wzajemnymi zamiennikami.

### Trwałość i widoczność

Udany write może potwierdzić przyjęcie danych do bufora, niekoniecznie
trwały commit PostgreSQL. Aplikacje wymagające trwałości muszą sprawdzać
błędy synchronizacji. Zachowaj synchronous_commit=on i PostgreSQL fsync=on
dla zwykłej lokalnej odporności na awarię; trwałość zdalna zależy także
od konfiguracji replikacji. Close, udany write i backup to różne gwarancje.

W tej wersji fsync pliku na zapisywalnym mouncie opróżnia brudny stan,
sprawdza autorytatywną generację zawartości i czeka na potwierdzenia
unieważnienia cache jądra. Oczekiwanie na potwierdzenia ma limit 30 sekund
(nie jest to limit całkowitego czasu fsync); timeout zwraca EIO, nawet jeśli
dane zostały już zapisane. Fsync pliku na mouncie tylko do odczytu zwraca
EROFS. Wygasłe sesje cache mogą blokować tę barierę do poprawnego
odmontowania lub jawnego odzyskania po zewnętrznym fencing. Nie usuwaj
rekordów koordynacji w celu ominięcia bariery. Zobacz
[diagnostykę](troubleshooting.pl.md).

### Współdzielenie danych i deduplikacja

Nazwy i metadane plików są odrębne od obiektów zawartości. Wspierane
operacje mogą współdzielić zawartość między wieloma referencjami plików.
Nie gwarantuje to deduplikacji każdego zwykłego zapisu ani identycznej
semantyki hardlinków i plików współdzielących dane. Opcjonalny indekser
rozpoznaje duplikaty zawartości; deduplikacja kopiowania jest konfigurowana
oddzielnie. Mierz rzeczywiste zajęcie bazy, WAL i koszt utrzymania zamiast
zakładać stały współczynnik deduplikacji.

## Wiele hostów

Kilka mountów może korzystać z tego samego systemu plików. PostgreSQL jest
wspólnym autorytetem dla zmian przestrzeni nazw, stanu blokad i innych decyzji,
których wynik musi być spójny między hostami. Pamięć procesu i lokalne cache
mogą przyspieszać pracę pojedynczego mounta, ale nie powinny rozstrzygać
konfliktów widocznych na innym hoście.

Wdrożenie wymaga jednej logicznej kolejności zapisów w PostgreSQL. Można używać
primary i standby, jeśli failover zachowuje jednego autorytatywnego primary.
Niezależne, równoległe primary z późniejszym uzgadnianiem konfliktów nie jest
odpowiednim modelem dla tego systemu plików.

### Własność, blokady i cache

PostgreSQL koordynuje własność zapisu pliku i nazwy docelowej przez lease
oraz tokeny fencing, a także śledzi otwarte uchwyty dla odroczonego usuwania
plików po unlink. To mechanizmy odrębne od blokad POSIX aplikacji.
Używaj postgres_lease dla współdzielonych zapisywalnych mountów; blokady
memory są lokalne, a mount tylko do odczytu używa backendu memory nawet
przy konfiguracji postgres_lease. Nie polegaj na blokadach mounta tylko
do odczytu przy koordynacji zdalnych zapisów.

Zmiana przestrzeni nazw aktualizuje generację w bazie w tej samej
transakcji. Unieważnianie cache i potwierdzenia koordynują uczestniczących
klientów; mount może zostać odłączony po utracie wiarygodnej koordynacji.
Efektywne TTL wpisów katalogowych i negatywnych wpisów wynoszą zero.
Ścisły odczyt międzyhostowy dodatkowo omija cache jądra i FOD na odpowiednich
ścieżkach. Nie oznacza to natychmiastowej widoczności niezatwierdzonych
buforów, pełnej zgodności POSIX ani automatycznego HA.

## Rozmiary, których nie należy mylić

- **Blok FOD** — jednostka zapisu danych w formacie systemu plików. Domyślna
  wartość dla nowo inicjalizowanych systemów plików to 32 KiB. Każdy istniejący
  system zachowuje rozmiar zapisany przy inicjalizacji.
- **Blok PostgreSQL** — rozmiar strony serwera PostgreSQL. Jest właściwością
  konkretnego builda serwera, niezależną od rozmiaru bloku FOD.
- **Maksymalny zapis FUSE** — limit rozmiaru pojedynczego żądania jądra; nie
  zmienia formatu danych FOD.
- **Bufor zapisu FOD** — liczba bloków grupowanych w operacji zapisu do
  PostgreSQL; jego rozmiar w bajtach zależy od bloku danego systemu plików.

## Kopiowanie całego pliku i odzyskiwanie

Źródła FOD **3.4.676** zawierają mechanizm kopiowania całego pliku przez narzędzie `fod-copy`, koordynowany w PostgreSQL (schemat **44**). Nie jest to zwykłe `copy_file_range`: w bazie przechowywany jest stan kopiowania, postęp i jego zakończenie, wspólne dla wielu mountów.

```bash
fod-copy /mnt/fod/source.bin /mnt/fod/destination.bin
fod-copy --resume /mnt/fod/source.bin /mnt/fod/destination.bin
# Porzuc niepelna kopie dopiero po ustaniu poprzedniego wlasciciela:
fod-copy --abandon /mnt/fod/source.bin /mnt/fod/destination.bin
```

Źródło i cel muszą znajdować się na tym samym mouncie FOD. Nowe kopiowanie
wymaga nieistniejącego celu: narzędzie tworzy pusty plik z wyłącznością
przed rozpoczęciem koordynowanej operacji w bazie. Błąd przed przyjęciem
operacji może więc pozostawić zwykły pusty plik; nie każde nieudane
wywołanie można wznowić. Sprawdź stan przed ponowieniem i nie usuwaj
automatycznie celu aktywnego kopiowania. Porzucenie wymaga czytelnego
źródła na tym samym mouncie i usuwa niepełny cel; nie uruchamiaj go
jako rutynowego następnego kroku.

Po przyjęciu operacji nieukończony plik docelowy ma widoczną nazwę, ale próby zwykłego odczytu, otwarcia czy modyfikacji z innych uchwytów lub mountów otrzymują `EBUSY`. Po awarii można wznowić kopiowanie tylko z prawidłową tożsamością i niezmienioną zawartością źródła oraz po zatwierdzeniu uprawnień i własności przez PostgreSQL. Żywego właściciela nie wolno zastępować tylko dlatego, że zerwało się jedno połączenie. Porzucenie niepełnej kopii jest jawną, chronioną kontrolami operacją.

**Warunki:** wszystkie aktywne mounty tego systemu plików muszą pracować w ścisłym trybie międzyhostowego direct I/O, bez konkurencyjnych otwartych uchwytów pliku docelowego. Tryb ścisły odrzuca `mmap` dla odpowiednich uchwytów. Testy lokalne i międzyhostowe nie są dowodem automatycznego failoveru PostgreSQL, ochrony przed split-brain ani zachowania istniejących deskryptorów po awarii. Użyj kompatybilnego wydania `fod-copy` i klienta FOD; przykładowy obraz GHCR może być starszy od źródeł.

## Wymagania uruchomieniowe

FOD wymaga Linuksa 6.17.0 lub nowszego, urządzenia `/dev/fuse` oraz narzędzia
montującego `fusermount3`. Binarium FOD używa libfuse3 3.18.3; kontrolowany
próg uruchomienia wynosi 3.18.2. Osobny helper hosta `fusermount3` także musi
mieć wersję 3.18.2 lub nowszą; starsze pakiety dystrybucyjne mogą nie obsługiwać
opcji montowania FOD, takich jak `--auto-unmount`. Zainstaluj zgodny helper
obok systemowego i wybierz go przez `FUSERMOUNT_PATH` lub `PATH` procesu FOD;
nie zastępuj systemowej biblioteki libfuse. PostgreSQL 9.5 jest technicznym
minimum walidatora, a nie zaleceniem dla nowych wdrożeń. Wybierz wersję
PostgreSQL przeznaczoną dla używanego wydania FOD.

FOD nie deklaruje pełnej zgodności ze wszystkimi opcjami POSIX. Wymagania
jądra, FUSE i zachowanie konkretnego wydania powinny być potwierdzone przed
wdrożeniem na docelowej dystrybucji Linuksa.
