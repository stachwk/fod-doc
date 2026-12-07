# Kopie zapasowe i odtwarzanie FOD

[Strona główna](../README.pl.md) · [English](backup-recovery.md) · [Diagnostyka](troubleshooting.pl.md)

Dotyczy źródeł FOD **3.4.676**, schematu **44**, stan 7 grudnia 2026 r.
Przykłady PostgreSQL oparto na dokumentacji wersji 18 i referencyjnym
wdrożeniu ze stronami 32 KiB. Sprawdź zainstalowane wersje i zgodność
schematu; opublikowany klient może być starszy od źródeł. Są to procedury
administracyjne PostgreSQL, a nie osobno zwalidowany produkt backupowy FOD.
Przetestuj odtwarzanie, zanim oprzesz na nich ochronę danych.

## 1. Co należy chronić

FOD przechowuje trwałe dane plików, przestrzeń nazw, metadane, własność
i powiązania współdzielonych obiektów w PostgreSQL. Zabezpieczaj całą bazę
FOD, nie tylko tabele danych ani katalog montowania. Zachowaj wymagane
role, uprawnienia, rozszerzenia, tablespace, ustawienia bazy, wersję schematu,
tożsamość wersji klienta/obrazu, konfigurację wdrożenia i TLS.
Sekrety chroń osobno, ograniczając dostęp. W razie potrzeby zabezpieczaj
zewnętrzne zbiory źródłowe indeksera; indeks nie jest kopią ich plików.

Migawka bazy obejmuje zatwierdzony stan, nie brudne bufory jądra ani FOD.
Kopia online może być spójna transakcyjnie, ale niekoniecznie aplikacyjnie.
Dla planowanego punktu odzyskiwania zatrzymaj nowe zapisy na wszystkich
hostach, zakończ kopiowanie/import, sprawdź wyniki fsync i close oraz
normalnie zatrzymaj mounty. Potwierdź brak aktywnych klientów i aktualizacji
schematu. Samo żądanie odmontowania lub wygaśnięcie lease nie dowodzi
zatrzymania wszystkich writerów. Jeśli aplikacja zależy także od innej
bazy danych, zapewnij spójność jej stanu z systemem plików.

## 2. Wybór metody

| Metoda | Zakres | Punkt odzyskiwania |
| --- | --- | --- |
| pg_dump + globals | Logiczna kopia bazy i osobne obiekty globalne | Migawka dump |
| pg_basebackup | Cały klaster PostgreSQL | Spójna kopia fizyczna z wymaganym WAL |
| Kopia bazowa + ciągła archiwizacja WAL | Cały klaster | Wybrany osiągalny punkt w czasie |
| Eksport plików z mounta | Wybrane pliki i obsługiwane atrybuty | Kopia uzupełniająca, nie całej bazy |

Ustal RPO (dopuszczalną utratę danych) i RTO (dopuszczalny czas niedostępności).
Mierz czas tworzenia i odtwarzania kopii. Replikacja nie jest backupem:
niepożądane zmiany także mogą się replikować. Przechowuj zaszyfrowane
kopie z kontrolą dostępu, niezależnie od primary, w tym przynajmniej jedną
kopię chronioną offline lub niezmienną. Zachowaj wszystkie segmenty WAL
potrzebne zachowanym kopiom bazowym i punktom odtwarzania.
Monitoruj pojemność, błędy i wiek kopii.

## 3. Kopia logiczna

Przykład wymaga roli z prawem odczytu wszystkich potrzebnych obiektów
i eksportu obiektów globalnych (DBA może wykonać drugi etap oddzielnie).
Użyj chronionego pliku haseł libpq lub uwierzytelniania interaktywnego
i zaufanego CA. Zastąp przykładowe hosty, role i ścieżki. Używaj zgodnych
narzędzi; pg_dump nie obsługuje serwera o nowszej wersji głównej niż własna.
Skoordynuj zmiany ról i ustawień z kopią. Zapisz osobno kodowanie, locale,
collation, właściciela oraz ustawienia bazy i ról, zwłaszcza gdy odtwarzasz
pod inną nazwą.

