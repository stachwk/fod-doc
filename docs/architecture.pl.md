# Jak działa FOD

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

Nieukończony plik docelowy ma widoczną nazwę, ale próby zwykłego odczytu, otwarcia czy modyfikacji z innych uchwytów lub mountów otrzymują `EBUSY`. Po awarii można wznowić kopiowanie tylko z prawidłową tożsamością i niezmienioną zawartością źródła oraz po zatwierdzeniu uprawnień i własności przez PostgreSQL. Żywego właściciela nie wolno zastępować tylko dlatego, że zerwało się jedno połączenie. Porzucenie niepełnej kopii jest jawną, chronioną kontrolami operacją.

**Warunki:** wszystkie uczestniczące mounty muszą pracować w ścisłym trybie międzyhostowego direct I/O, bez konkurencyjnych otwartych uchwytów pliku docelowego. Tryb ścisły odrzuca `mmap` dla odpowiednich uchwytów. Testy lokalne i międzyhostowe nie są dowodem automatycznego failoveru PostgreSQL, ochrony przed split-brain ani zachowania istniejących deskryptorów po awarii. Użyj kompatybilnego wydania `fod-copy` i klienta FOD; przykładowy obraz GHCR może być starszy od źródeł.

## Wymagania uruchomieniowe

FOD wymaga Linuksa 6.17.0 lub nowszego, urządzenia `/dev/fuse` oraz narzędzia
montującego `fusermount3`. Binarium FOD używa libfuse3 3.18.3; kontrolowany
próg uruchomienia wynosi 3.18.2. PostgreSQL 9.5 jest technicznym minimum
walidatora, a nie zaleceniem dla nowych wdrożeń. Wybierz wersję PostgreSQL
przeznaczoną dla używanego wydania FOD.

FOD nie deklaruje pełnej zgodności ze wszystkimi opcjami POSIX. Wymagania
jądra, FUSE i zachowanie konkretnego wydania powinny być potwierdzone przed
wdrożeniem na docelowej dystrybucji Linuksa.
