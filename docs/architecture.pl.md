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

## Wymagania uruchomieniowe

FOD wymaga Linuksa 6.17.0 lub nowszego, urządzenia `/dev/fuse` oraz narzędzia
montującego `fusermount3`. Binarium FOD używa libfuse3 3.18.3; kontrolowany
próg uruchomienia wynosi 3.18.2. PostgreSQL 9.5 jest technicznym minimum
walidatora, a nie zaleceniem dla nowych wdrożeń. Wybierz wersję PostgreSQL
przeznaczoną dla używanego wydania FOD.

FOD nie deklaruje pełnej zgodności ze wszystkimi opcjami POSIX. Wymagania
jądra, FUSE i zachowanie konkretnego wydania powinny być potwierdzone przed
wdrożeniem na docelowej dystrybucji Linuksa.