```bash
(
    umask 077
    export PGHOST=primary.example.invalid PGPORT=5432
    export PGUSER=backup_operator PGDATABASE=foddbname
    export PGSSLMODE=verify-full
    backup_dir="$(mktemp -d "$HOME/fod-backup.XXXXXXXX")" || exit 1
    pg_dump --format=custom --file="$backup_dir/fod.dump" || exit 2
    pg_dumpall --globals-only --database=postgres \
        --file="$backup_dir/globals.sql" || exit 3
    pg_restore --list "$backup_dir/fod.dump" > "$backup_dir/toc.txt" || exit 4
    cd "$backup_dir" || exit 5
    sha256sum fod.dump globals.sql toc.txt > SHA256SUMS || exit 6
    printf 'Backup files: %s\n' "$backup_dir"
)
```

Nie uznawaj katalogu za udaną kopię tylko dlatego, że istnieje.
Wszystkie polecenia muszą zakończyć się sukcesem; oddziel nieudane próby.
Plik globals może zawierać weryfikatory haseł i inne wrażliwe dane.
Lista archiwum i sumy kontrolne to kontrola wstępna, nie test odtworzenia.

## 4. Odtworzenie logiczne do izolowanej bazy

Przygotuj osobny serwer PostgreSQL zgodny z wymaganiami FOD (w tym
referencyjnym rozmiarem strony 32 KiB), wymagane rozszerzenia,
kodowanie/locale i odpowiednią pojemność. Zablokuj dostęp klientów
produkcyjnych. Przejrzyj globals.sql jako uprzywilejowany wykonywalny SQL;
jawnie przygotuj role, właścicieli, uprawnienia i tablespace.
Nie odtwarzaj bezrefleksyjnie globals do działającego współdzielonego
klastra i nie ignoruj błędów własności. Używaj zaufanej kopii; odtworzenie
archiwum może wykonywać kod zdefiniowany w źródle.

Przykład zakłada zgodne domyślne ustawienia bazy docelowej, wymagane role
i brak bazy fod_restore_test. Niezależnie potwierdź izolację i tożsamość
serwera, nie tylko nazwę hosta lub bazy. Operator potrzebuje praw
tworzenia i odtwarzania. Jeżeli wymagane są inne locale/kodowanie,
podaj je przy tworzeniu pustej bazy.

```bash
(
    export PGHOST=restore.example.invalid PGPORT=5432
    export PGUSER=restore_operator PGDATABASE=postgres
    export PGSSLMODE=verify-full
    backup_dir=/secure/backups/fod-backup-example
    cd "$backup_dir" || exit 1
    sha256sum -c SHA256SUMS || exit 2
    psql -X -v ON_ERROR_STOP=1 -c \
        "SELECT current_database(), current_user, pg_is_in_recovery(), current_setting('block_size');" || exit 3
    # Run only after verifying the isolated target and preparing roles/tablespaces.
    createdb --template=template0 --owner=foduser fod_restore_test || exit 4
    pg_restore --exit-on-error --single-transaction \
        --dbname=fod_restore_test fod.dump || exit 5
)
```

Nieudane odtworzenie nie oznacza gotowego systemu plików. Wyjaśnij błąd
przed ponowieniem; użyj nowego zatwierdzonego pustego celu.
Nie stosuj mkfs.fod init, clean, upgrade ani pg_restore --clean w celu
naprawienia nieudanego odtwarzania. Odtwórz ustawienia i uprawnienia
bazodanowe odpowiednie dla nowej nazwy. Zachowaj własność obiektów
i semantykę security-definer. Przykład używa jednej transakcji dla
bezpiecznego przerwania; duże wdrożenia mogą wymagać odrębnie
przetestowanego odtwarzania równoległego.

