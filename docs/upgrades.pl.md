# Aktualizacje i migracje FOD

[Strona główna](../README.pl.md) · [English](upgrades.md) · [Kopie i odtwarzanie](backup-recovery.pl.md)

Punkt odniesienia: źródła FOD 3.4.676, schemat 44. Sprawdź niezależnie
wersję zainstalowaną i docelową. Najnowszy opublikowany obraz klienta to 3.5.28
(kontrakt schematu 44); preflight obrazu zakończył się powodzeniem. Klient
3.5.27 przeszedł kontrolowany restart zamontowanego systemu plików i test
trwałości SHA-256. W obrazie 3.5.28 sprawdzono zapis i odczyt przez FUSE na dwóch hostach oraz odrzucanie zapisu w trybie `readonly` (EROFS).
Nie oznacza to zgodności mieszanych wersji. Przed aktualizacją usuń jawne
ustawienie jednego wątku FUSE, niedozwolone od wersji 3.5.21.

Kompilacje ze źródeł od FOD 3.5.103 wymagają schematu 45. Nowa
inicjalizacja tworzy komplet struktury sesji i blokad. Istniejący schemat
44 zaktualizuj w trybie offline zgodnym narzędziem administracyjnym według
sekcji 3, także wtedy, gdy wcześniejszy montaż do zapisu utworzył już
obiekty runtime. Przed przywróceniem pracy klientów sprawdź faktyczny
primary, pośredników i wszystkich kandydatów failover.

## 1. Określ rodzaj zmiany

| Zmiana | Wymagane działanie |
| --- | --- |
| Aktualizacja klienta FOD | Sprawdź schemat, minimalną wersję klienta, kernel, FUSE i konfigurację. |
| Aktualizacja schematu FOD | Jawna operacja administracyjna na autorytatywnym primary przy zatrzymanych klientach. |
| Aktualizacja minor PostgreSQL | Procedura dostawcy; zachowaj geometrię buildu i rozszerzenia. |
| Aktualizacja major PostgreSQL | Przećwicz wspieraną migrację klastra i odbudowę standby. |
| Rozmiar bloku FOD | Osobna migracja formatu danych do nowego systemu plików, nie ustawienie runtime. |
| Rozmiar strony PostgreSQL (BLCKSZ) | Osobna zmiana formatu fizycznego; wymaga migracji logicznej i walidacji zgodności. |

Pobranie obrazu klienta nie aktualizuje schematu. Aktualizacja schematu
może podnieść minimalną wersję klienta nawet bez zmiany numeru schematu.
Nie zakładaj zgodności mieszanych wersji, aktualizacji rolling ani downgrade.
Gdy to możliwe, zmieniaj jeden rodzaj elementu naraz.

## 2. Inwentaryzacja i próba

Zapisz dokładne wersje klienta i narzędzi administracyjnych lub digesty
obrazów, stan schematu, minimalną wersję klienta, efektywne INI i środowisko,
wersję PostgreSQL, rozmiar strony i geometrię WAL, rozszerzenia, role,
endpointy, stan replikacji oraz wszystkie hosty montujące. Osobno zapisz
utrwalony rozmiar bloku FOD i quota. Sprawdź zmiany wartości domyślnych
oraz priorytet źródeł konfiguracji.

```bash
fod-rust-fuse --version
FOD_CONFIG=/etc/fod/fod_config.ini mkfs.fod status
```

```sql
SELECT current_database(), current_user, pg_is_in_recovery();
SHOW server_version;
SHOW block_size;
SHOW wal_block_size;
SHOW wal_segment_size;
SELECT extname, extversion FROM pg_extension ORDER BY extname;
```

Dostosuj ścieżki i potwierdź rzeczywisty endpoint. Wykonaj spójną kopię
całego wymaganego stanu, łącznie z rolami i konfiguracją, oraz odtwórz ją
w izolacji. Przećwicz dokładnie docelową aktualizację, zmierz czas i miejsce,
zapisz testy akceptacyjne i procedurę rollback. Zobacz
[kopie i odtwarzanie](backup-recovery.pl.md).

## 3. Aktualizacja klienta i schematu

