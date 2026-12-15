# PostgreSQL 18.7 / 32 KiB: konfiguracja i strojenie FOD

[Strona główna](../README.pl.md) · [English](postgresql-tuning.md) · [Parametry FOD](parameters.pl.md) · [Profile](profiles.pl.md) · [Instalacja](linux-installation.pl.md)

Zakres: FOD 3.5.22, schemat 44, referencyjny PostgreSQL 18.7 z BLCKSZ=32 KiB.
Wersję 18.7 traktujemy jako przypięty punkt odniesienia, nie gwarancję, że jest
najnowszą poprawką bezpieczeństwa. Aktualizacje oceniaj zgodnie z
[procedurą migracji](upgrades.pl.md). Poniżej oddzielono kontrakt FOD od
kandydatów strojenia — proponowane kombinacje nie są nowymi wynikami benchmarków.

## Geometria 32 KiB

```bash
docker pull ghcr.io/stachwk/postgres-18-fod-32k:18.7
# Dla natywnej instalacji: pg_config z tej samej kompilacji co serwer.
pg_config --version
pg_config --configure
```

```sql
SHOW server_version_num; -- referencja: 180007
SHOW block_size;         -- 32768
SHOW wal_block_size;     -- niezalezna geometria WAL
SHOW wal_segment_size;
SELECT pg_is_in_recovery();
SHOW transaction_read_only;
```

PostgreSQL 32 KiB to kompilacja z `--with-blocksize=32`, a nie ustawienie GUC
czy parametr `initdb`. Nie zmieniaj `block_size` przez ALTER SYSTEM.
Nie uruchamiaj wolumenu 8 KiB binariami 32 KiB: potrzebny jest nowy klaster
i migracja logiczna. `pg_upgrade` nie zmieni BLCKSZ. Fizyczne repliki muszą
mieć zgodną geometrię. Osobny logiczny blok FOD wynosi domyślnie 32768 dla
nowej bazy; istniejąca zachowuje wartość utrwaloną w schemacie.
Kontroluj ją narzędziem `mkfs.fod status`.

W większej stronie PostgreSQL liczniki bloków mają inną jednostkę niż przy 8 KiB.
Przykład: 32768 buforów to 1 GiB przy 32 KiB, ale 256 MiB przy 8 KiB.
Podawaj jawne jednostki MB/GB przy parametrach pamięci; porównuj bajty,
nie same liczniki stron. Nie zakładaj czterokrotnego przyspieszenia.

## Parametry PostgreSQL ustawiane przez FOD

FOD konfiguruje i weryfikuje własne połączenia fizyczne. Nie trzeba narzucać
tych wartości innym aplikacjom w postgresql.conf:

| Parametr sesji | Wartość wymagana/ustawiana |
| --- | --- |
| TimeZone | UTC |
| default_transaction_isolation / transaction_isolation | read committed |
| statement_timeout | 0 |
| lock_timeout | 0 |
| standard_conforming_strings | on |
| idle_in_transaction_session_timeout | 0 |
| synchronous_commit | osobna polityka FOD z INI; zalecane on |

FOD 3.5.22 odrzuca błędną konfigurację wymaganych ustawień sesji.
Ostrzega o `max_connections < pool_max_connections + 2`,
`fsync=off` i `full_page_writes=off`. Nie zmienia samodzielnie ustawień
globalnych serwera, nie wywołuje ALTER SYSTEM ani restartu PostgreSQL.
Sprawdź także ewentualne limity roli `transaction_timeout` i
`idle_session_timeout`; nie zakładaj, że FOD je zeruje. Zbyt krótkie limity
mogą przerywać operacje lub połączenia z puli.

## Bezpieczny punkt wyjścia PostgreSQL