## 5. Fizyczna kopia bazowa

Używaj zgodnych narzędzi PostgreSQL i roli z uprawnieniami replikacji.
Administrator musi skonfigurować pg_hba.conf i TLS. Przykład zakłada brak
zewnętrznych tablespace; w przeciwnym razie przed wykonaniem kopii plain
zaplanuj mapowania do osobnych pustych katalogów. Zapewnij miejsce
na dysku i możliwości strumieniowania WAL.

```bash
(
    umask 077
    backup_dir="$(mktemp -d "$HOME/fod-basebackup.XXXXXXXX")" || exit 1
    PGSSLMODE=verify-full pg_basebackup \
        -h primary.example.invalid -p 5432 -U backup_replication \
        -D "$backup_dir" --format=plain --wal-method=stream --progress || exit 2
    pg_verifybackup "$backup_dir" || exit 3
    printf 'Verified base backup: %s\n' "$backup_dir"
)
```

Kopia fizyczna obejmuje cały klaster. Odtwarzaj przy zgodnej głównej
wersji PostgreSQL, architekturze i formacie kompilacji, w tym rozmiarach
strony i bloku WAL. Nie uruchamiaj klastra 32 KiB na standardowych
binarkach 8 KiB. Zachowaj potrzebną konfigurację zewnętrzną i zawartość
tablespace; zwykłe cp lub rsync działającego PGDATA nie zastępuje
spójnego backupu. pg_verifybackup kontroluje manifest i wymagany WAL,
nie wszystkie możliwe błędy aplikacyjne. Pozostaw oryginalną kopię
niezmienioną; odtwarzaj kopię roboczą na osobnym zatrzymanym serwerze,
z izolowanymi ścieżkami i portami. Przed startem przejrzyj odziedziczone
ustawienia archiwizacji, replikacji i połączeń.

## 6. Ciągła archiwizacja WAL i PITR

Do odtwarzania między kopiami bazowymi skonfiguruj wal_level co najmniej
replica, archive_mode oraz niezawodny archive_command lub archive_library.
Archiwum musi przetrwać utratę primary. Użyj sprawdzonego narzędzia
backupowego albo przetestowanego mechanizmu archiwizacji, który nie
nadpisuje różnej zawartości WAL i potwierdza sukces dopiero po trwałym
zapisie. Monitoruj pg_stat_archiver, opóźnienie archiwizacji,
zatrzymany WAL i miejsce na dysku. Nie usuwaj ręcznie pg_wal ani WAL
potrzebnego zachowanym kopiom.

Dla PITR wybierz zweryfikowaną kopię bazową sprzed celu oraz kompletny
łańcuch WAL na właściwej osi czasu. Odtwórz na izolowanym serwerze;
jawnie dobierz restore_command, cel i timeline. Przykład konfiguracji
dla lokalnego archiwum zarządzanego przez administratora:

```ini
# Example only: configure on a separate recovery server.
restore_command = 'cp /secure/wal-archive/%f %p'
recovery_target_time = '2026-12-01 10:15:00+00'
recovery_target_action = 'pause'
```

Data jest przykładowa, nie jest rekomendowanym punktem odzyskiwania.
Utwórz recovery.signal w roboczym katalogu odtworzonych danych przy
zatrzymanym PostgreSQL. Przejrzyj standby.signal, primary_conninfo,
dowiązania tablespace i odziedziczone ustawienia, aby odtwarzanie nie
połączyło się z produkcją ani nie zapisało do jej ścieżek czy archiwum.
Uruchom zgodny serwer, potwierdź osiągnięcie celu i zbadaj stan w pauzie
(hot standby musi dopuszczać odczyty). Brak WAL lub nieosiągalny cel
oznacza błąd, nie sukces. Zakończ recovery dopiero po jawnej akceptacji;
recovery_target_action=pause nie jest trwałą blokadą zapisu.
Nie promuj izolowanego serwera do produkcji bez osobnego planu przełączenia
i fencing.