1. Zaplanuj okno serwisowe, zatrzymaj zapisy aplikacji, zakończ lub bezpiecznie
   rozwiąż oczekujące operacje kopiowania/importu, opróżnij bufory i zamknij uchwyty.
2. Zatrzymaj wszystkie montowania i pozostałe procesy zapisujące FOD na
   każdym hoście; wyłącz automatyczne restarty i remount. Potwierdź brak
   aktywnych sesji i konfliktów własności. Wygaśnięcie lease nie dowodzi fencing.
3. Potwierdź autorytatywny zapisywalny primary i wykonaj końcową chronioną
   kopię przed aktualizacją. Zachowaj stare binaria/obrazy i konfigurację.
4. Przygotuj zweryfikowanego klienta i zgodne narzędzie administracyjne
   na odpowiednich hostach. Porównaj efektywną konfigurację; nie montuj jeszcze.
5. Sprawdź status docelowym narzędziem. Oczekująca migracja jest normalna
   przed celową aktualizacją; niewyjaśniony niepełny schemat, zły endpoint
   lub znacznik przerwanej aktualizacji oznacza STOP.
6. Gdy wydanie wymaga aktualizacji (także podniesienia minimalnej wersji
   klienta), wykonaj wspieraną operację administracyjną raz na wybranej bazie.
   Kod wersji odniesienia obsługuje następującą składnię:

```bash
# Przyklad: zastap placeholder zgodnie z zatwierdzona procedura obslugi sekretow.
FOD_CONFIG=/etc/fod/fod_config.ini mkfs.fod upgrade --schema-admin-password '<SCHEMA_ADMIN_SECRET>'
```

Sekret administratora schematu jest odrębny od uprawnień logowania do
PostgreSQL. Połączenie wymaga też odpowiednich uprawnień DDL i do obiektów.
CLI wersji odniesienia przyjmuje sekret jako argument, co może ujawnić go
w inspekcji procesów lub historii powłoki; użyj ograniczonego środowiska
serwisowego, nie zapisuj polecenia z rzeczywistym sekretem i wyłącz tracing.
Nie publikuj sekretu. Sprawdź pomoc docelowego narzędzia i kod wyjścia.
W Compose użyj właściwego docelowego obrazu administracyjnego i zweryfikowanej
konfiguracji; dostarczona usługa init nie jest procedurą upgrade.

Aktualizacja serializuje operacje administracyjne, sprawdza aktywne sesje,
ustawia blokadę przyjmowania klientów i aktualizuje minimalną wersję klienta.
Migracje i końcowe nadawanie uprawnień nie muszą stanowić jednej atomowej
operacji. Niezerowy kod wyjścia oznacza NO-GO nawet przy późniejszym statusie
ready. Zachowaj logi i wyjaśnij przyczynę; nie usuwaj ręcznie znacznika,
nie obniżaj minimalnej wersji, nie edytuj rekordów migracji, nie uruchamiaj
clean/init ani nie dopuszczaj klientów po błędzie. Przećwicz ewentualne
odzyskanie lub ponowienie na izolowanej kopii.

7. Wymagaj sukcesu upgrade (jeśli wykonano), poprawnego statusu docelowego,
   oczekiwanego schematu i minimalnej wersji, braku aktualizacji w toku
   oraz FOD ready. Sprawdź uprawnienia runtime i zaczekaj na replay standby.
8. Uruchom jednego docelowego klienta w kontrolowanym środowisku i sprawdź go,
   następnie etapami dopuszczaj pozostałe zgodne hosty. Otwórz ponownie uchwyty
   aplikacji; remount nie odtwarza starych deskryptorów.

## 4. Aktualizacje PostgreSQL