Na serwerze utrzymuj `fsync=on`, `full_page_writes=on`,
`synchronous_commit=on`, `autovacuum=on` i `track_counts=on`.
W FOD pozostaw `synchronous_commit=on`. Zmniejszanie trwałości nie jest
optymalizacją produkcyjną. Zsynchronizuj zegary NTP wszystkich hostów FOD
oraz kandydatów na primary. Zapis i blokady muszą trafiać do jednego
autorytatywnego zapisywalnego primary (również przez HA/proxy);
nie do niezależnych masterów.

Przykładowe punkty wyjścia dla **dedykowanego serwera PostgreSQL**,
nie zatwierdzone profile wydajnościowe. Pamięć oznacza faktyczny limit
dla serwera/kontenera, nie RAM całego hosta przy współdzieleniu zasobów.

| Parametr | 8 GiB / 2–4 CPU / HDD | 16 GiB / 4–8 CPU / SSD | Działanie / co obserwować |
| --- | --- | --- | --- |
| shared_buffers | 1GB | 4GB | Cache PG; odczyty/evictions, pamięć OS |
| effective_cache_size | 4GB | 10GB | Szacunek dla planera, nie alokacja |
| work_mem | 4MB | 8MB | Per sort/hash i worker; temp_bytes, RAM |
| maintenance_work_mem | 256MB | 512MB | VACUUM i operacje indeksów |
| autovacuum_work_mem | 128MB | 256MB | RAM na worker vacuum |
| autovacuum_max_workers | 2 | 3 | Martwe tuple, backlog, obciążenie I/O |
| max_connections | 64* | 64* | Budżet wszystkich instancji FOD i pozostałych klientów |
| max_parallel_workers | 2 | 4 | CPU i koszt równoległych zapytań |
| max_parallel_workers_per_gather | 1 | 2 | Plany faktycznie korzystające z równoległości |
| max_wal_size | 2GB | 4GB | Częstość checkpointów, miejsce na WAL |
| checkpoint_timeout | 15min | 15min | Piki I/O, wymagany czas odtwarzania |
| checkpoint_completion_target | 0.9 | 0.9 | Rozłożenie zapisu w czasie |
| wal_compression | off | lz4** | WAL/FPI vs CPU; wymaga A/B |
| random_page_cost | 4 | 1.5** | Plan zapytania, nie deklaracja szybkości SSD |
| effective_io_concurrency | 1 | 16** | Opóźnienie I/O, głębokość kolejki |
| maintenance_io_concurrency | 1 | 16** | I/O vacuum i maintenance |

\* Przykład: cztery pule po 10 połączeń = 40, plus zapas dla administracji,
monitoringu i innych użytkowników. Sprawdź osobno każdy endpoint, dodatkowe
pule, procesy administracyjne/replikacyjne, rezerwy PostgreSQL oraz szczyt
rzeczywistej liczby backendów. Wewnętrzny próg FOD dla jednej puli to 12,
nie zalecana pojemność całego serwera. 64 nie musi wystarczyć.

\** Kandydat do testów, nie obligatoryjna wartość; sprawdź dostępne metody
kompresji w `pg_settings.enumvals`. Zacznij od dotychczasowych ustawień, mierz
jedną zmianę naraz. `max_wal_size` to miękki limit, nie rezerwacja miejsca.
Kontroluj też retencję przez archiwizację i replication slots. Budżet RAM
uwzględnia wiele operacji work_mem w jednym planie, hash_mem_multiplier,
równoległość, autovacuum, OS i inne procesy. Unikaj swap/OOM.

## Parametry FOD dla bloku logicznego 32 KiB

Wartości poniżej pochodzą z przykładowego INI 3.5.22, chyba że zaznaczono
kandydata opcjonalnego. Nie są uniwersalnym optimum. Zmiana rozmiaru requestu
nie zmienia geometrii FOD ani PostgreSQL.