## 7. Walidacja odtworzonego systemu FOD

1. Potwierdź izolację i tożsamość endpointu, wersję PostgreSQL, rozmiar strony,
   rolę i schemat. Użyj zgodnego klienta i osobnego chronionego INI
   wskazującego wyłącznie odtworzoną bazę. Sprawdź środowisko i listy endpointów.
2. Wykonaj `FOD_CONFIG=/etc/fod/fod-restore.ini mkfs.fod status` z tym INI.
   Wymagaj sukcesu statusu, zgodnego schematu/minimalnej wersji klienta
   oraz braku trwającej aktualizacji. Nie inicjalizuj odtworzonych danych.
3. Zbadaj skopiowany stan sesji, lease, cache i niedokończonych kopii/importów.
   Backup może zawierać historyczne rekordy własności. Nie usuwaj ich ręcznie
   ani nie podszywaj się pod żywego właściciela. Jeżeli dopuszczenie jest
   zablokowane, zastosuj obsługiwaną procedurę fencing/odzyskiwania
   z rzeczywistym dowodem zewnętrznej izolacji.
4. Dopiero po kontroli dopuszczenia zamontuj odzyskany system read-only
   zgodnym klientem. Sprawdź ścieżki, hashe względem niezależnych
   wzorców, rozmiary, UID/GID, uprawnienia, hardlinki, symlinki, pliki
   sparse i pojemność. Read-only nie dowodzi braku zapisów kontrolnych
   w bazie; używaj tylko izolowanej instancji odtworzeniowej.
5. Na jednorazowej kopii odtworzonej przetestuj zapis, fsync, rename,
   współbieżną własność i normalne odmontowanie. Sprawdź spójność danych
   aplikacji, odzyskanie niepełnych kopii i potrzebne źródła indeksera.
6. Zapisz zmierzone RPO/RTO, błędy i wyniki akceptacji. Zachowaj oryginalną
   kopię do zakończenia walidacji i spełnienia wymagań retencji.

## 8. Przełączenie produkcji i retencja

Walidacja nie jest zgodą na przełączenie. Zatrzymaj wszystkich klientów
produkcyjnych, odgrodź stare zapisywalne serwery, potwierdź jeden
autorytatywny primary, przejrzyj role, poświadczenia i routing oraz jawnie
zaakceptuj wybrany punkt odtwarzania. Połącz klientów ponownie z nowymi
uchwytami i sprawdź stan aplikacji. Zachowaj starą instancję i kopie zgodnie
z polityką. Nie dopuszczaj dwóch niezależnych zapisywalnych kopii
obsługujących tych samych klientów FOD.

Zaplanuj cykliczne kontrole i pełne próby odtworzenia. Monitoruj aktualność
kopii, błędy archiwizacji, kompletność łańcucha, miejsce i ważność
poświadczeń. Powtórz walidację po zmianie schematu FOD, wersji lub kompilacji
PostgreSQL, pamięci masowej i HA. Sam udany dump lub stan replikacji
nie dowodzi możliwości odzyskania.

## Dokumentacja PostgreSQL

- [PostgreSQL 18: Backup and Restore](https://www.postgresql.org/docs/18/backup.html)
- [pg_dump](https://www.postgresql.org/docs/18/app-pgdump.html), [pg_dumpall](https://www.postgresql.org/docs/18/app-pg-dumpall.html), [pg_restore](https://www.postgresql.org/docs/18/app-pgrestore.html)
- [pg_basebackup](https://www.postgresql.org/docs/18/app-pgbasebackup.html), [pg_verifybackup](https://www.postgresql.org/docs/18/app-pgverifybackup.html)
- [Continuous archiving and PITR](https://www.postgresql.org/docs/18/continuous-archiving.html), [WAL settings](https://www.postgresql.org/docs/18/runtime-config-wal.html)