Dla minor stosuj informacje o wydaniu PostgreSQL i instrukcje dostawcy
obrazu/buildu. Dla major oceń migrację logiczną dump/restore lub pg_upgrade
z dokładnymi binariami źródłowymi i docelowymi, rozszerzeniami, architekturą
i wspieranym formatem fizycznym. Wykonaj pg_upgrade --check przed wyborem
tej metody; samo sprawdzenie nie zastępuje próby migracji.
Referencyjny build PostgreSQL ma strony 32 KiB. Standardowy build 8 KiB
nie może bezpośrednio otworzyć tego katalogu danych ani być jego fizycznym
standby. Nie podłączaj starego wolumenu do innej głównej wersji, zakładając
automatyczną konwersję. Fizyczne kopie i replikacja wymagają zgodnych formatów;
odbuduj lub przenieś standby zgodnie z przetestowanym planem dla danej wersji.
Migracja logiczna nie gwarantuje wsparcia docelowego buildu przez FOD:
sprawdź rozszerzenia, uprawnienia, schemat, dane i wydajność.

## 5. Geometria danych

Rozmiar bloku FOD utrwala się podczas inicjalizacji (nowa wartość domyślna
32768 bajtów); PostgreSQL block_size opisuje strony bazy, nie bloki FOD.
Zmiana jednego nie zmienia drugiego. Upgrade schematu nie przepisuje bloków
FOD. Nie zmieniaj utrwalonej wartości w miejscu. Gdy potrzeba zmiany,
przygotuj osobny nowy system plików FOD ze wspieraną geometrią i przeprowadź
zweryfikowaną migrację plikową lub jawnie wspieraną migrację formatu.
Uwzględnij hardlinki, pliki sparse, właścicieli, uprawnienia, znaczniki czasu,
wspierane ACL/xattr, quota i współdzielenie obiektów danych; zwykłe kopiowanie
może nie zachować wszystkich metadanych i tożsamości wewnętrznych.
Zweryfikuj wymagane zachowanie i pojemność przed przełączeniem. Nie deklarujemy
istnienia automatycznego narzędzia reblock.

## 6. Akceptacja i rollback

| GO tylko gdy | Przykłady NO-GO |
| --- | --- |
| Docelowy schemat i minimalna wersja pasują do wszystkich dopuszczonych klientów | Zły schemat, błąd upgrade lub niewspierane mieszane wersje |
| Jeden autorytatywny primary; wymagane repliki nadrobiły zaległości | Nieodcięty stary primary, nieznana własność, brak wymaganej repliki |
| Zweryfikowana kopia i odtwarzanie, odpowiednie miejsce i czas | Niezweryfikowany restore lub brak zasobów |
| Kontrole zawartości i metadanych przechodzą | Niezgodność sum, uprawnień, sparse/hardlink lub quota |
| Kontrolowane write/fsync/read/rename/unlink i testy konfliktów wielohostowych przechodzą | Nieoczekiwane EIO, EROFS, EBUSY, nieaktualne dane lub utracone zapisy |

Testy modyfikujące wykonuj na danych jednorazowych; porównaj znane sumy
kontrolne i metadane, sprawdź wymagane operacje aplikacji i kopiowania/
odzyskiwania, monitoruj błędy, opóźnienia, WAL i zasoby. Zapisz wyniki.
Zapisy produkcyjne wznawiaj dopiero po jawnej akceptacji.

Przed zmianą bazy możliwy może być powrót tylko klienta, po sprawdzeniu
zgodności. Po zmianie schematu lub formatu nie zakładaj, że starszy obraz
zamontuje zaktualizowaną bazę. Zachowawczy rollback polega na odtworzeniu
zweryfikowanego stanu sprzed zmiany wraz ze zgodnymi starymi binariami
i konfiguracją w izolacji oraz kontrolowanym przełączeniu z fencingiem.
Nie dopuść do równoległych zapisów w obu bazach. Zachowaj nieudaną migrację
do analizy. Jeśli dopuszczono już nowe zapisy produkcyjne, odtworzenie
wcześniejszej kopii może je utracić; przed rollbackiem uzgodnij dane lub
jawnie zaakceptuj stratę. Zapisz konsekwencje dla punktu odtworzenia i przerwy.

Zobacz [monitoring](monitoring.pl.md), [bezpieczeństwo](security.pl.md)
i [diagnostykę](troubleshooting.pl.md).
Dokumentacja PostgreSQL: [aktualizacje](https://www.postgresql.org/docs/18/upgrading.html),
[pg_upgrade](https://www.postgresql.org/docs/18/pgupgrade.html).