| Parametr [fod] | Przykład | Znaczenie przy 32 KiB i kierunek strojenia |
| --- | --- | --- |
| fuse_event_threads | 8 | Od 3.5.21 domyślnie 8, zakres 2–256; 1 odrzucane. Zwiększaj tylko przy udokumentowanej kolejce i wolnych zasobach PG. |
| fuse_max_write_bytes | 1MiB | Maks. 32 bloki na wyrównany request; kernel może ograniczyć. |
| fuse_max_readahead_bytes | 512KiB | Maks. readahead kernela, niezależny od prefetch FOD. |
| pool_max_connections | 10 | Budżet połączeń puli; większy nie musi poprawić przepustowości. |
| task_read_active_limit / task_write_active_limit | 0 / 4 | Lokalne bramki zadań; 0 wyłącza limit. |
| pg_write_transaction_limit / pg_control_transaction_limit | 4 / 2 | Niezależne bramki transakcji zapisu i sterowania/lease; nie zastępują puli i nie gwarantują wolnych połączeń. |
| pg_payload_in_flight_limit_bytes | 64MiB | Budżet logicznych danych persist w procesie; 0 wyłącza, pojedynczy większy request dopuszczany sam. Nie limit RSS. |
| persist_buffer_chunk_blocks | 128 | 4 MiB danych na pełny batch. Test 64/128/256 = 2/4/8 MiB; duże partie zwiększają koszt pamięci i czas transakcji. |
| persist_block_transport | copy_binary_staging | Domyślny transport; nie przełączaj na legacy_hex bez konkretnego powodu. |
| write_flush_threshold_bytes | 64MiB | Próg auto-flush; 0 wyłącza próg, nie wyłącza normalnego fsync. Większy może zwiększyć RAM i opóźnienie persist. |
| workers_read / workers_write | 4 / 4 | Równoległość ścieżek danych; dobieraj z limitami zadań, transakcji i pool. |
| workers_read_min_blocks / workers_write_min_blocks | 8 / 8 | Próg 256 KiB dla pełnych bloków. |
| read_cache_blocks | 1024 | 32 MiB logicznych danych zwykłego cache. 0 wyłącza oba cache odczytu/recent-write. |
| recent_write_cache_max_bytes | opcjonalnie 64MiB | Nowy niezależny budżet retencji; pominięty zachowuje politykę legacy (dla 1024 bloków limit liczby wpisów odpowiada 512 MiB pełnych bloków); 0 wyłącza recent-write. Nie jest limitem RSS ani całej pamięci FOD. |
| read_ahead_blocks / sequential_read_ahead_blocks | 4 / 8 | Okna 128 / 256 KiB; obniżaj przy losowym dostępie. |
| direct_io_read_prefetch_blocks | 512 | 16 MiB prefetch zakresu sekwencyjnego direct I/O; 0 wyłącza. |
| synchronous_commit | on | Trwałość po stronie PostgreSQL; pozostaw on. |
| lock_backend / lock_lease_ttl_seconds / lock_heartbeat_interval_seconds | postgres_lease / 30 / 10 | Centralna koordynacja. Nie zmieniaj lease/heartbeat jako prostego tuningu throughput. |
| data_object_swap_cleanup | immediate | Bezpieczny domyślny tryb porządkowania po overwrite; deferred nie jest zwykłym profilem wydajnościowym. |

Przy ograniczonym RAM zacznij od jawnego `recent_write_cache_max_bytes=64MiB`
jako kandydata i porównaj retencję RSS/PSS po zapisie. Limit cache obejmuje
retencję payloadów po przycięciu; aktywne odczyty i chwilowe alokacje mogą
przekroczyć limit. Jeżeli zapis przeciąża PG, najpierw sprawdź kolejki,
czas persist i heartbeat. Komunikat o chwilowo zajętej blokadzie heartbeat
nie dowodzi utraty lease; nie ignoruj wygaśnięcia, błędów fencing ani EBUSY.
Nie przenoś koordynacji na lokalny backend memory w konfiguracji wielohostowej.
Tryb strict cross-mount i cache mają konsekwencje spójności opisane w
[przewodniku konfiguracji](configuration.md); nie włączaj cache tylko dla benchmarku.
Przykładowy [INI](../examples/fod_config.example.ini) i [profile](profiles.pl.md)
zawierają dodatkowe ustawienia. Zmiany startowe wymagają kontrolowanego remounta.

## PostgreSQL 18: I/O i planowanie

- Sprawdź `io_method`, `io_workers`, `io_max_concurrency`,
  `io_combine_limit`, `io_max_combine_limit`. Domyślny worker jest punktem
  wyjścia, io_uring wymaga odpowiedniej kompilacji. Nie zakładaj, że jest
  dostępny w obrazie 32 KiB. To niezależne od transportu FUSE.
- Zwiększaj effective_io_concurrency/maintenance_io_concurrency tylko gdy
  dane z I/O i plany uzasadniają zmianę. Dla rozmiarów I/O używaj jednostek.
- Porównaj `plan_cache_mode=auto` z generic/custom na reprezentatywnych
  zapytaniach. Zmieniaj `random_page_cost` tylko z kontrolą planu.
  EXPLAIN ANALYZE wykonuje zapytanie — testy zapisu prowadź na izolowanej bazie.
- Przy intensywnych overwrite kontroluj autovacuum/ANALYZE, także TOAST.
  Ustawienia per-table dobieraj do konkretnej relacji, nie stosuj masowego
  ALTER TABLE na schemacie FOD. Nie wyłączaj autovacuum ani ochrony freeze.

## Jak wprowadzać i kontrolować zmiany

Najpierw zapisz efektywne wartości, jednostki i źródło:

```sql
SELECT name, setting, unit, context, source, pending_restart
FROM pg_settings
WHERE name IN (
 'block_size','wal_block_size','shared_buffers','effective_cache_size',
 'work_mem','maintenance_work_mem','autovacuum_work_mem','autovacuum_max_workers',
 'autovacuum_worker_slots','max_connections','max_worker_processes',
 'max_parallel_workers','max_parallel_workers_per_gather',
 'fsync','full_page_writes','synchronous_commit','wal_compression','wal_buffers',
 'max_wal_size','checkpoint_timeout','checkpoint_completion_target',
 'random_page_cost','effective_io_concurrency','maintenance_io_concurrency',
 'io_method','io_workers','io_max_concurrency','io_combine_limit','io_max_combine_limit',
 'plan_cache_mode','transaction_timeout','idle_session_timeout',
 'autovacuum','track_counts','track_io_timing','track_wal_io_timing',
 'shared_preload_libraries','pg_stat_statements.track'
) ORDER BY name;
```

`context=postmaster` wymaga restartu, `sighup` reloadu, `user/superuser`
może dopuszczać SET w sesji (zależnie od uprawnień), `backend` /
`superuser-backend` zwykle nowego połączenia. Nie zmieniaj globalnych opcji
tylko na podstawie sesyjnego testu w psql: sesja FOD jest osobna. Po zmianie
sprawdź źródło i pending_restart.

Przykład fragmentu `postgresql.conf` na testowym serwerze 16 GiB SSD:

```conf
fsync = on
full_page_writes = on
synchronous_commit = on
autovacuum = on
track_counts = on
shared_buffers = 4GB
effective_cache_size = 10GB
work_mem = 8MB
maintenance_work_mem = 512MB
autovacuum_work_mem = 256MB
max_connections = 64
max_wal_size = 4GB
checkpoint_timeout = 15min
checkpoint_completion_target = 0.9
```

To przykład zestawu do kwalifikacji, nie instrukcja jednoczesnej zmiany
wszystkich parametrów na działającej bazie. Zrób kopię konfiguracji.
W Docker Compose dodawaj wartości do istniejącego `primary.command` jako
`-c name=value` (zachowaj wcześniejsze opcje replikacji). Parametry command
line mają pierwszeństwo przed plikiem konfiguracyjnym. Nie nadpisuj
`shared_preload_libraries` bez zachowania innych rozszerzeń. Dla kontenera
sprawdź limit RAM i /dev/shm, szczególnie przy parallel query. Zaplanuj restart
z zamknięciem klientów FOD; nie usuwaj wolumenów. Reload/restart wykonuje
administrator zgodnie z rzeczywistym kontekstem parametru.

## Pomiar przed i po

Do diagnostyki włącz `track_io_timing=on`, `track_wal_io_timing=on`
i (opcjonalnie) `pg_stat_statements` w shared_preload_libraries z zachowaniem
pozostałych wpisów, a po restarcie utwórz rozszerzenie w monitorowanej bazie.
`pg_stat_statements.track=all` jest referencyjnym ustawieniem diagnostycznym.
Mierz narzut tych opcji; nie publikuj treści zapytań i danych klientów.

```sql
SELECT * FROM pg_stat_io ORDER BY backend_type, object, context;
SELECT * FROM pg_stat_wal;
SELECT * FROM pg_stat_checkpointer;
SELECT state, wait_event_type, wait_event, count(*)
FROM pg_stat_activity WHERE datname=current_database()
GROUP BY 1,2,3 ORDER BY 4 DESC;
SELECT datname, blks_read, blks_hit, temp_bytes, deadlocks
FROM pg_stat_database WHERE datname=current_database();
SELECT schemaname, relname, n_live_tup, n_dead_tup, last_autovacuum,
       autovacuum_count, last_autoanalyze
FROM pg_stat_user_tables WHERE schemaname='fod' ORDER BY n_dead_tup DESC;
SELECT datname, age(datfrozenxid) FROM pg_database ORDER BY 2 DESC;
SELECT n.nspname, c.relname, age(c.relfrozenxid) AS xid_age
FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname IN ('fod','pg_toast')
  AND c.relkind IN ('r','m','t') AND c.relfrozenxid <> '0'::xid
ORDER BY xid_age DESC LIMIT 20;
```

W PG18 WAL I/O (writes, fsyncs i czas) jest w pg_stat_io, object='wal',
nie w dawnych kolumnach pg_stat_wal. Mierz delty bez resetowania globalnych
statystyk. Obserwuj rozmiar WAL i replay lag na replikach, iostat/vmstat,
RSS/PSS FOD, czasy oczekiwania, liczbę błędów i p95/p99 fsync/read/write.
W pg_stat_statements porównuj calls, total_exec_time, mean_exec_time,
wal_bytes i bloki dla rzeczywiście dominujących zapytań.

Testuj na osobnym filesystemie i bazie, z tą samą wersją, geometrią,
durability, liczbą klientów i rozmiarem danych. Rozdziel warm/cold-ish cache,
zapis sekwencyjny, losowy/mieszany i metadane; wykonaj co najmniej 3–5
powtórzeń wariantu, wróć do baseline i sprawdź SHA-256 po remount.
Nie akceptuj wzrostu throughput kosztem lease/fencing, trwałości, błędów,
większych opóźnień ogonowych, nadmiernej retencji RAM lub zaległego vacuum.
Jeżeli wyniki nie są jednoznaczne, pozostaw poprzednią konfigurację.

## Źródła PostgreSQL 18

[Budowanie i BLCKSZ](https://www.postgresql.org/docs/18/install-make.html) ·
[Pamięć i I/O](https://www.postgresql.org/docs/18/runtime-config-resource.html) ·
[WAL i checkpointy](https://www.postgresql.org/docs/18/runtime-config-wal.html) ·
[Vacuum](https://www.postgresql.org/docs/18/runtime-config-vacuum.html) ·
[Ustawienia sesji](https://www.postgresql.org/docs/18/runtime-config-client.html) ·
[Statystyki PG18](https://www.postgresql.org/docs/18/monitoring-stats.html) ·
[pg_stat_statements](https://www.postgresql.org/docs/18/pgstatstatements.html).
