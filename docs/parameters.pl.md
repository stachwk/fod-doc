# Katalog parametrów FOD

[Strona główna](../README.pl.md) · [English](parameters.md) · [Przewodnik konfiguracji (EN)](configuration.md)

Wersja źródeł **3.4.676**, schemat **44**, stan 2026-12-07; kontrakt wątków FUSE zaktualizowany dla 3.5.22 dnia 2026-12-15. Katalog obejmuje wszystkie klucze aktywne i opcjonalne z [przykładowego INI](../examples/fod_config.example.ini), nie wewnętrzne przełączniki testowe. Wartość domyślna oznacza fallback bez nadpisania; wartość przykładowa nie jest gwarancją optymalności. Znak — oznacza brak jawnej wartości, a nawias przy — oznacza zakomentowany przykład. Zmieniaj jeden parametr naraz i mierz opóźnienia, przepustowość, RAM, połączenia i trwałość. Dla ustawień startowych planuj kontrolowane przemontowanie. Wybrane parametry runtime mają też mechanizm zmian na żywo przez PostgreSQL; zobacz przewodnik konfiguracji.

## Format wartości i priorytety

Bool: true/false, on/off, yes/no, 1/0. Liczby całkowite nieujemne, czasy w sekundach (ułamki tylko tam, gdzie dopuszczone), rozmiary w bajtach lub z przyrostkami KiB/MiB/GiB/TiB (1024) albo KB/MB/GB/TB (1000). Nie stosuj ułamków w rozmiarach. Bloki FOD zależą od utrwalonej geometrii: 128 × 32 KiB = 4 MiB, ale 128 × 4 KiB = 512 KiB. Nie myl bloku FOD, strony PostgreSQL i rozmiaru żądania FUSE.

Priorytet: jawne CLI dla obsługiwanych opcji startowych; następnie środowisko lub INI zależnie od env_first_than_ini; profil nadpisuje bazową sekcję [fod]. Zmienna FOD_ENV_FIRST_THAN_INI ustala samą regułę. Odczytaj rzeczywistą konfigurację i log negocjacji FUSE przed pomiarami. Szczegóły: [konfiguracja](configuration.md).

## [database]

### `host`

**Fallback:** `127.0.0.1` · **Przykład:** `127.0.0.1` · **Zakres / typ:** hostname / IP · **ENV:** `FOD_PG_HOST`

Adres pojedynczego serwera bazy. W kontenerze użyj nazwy usługi PostgreSQL, nie localhost, chyba że usługi współdzielą przestrzeń sieciową.

### `port`

**Fallback:** `5432` · **Przykład:** `5432` · **Zakres / typ:** 1–65535 · **ENV:** `FOD_PG_PORT`

Port TCP pojedynczego endpointu. Musi odpowiadać rzeczywistemu portowi serwera lub proxy.

### `primary_hosts`

**Fallback:** `—` · **Przykład:** `— (127.0.0.1:15432,127.0.0.1:15433)` · **Zakres / typ:** host:port, … · **ENV:** `FOD_PG_PRIMARY_HOSTS`

Kandydaci deklarowani jako primary; rzeczywistą rolę sprawdza sonda. Używaj jednego autorytatywnego klastra.

### `replica_hosts`

**Fallback:** `—` · **Przykład:** `— (127.0.0.1:15442,127.0.0.1:15443)` · **Zakres / typ:** host:port, … · **ENV:** `FOD_PG_REPLICA_HOSTS`

Kandydaci na repliki. Replay może być opóźniony; wpisanie adresu nie promuje ani nie potwierdza roli serwera.

### `hosts`

**Fallback:** `—` · **Przykład:** `— (127.0.0.1:15432,127.0.0.1:15442)` · **Zakres / typ:** host:port, … · **ENV:** `FOD_PG_HOSTS`

Przejściowa lista endpointów bez deklaracji ról. FOD wykrywa role. Nie łącz z listami primary_hosts i replica_hosts.

### `dbname`

**Fallback:** `foddbname` · **Przykład:** `foddbname` · **Zakres / typ:** database name / nazwa bazy · **ENV:** `FOD_PG_DBNAME`

Wybiera bazę systemu plików. Inna nazwa może oznaczać inny system plików; sprawdź przed inicjalizacją.

### `user`

**Fallback:** `foduser` · **Przykład:** `foduser` · **Zakres / typ:** role name / nazwa roli · **ENV:** `FOD_PG_USER`

Rola logowania PostgreSQL, niezależna od UID/GID Linuksa. Nadaj tylko wymagane uprawnienia.

### `password`

**Fallback:** `—` · **Przykład:** `change-me` · **Zakres / typ:** secret / sekret · **ENV:** `FOD_PG_PASSWORD`

Hasło bazy; zastąp symbol zastępczy, chroń INI i nie wypisuj sekretu.

### `sslmode`

**Fallback:** `omit / pomijany` · **Przykład:** `— (verify-full)` · **Zakres / typ:** disable, allow, prefer, require, verify-ca, verify-full (libpq) · **ENV:** `FOD_PG_SSLMODE`

Polityka TLS przekazywana do libpq, gdy niepusta i różna od disable. Brak wartości i jawne `disable` powodują pominięcie parametru połączenia w tej wersji; żadne nie wymusza połączenia nieszyfrowanego. Mogą obowiązywać zmienne środowiskowe i ustawienia domyślne libpq. Dla zdalnych połączeń preferuj verify-full z zaufanym CA i zgodną nazwą hosta.

### `sslrootcert`

**Fallback:** `—` · **Przykład:** `— (/path/to/ca.crt)` · **Zakres / typ:** path / ścieżka · **ENV:** `FOD_PG_SSLROOTCERT`

Certyfikat zaufanego CA do weryfikacji serwera. Ścieżki względne liczone od katalogu INI.

### `sslcert`

**Fallback:** `—` · **Przykład:** `— (/etc/fod/.fod/tls/client.crt)` · **Zakres / typ:** path / ścieżka · **ENV:** `FOD_PG_SSLCERT`

Certyfikat klienta dla uwierzytelniania certyfikatem; używaj z sslkey.

### `sslkey`

**Fallback:** `—` · **Przykład:** `— (/etc/fod/.fod/tls/client.key)` · **Zakres / typ:** path / ścieżka · **ENV:** `FOD_PG_SSLKEY`

Klucz prywatny klienta. Ogranicz dostęp do pliku; nigdy nie publikuj klucza.

## [logging]

### `enabled`

**Fallback:** `false without section / true with section` · **Przykład:** `true` · **Zakres / typ:** bool · **ENV:** `—`

Włącza zapis logów do pliku. Brak sekcji wyłącza zapis do pliku, chyba że ścieżka środowiskowa go włączy; nie wyłącza wszystkich logów konsoli.

### `directory`

**Fallback:** `/var/log/fod` · **Przykład:** `/var/log/fod` · **Zakres / typ:** absolute path / ścieżka bezwzględna · **ENV:** `FOD_LOG_DIR`

Katalog logów. Zapewnij prawa zapisu i miejsce; FOD_LOG_DIR może nadpisać ustawienie.

### `filename`

**Fallback:** `INI stem + .log` · **Przykład:** `— (db-primary.log)` · **Zakres / typ:** single filename / nazwa pliku · **ENV:** `FOD_LOG_FILE`

Nazwa pliku, nie ścieżka. FOD_LOG_FILE może wskazać plik bezwzględny zgodnie z priorytetami. Rozdziel logi mountów i zapewnij rotację.

## [fod]

### `profile`

**Fallback:** `—` · **Przykład:** `— (bulk_write)` · **Zakres / typ:** named section / nazwa sekcji · **ENV:** `FOD_PROFILE`

Wybiera nadpisania [fod.profile.NAME]. CLI --profile ma pierwszeństwo. Profil to zestaw nadpisań, nie gwarancja wydajności.

### `env_first_than_ini`

**Fallback:** `true` · **Przykład:** `true` · **Zakres / typ:** bool · **ENV:** `FOD_ENV_FIRST_THAN_INI`

True daje pierwszeństwo zmiennym środowiskowym; false preferuje jawne klucze INI, ale dla brakujących dopuszcza środowisko. Jawne opcje startowe CLI pozostają nadrzędne.

### `role`

**Fallback:** `auto` · **Przykład:** `auto` · **Zakres / typ:** auto, primary, replica · **ENV:** `FOD_ROLE`

Auto preferuje zapisywalny primary; primary wymaga zapisywalnego primary, replica wybiera replikę tylko do odczytu zgodnie z warunkami dopuszczenia. Nie promuje serwera.

### `force_read_only`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_RUST_FUSE_READONLY`

Wymusza montowanie tylko do odczytu także na zapisywalnej bazie. Nie omija kontroli ról, lease ani schematu.

### `selinux`

**Fallback:** `off` · **Przykład:** `off` · **Zakres / typ:** bool, auto · **ENV:** `FOD_SELINUX`

Steruje integracją SELinux; auto wybiera autodetekcję. Przed włączeniem sprawdź politykę hosta i możliwości FUSE.

### `acl`

**Fallback:** `off` · **Przykład:** `off` · **Zakres / typ:** bool · **ENV:** `FOD_ACL`

Steruje obsługą ACL. Włącz po sprawdzeniu możliwości hosta i działania ACL; nie zastępuje uprawnień POSIX.

### `atime_policy`

**Fallback:** `default` · **Przykład:** `default` · **Zakres / typ:** default, noatime, nodiratime, relatime, strictatime · **ENV:** `FOD_ATIME_POLICY`

Polityka czasu dostępu. noatime ogranicza zapisy metadanych; nodiratime wyłącza aktualizację atime katalogów; relatime ogranicza aktualizacje; strictatime żąda standardowych aktualizacji. Default pozostawia zwykłą politykę.

### `default_permissions`

**Fallback:** `true` · **Przykład:** `true` · **Zakres / typ:** bool · **ENV:** `FOD_DEFAULT_PERMISSIONS`

Jądro sprawdza uprawnienia Unix obok autoryzacji FOD. Pozostaw włączone; wymusza również zerowy efektywny TTL atrybutów.

### `lazytime`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_LAZYTIME`

Żąda odroczonych aktualizacji znaczników czasu Linuksa; może ograniczyć ruch metadanych, lecz zmienia moment utrwalenia czasu. Sprawdź na docelowym FUSE.

### `sync`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_SYNC`

Żąda synchronicznego montowania. Może zwiększyć opóźnienia zapisu; nie zastępuje trwałości PostgreSQL i fsync aplikacji.

### `dirsync`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_DIRSYNC`

Żąda synchronicznych aktualizacji katalogów. Może zwiększyć opóźnienia operacji przestrzeni nazw; sprawdź efektywne działanie.

### `log_level`

**Fallback:** `info` · **Przykład:** `info` · **Zakres / typ:** off, error, warn, info, debug, trace · **ENV:** `FOD_LOG_LEVEL`

Steruje szczegółowością logów, nie miejscem zapisu. Debug/trace mogą zwiększyć CPU, zużycie dysku i ujawnianie szczegółów operacyjnych; używaj czasowo.

### `use_fuse_context`

**Fallback:** `true` · **Przykład:** `true` · **Zakres / typ:** bool · **ENV:** `FOD_USE_FUSE_CONTEXT`

Używa tożsamości żądania FUSE (UID/GID) przy autoryzacji. Pozostaw true dla zwykłej pracy wielu użytkowników.

### `use_rust_fuse`

**Fallback:** `true` · **Przykład:** `true` · **Zakres / typ:** bool · **ENV:** `FOD_USE_RUST_FUSE`

Wybiera obsługiwany frontend Rust FUSE. Nie zakładaj, że false oznacza dostępny alternatywny frontend produkcyjny.

### `fuse_event_threads`

**Fallback:** `8` · **Przykład:** `8` · **Zakres / typ:** 2–256 · **ENV:** `FOD_FUSE_EVENT_THREADS`

Liczba wątków callbacków. Od 3.5.21 wartość 1 jest odrzucana. Nadal możliwe jest zajęcie wszystkich wątków. Więcej może poprawić współbieżność, ale zwiększyć konflikty i zużycie zasobów. Dobierz z limitami zadań i puli; przemontuj.

### `fuse_clone_fd`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_FUSE_CLONE_FD`

Klonuje deskryptory urządzenia FUSE dla wielu wątków. Zmierz przed włączeniem; przy jednym wątku brak efektu.

### `fuse_max_write_bytes`

**Fallback:** `1MiB` · **Przykład:** `1MiB` · **Zakres / typ:** 1–4294967295 B · **ENV:** `FOD_FUSE_MAX_WRITE_BYTES`

Żądany maksymalny zapis jądra, negocjowany w dół w razie potrzeby. Większy może zmniejszyć narzut callbacków, ale zwiększa bufory. Nie jest rozmiarem bloku danych.

### `fuse_max_readahead_bytes`

**Fallback:** `512KiB` · **Przykład:** `512KiB` · **Zakres / typ:** 1–4294967295 B · **ENV:** `FOD_FUSE_MAX_READAHEAD_BYTES`

Żądany limit wyprzedzającego odczytu jądra. Większy może pomóc sekwencyjnym odczytom, lecz marnować pracę przy losowych. Efektywne zero możliwe bez wsparcia jądra. Niezależny od prefetch FOD.

### `task_read_active_limit`

**Fallback:** `0` · **Przykład:** `0` · **Zakres / typ:** integer ≥0 · **ENV:** `FOD_TASK_READ_ACTIVE_LIMIT`

Lokalny limit dopuszczonych odczytów. Wartość dodatnia kolejkuje nadmiar; mniejsza ogranicza presję kosztem współbieżności. Zero wyłącza limit, nie odczyt.

### `task_write_active_limit`

**Fallback:** `0` · **Przykład:** `4` · **Zakres / typ:** integer ≥0 · **ENV:** `FOD_TASK_WRITE_ACTIVE_LIMIT`

Limit logicznych zapisów i kopii, niezależny od limitów transakcji PG. Dodatni ogranicza współbieżność; zero wyłącza bramkę. Dobierz do liczby wątków.

### `pg_write_transaction_limit`

**Fallback:** `0` · **Przykład:** `4` · **Zakres / typ:** integer ≥0 · **ENV:** `FOD_PG_WRITE_TRANSACTION_LIMIT`

Maksimum aktywnych jawnych transakcji zapisu na proces. Mniejsza wartość kolejkuje przed BEGIN, większa zwiększa presję na bazę. Zero wyłącza bramkę.

### `pg_control_transaction_limit`

**Fallback:** `0` · **Przykład:** `2` · **Zakres / typ:** integer ≥0 · **ENV:** `FOD_PG_CONTROL_TRANSACTION_LIMIT`

Niezależny limit transakcji kontrolnych i lease. Za mały może opóźniać kontrolę, za duży zwiększa współbieżną pracę bazy. Zero wyłącza bramkę.

### `pg_payload_in_flight_limit_bytes`

**Fallback:** `0` · **Przykład:** `64MiB` · **Zakres / typ:** size ≥0 · **ENV:** `FOD_PG_PAYLOAD_IN_FLIGHT_LIMIT_BYTES`

Logiczny budżet danych w locie na proces, nie limit RSS. Większy pozwala na więcej danych, mniejszy wcześniej kolejkuje. Zbyt duże żądanie dopuszczane samotnie; zero wyłącza budżet.

### `pg_endpoint_routing_enabled`

**Fallback:** `false` · **Przykład:** `true` · **Zakres / typ:** bool · **ENV:** `FOD_PG_ENDPOINT_ROUTING_ENABLED`

Włącza routing według ról; pojedynczy host/port zachowuje tryb tradycyjny. Używaj z listami endpointów. Nie tworzy replikacji.

### `pg_runtime_failover_enabled`

**Fallback:** `false` · **Przykład:** `true` · **Zakres / typ:** bool · **ENV:** `FOD_PG_RUNTIME_FAILOVER_ENABLED`

Dopuszcza ograniczoną ponowną próbę odtwarzalnej operacji na primary z routingiem. Wymaga jednego klastra, zewnętrznego fencing i sond ról. Nie promuje ani nie odzyskuje deskryptorów.

### `pg_replica_read_routing_enabled`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_PG_REPLICA_READ_ROUTING_ENABLED`

Kieruje dopuszczone odczyty do zdrowych replik, sprawdzając replay LSN względem lokalnej bariery. Wraca do primary przy opóźnieniu lub niepewności; nie daje globalnej aktualności.

### `allow_other`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_ALLOW_OTHER`

Pozwala innym lokalnym użytkownikom korzystać z mounta zgodnie z polityką FUSE/hosta i prawami plików. Przed włączeniem sprawdź dostęp.

### `selinux_context`

**Fallback:** `—` · **Przykład:** `— ()` · **Zakres / typ:** SELinux context / kontekst · **ENV:** `FOD_SELINUX_CONTEXT`

Nadpisanie etykiety całego mounta. Akceptację rozstrzygają polityka hosta i jądro; pozostaw nieustawiony bez konkretnej potrzeby.

### `selinux_fscontext`

**Fallback:** `—` · **Przykład:** `— ()` · **Zakres / typ:** SELinux context / kontekst · **ENV:** `FOD_SELINUX_FSCONTEXT`

Nadpisanie kontekstu bezpieczeństwa systemu plików. Akceptację rozstrzygają polityka hosta i jądro; pozostaw nieustawiony bez konkretnej potrzeby.

### `selinux_defcontext`

**Fallback:** `—` · **Przykład:** `— ()` · **Zakres / typ:** SELinux context / kontekst · **ENV:** `FOD_SELINUX_DEFCONTEXT`

Domyślny kontekst obiektów bez etykiety. Akceptację rozstrzygają polityka hosta i jądro; pozostaw nieustawiony bez konkretnej potrzeby.

### `selinux_rootcontext`

**Fallback:** `—` · **Przykład:** `— ()` · **Zakres / typ:** SELinux context / kontekst · **ENV:** `FOD_SELINUX_ROOTCONTEXT`

Kontekst bezpieczeństwa głównego i-węzła. Akceptację rozstrzygają polityka hosta i jądro; pozostaw nieustawiony bez konkretnej potrzeby.

### `entry_timeout_seconds`

**Fallback:** `effective 0` · **Przykład:** `— (0)` · **Zakres / typ:** seconds ≥0 · **ENV:** `FOD_ENTRY_TIMEOUT_SECONDS`

Akceptowany przy starcie, lecz efektywny TTL nazw wymuszony na zero w tym wydaniu. Zwiększenie nie włącza cache nazw.

### `attr_timeout_seconds`

**Fallback:** `metadata_cache_ttl_seconds` · **Przykład:** `— (1)` · **Zakres / typ:** seconds ≥0 · **ENV:** `FOD_ATTR_TIMEOUT_SECONDS`

Żądany TTL atrybutów jądra. Efektywnie zero na zapisywalnym lub zdegradowanym read-only albo przy default_permissions, fopen_direct_io lub cross_mount_strict_reads. W pozostałych przypadkach dłuższy TTL ogranicza zapytania kosztem aktualności.

### `negative_timeout_seconds`

**Fallback:** `effective 0` · **Przykład:** `— (0)` · **Zakres / typ:** seconds ≥0 · **ENV:** `FOD_NEGATIVE_TIMEOUT_SECONDS`

Akceptowany przy starcie, lecz TTL brakujących nazw wymuszony na zero. Zwiększenie nie włącza cache ENOENT.

### `pool_max_connections`

**Fallback:** `10` · **Przykład:** `10` · **Zakres / typ:** integer >0 · **ENV:** `FOD_POOL_MAX_CONNECTIONS`

Limit puli połączeń. Więcej może poprawić równoległość kosztem slotów i pamięci PostgreSQL. Uwzględnij wszystkie mounty i inne aplikacje; limity dopuszczenia są niezależne.

### `synchronous_commit`

**Fallback:** `on` · **Przykład:** `on` · **Zakres / typ:** on, off, local, remote_write, remote_apply, true, false · **ENV:** `FOD_SYNCHRONOUS_COMMIT`

Polityka potwierdzenia transakcji PostgreSQL. On zachowuje zwykłą trwałość; off może utracić potwierdzone transakcje po awarii, local nie czeka na standby, remote_write czeka na zapis przez system repliki, remote_apply na replay przy skonfigurowanych synchronicznych standby. Nie osłabiaj bez jawnych wymagań odtwarzania.

### `write_flush_threshold_bytes`

**Fallback:** `0` · **Przykład:** `67108864` · **Zakres / typ:** size ≥0 · **ENV:** `FOD_WRITE_FLUSH_THRESHOLD_BYTES`

Próg automatycznego opróżniania brudnych buforów. Większy może ograniczyć narzut bazy, lecz zwiększyć dane oczekujące i pamięć; mniejszy opróżnia wcześniej. Zero wyłącza tylko próg, nie fsync/close. Nie jest twardym limitem RAM.

### `max_fs_size_bytes`

**Fallback:** `unset runtime / database canonical` · **Przykład:** `10GiB` · **Zakres / typ:** size ≥0 · **ENV:** `FOD_MAX_FS_SIZE_BYTES`

Limit utrwalonych danych i pojemności statfs, egzekwowany transakcyjnie przez PostgreSQL. Kanoniczne zero wyłącza limit. Sama zmiana INI klienta nie migruje limitu; sprawdź procedurę administracyjną. Nie jest fizycznym zajęciem dysku.

### `pg_visible_path`

**Fallback:** `—` · **Przykład:** `— (/var/lib/postgresql/data/pgdata)` · **Zakres / typ:** path / ścieżka · **ENV:** `FOD_PG_VISIBLE_PATH`

Nadpisuje ścieżkę kontroli pojemności; musi być widoczna dla procesu wykonującego statvfs i odpowiadać właściwemu nośnikowi. Błędna może dać złą pojemność lub EIO.

### `read_cache_blocks`

**Fallback:** `1024` · **Przykład:** `1024` · **Zakres / typ:** integer ≥0 blocks · **ENV:** `FOD_READ_CACHE_BLOCKS`

Pojemność lokalnego cache danych. 1024 × 32 KiB = 32 MiB danych logicznych plus narzut. Większa może przyspieszyć powtórne odczyty, mniejsza oszczędza RAM. Zero wyłącza ten cache, nie cache jądra.

### `recent_write_cache_max_bytes`

**Fallback:** `unset: max(16 × read_cache_blocks, 256) blocks` · **Przykład:** `64MiB` · **Zakres / typ:** size ≥0 bytes · **ENV:** `FOD_RECENT_WRITE_CACHE_MAX_BYTES`

Ogranicza pojemność payloadów `Vec` zatrzymywanych w lokalnym cache ostatnich zapisów po przycięciu. Brak wartości zachowuje dotychczasowy limit liczby wpisów, ograniczony liczbą bloków pliku. Zero wyłącza ten cache, ale zwykły cache odczytu nadal zależy od `read_cache_blocks`; `read_cache_blocks=0` wyłącza oba. Zmiana wartości zastosowana przez przeładowanie konfiguracji czyści cache ostatnich zapisów. To nie jest limit RSS procesu: nowe payloady mogą chwilowo przekroczyć limit, aktywni czytelnicy mogą nadal utrzymywać usunięte payloady, a mapa i alokator mają dodatkowy narzut.

### `read_cache_eviction_policy`

**Fallback:** `fifo` · **Przykład:** `fifo` · **Zakres / typ:** fifo, lru · **ENV:** `FOD_READ_CACHE_EVICTION_POLICY`

FIFO usuwa najwcześniej dodane bloki; LRU najdawniej używane. LRU może pomóc przy gorących blokach kosztem śledzenia. Bez cache nie działa.

### `read_ahead_blocks`

**Fallback:** `4` · **Przykład:** `4` · **Zakres / typ:** integer ≥0 blocks · **ENV:** `FOD_READ_AHEAD_BLOCKS`

Ogólne okno prefetch FOD. Większe może ograniczyć kolejne zapytania, ale pobierać zbędne dane; zero wyłącza okno.

### `sequential_read_ahead_blocks`

**Fallback:** `8` · **Przykład:** `8` · **Zakres / typ:** integer ≥0 blocks · **ENV:** `FOD_SEQUENTIAL_READ_AHEAD_BLOCKS`

Okno prefetch sekwencyjnego. Większe sprzyja odczytom sekwencyjnym kosztem sieci/RAM; zero wyłącza okno.

### `direct_io_read_prefetch_blocks`

**Fallback:** `512` · **Przykład:** `512` · **Zakres / typ:** integer ≥0 blocks · **ENV:** `FOD_DIRECT_IO_READ_PREFETCH_BLOCKS`

Dodatkowy sekwencyjny prefetch direct I/O. 512 bloków = 16 MiB przy 32 KiB. Większy może ograniczyć zapytania; zero wyłącza dodatkowy prefetch, nie direct I/O.

### `small_file_read_threshold_blocks`

**Fallback:** `8` · **Przykład:** `8` · **Zakres / typ:** integer ≥0 blocks · **ENV:** `FOD_SMALL_FILE_READ_THRESHOLD_BLOCKS`

Optymalizacja odczytu całego pliku do progu. Większy może przyspieszyć małe pliki, ale pobierać nadmiar przy częściowym odczycie; zero wyłącza optymalizację.

### `workers_read`

**Fallback:** `4` · **Przykład:** `4` · **Zakres / typ:** integer ≥0 · **ENV:** `FOD_WORKERS_READ`

Równoległość workerów odczytu. Więcej może pomóc przy dużych zakresach kosztem CPU/połączeń; zero akceptowane, nie oznacza wyłączenia odczytu. Dobierz z progiem.

### `workers_read_min_blocks`

**Fallback:** `8` · **Przykład:** `8` · **Zakres / typ:** integer ≥0 blocks · **ENV:** `FOD_WORKERS_READ_MIN_BLOCKS`

Minimalny zakres ścieżki workerów odczytu. Mniejszy dopuszcza więcej operacji do równoległości; większy unika narzutu małych odczytów. Zero akceptowane.

### `workers_write`

**Fallback:** `4` · **Przykład:** `4` · **Zakres / typ:** integer ≥0 · **ENV:** `FOD_WORKERS_WRITE`

Równoległość workerów zapisu. Więcej może pomóc dużym zapisom kosztem RAM i presji bazy; zero akceptowane, nie wyłącza zapisu. Dobierz z progiem i limitami.

### `workers_write_min_blocks`

**Fallback:** `8` · **Przykład:** `8` · **Zakres / typ:** integer ≥0 blocks · **ENV:** `FOD_WORKERS_WRITE_MIN_BLOCKS`

Minimalny zakres ścieżki workerów zapisu. Mniejszy dopuszcza mniejsze zakresy, większy ogranicza narzut małych zapisów. Zero akceptowane.

### `persist_buffer_chunk_blocks`

**Fallback:** `128` · **Przykład:** `128` · **Zakres / typ:** integer >0 blocks · **ENV:** `FOD_PERSIST_BUFFER_CHUNK_BLOCKS`

Bloki w porcji persist PostgreSQL. 128 × 32 KiB = 4 MiB danych logicznych. Większa porcja może ograniczyć narzut kosztem RAM i opóźnienia; mniejsza odwraca kompromis. Zero niedozwolone; nie jest rozmiarem żądania FUSE.

### `persist_block_transport`

**Fallback:** `copy_binary_staging` · **Przykład:** `copy_binary_staging` · **Zakres / typ:** copy_binary_staging, binary_bytea, legacy_hex · **ENV:** `FOD_PERSIST_BLOCK_TRANSPORT`

Wybiera transport danych: binarny COPY staging, binarny bytea lub zgodnościowy hex. Pozostaw domyślny bez uzasadnienia w testach zgodności/wydajności.

### `data_object_swap_cleanup`

**Fallback:** `immediate` · **Przykład:** `immediate` · **Zakres / typ:** immediate, deferred · **ENV:** `FOD_DATA_OBJECT_SWAP_CLEANUP`

Immediate usuwa stare wiersze obiektu w transakcji nadpisania; deferred zostawia nieużywane obiekty do jawnego GC. Deferred może przesunąć opóźnienie, ale wymaga utrzymania i monitoringu miejsca.

### `fopen_direct_io`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_FOPEN_DIRECT_IO`

Omija cache stron jądra dla otwarć FOD. Może ograniczyć ryzyko niespójności kosztem ponownych odczytów i wpływać na mmap. Nie wyłącza wewnętrznego prefetch ani nie włącza pełnego kontraktu strict.

### `fuse_writeback_cache`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_FUSE_WRITEBACK_CACHE`

Dopuszcza negocjowane buforowanie zapisów jądra. Może łączyć zapisy, ale zmienia moment ich dostarczenia do FOD; sprawdź współbieżność i trwałość. False nie wyłącza bufora FOD.

### `cross_mount_strict_reads`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_CROSS_MOUNT_STRICT_READS`

Ścisły tryb direct I/O między mountami, pomija rejestrację spójności cache i stosuje autorytatywne dopuszczenie odczytu. Wymagany dla kopiowania całego pliku na wszystkich aktywnych mountach; odrzuca odpowiednie mmap i wymusza zerowy TTL atrybutów. Może zwiększyć pracę bazy.

### `degraded_readonly_enabled`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_DEGRADED_READONLY_ENABLED`

Opcjonalna zdegradowana ścieżka read-only wymagająca routingu ról i potwierdzonej fizycznej repliki. Nie gwarantuje transparentnego HA ani zapisu na standby.

### `fuse_hang_guard_seconds`

**Fallback:** `15` · **Przykład:** `15` · **Zakres / typ:** integer ≥0 seconds · **ENV:** `FOD_FUSE_HANG_GUARD_SECONDS`

Czas wykrywania zawieszenia mounta. Mniejszy szybciej reaguje, ale może reagować na chwilowe zastoje; większy opóźnia wykrycie. Zero wyłącza guard. Nie jest timeoutem transakcji.

### `fuse_hang_guard_interval_seconds`

**Fallback:** `5` · **Przykład:** `5` · **Zakres / typ:** integer >0 seconds · **ENV:** `FOD_FUSE_HANG_GUARD_INTERVAL_SECONDS`

Interwał sond guarda, ograniczany do aktywnego timeoutu. Mniejszy częściej sonduje, większy opóźnia obserwację. Zero niedozwolone.

### `copy_dedupe_enabled`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_COPY_DEDUPE_ENABLED`

Włącza pomijanie niezmienionych bloków w kwalifikujących się copy_file_range. Może ograniczyć zapis identycznych danych kosztem porównań; nie jest globalną automatyczną deduplikacją.

### `copy_dedupe_min_blocks`

**Fallback:** `0` · **Przykład:** `16` · **Zakres / typ:** integer ≥0 blocks · **ENV:** `FOD_COPY_DEDUPE_MIN_BLOCKS`

Minimalny zakres deduplikacji kopii; zero działa jak jeden blok. Wyższy wyklucza mniejsze kopie, niższy zwiększa okazje i narzut porównań.

### `copy_dedupe_max_blocks`

**Fallback:** `0` · **Przykład:** `0` · **Zakres / typ:** integer ≥0 blocks · **ENV:** `FOD_COPY_DEDUPE_MAX_BLOCKS`

Górny próg deduplikacji kopii. Zero oznacza brak górnego limitu; dodatni wyklucza większe zakresy. Używaj z minimum i flagą włączenia.

### `copy_dedupe_crc_table`

**Fallback:** `false` · **Przykład:** `false` · **Zakres / typ:** bool · **ENV:** `FOD_COPY_DEDUPE_CRC_TABLE`

Opcjonalna tabela CRC w PostgreSQL dla deduplikacji kopii. True dodaje obliczanie i utrzymanie CRC; false pomija je. Nie jest wymagana dla integralności danych plików.

### `metadata_cache_ttl_seconds`

**Fallback:** `1` · **Przykład:** `1` · **Zakres / typ:** seconds ≥0 · **ENV:** `FOD_METADATA_CACHE_TTL_SECONDS`

Czas cache metadanych FOD. Dłuższy ogranicza powtórne zapytania, ale może zachować starsze metadane zgodnie z regułami spójności; zero wyłącza cache. Niezależny od TTL nazw/atrybutów jądra.

### `statfs_cache_ttl_seconds`

**Fallback:** `2` · **Przykład:** `2` · **Zakres / typ:** seconds ≥0 · **ENV:** `FOD_STATFS_CACHE_TTL_SECONDS`

Czas cache statystyk pojemności (df). Dłuższy ogranicza zapytania, ale może pokazywać starsze wolne miejsce. Zero wyłącza cache, nie osłabia transakcyjnego limitu.

### `lock_backend`

**Fallback:** `postgres_lease` · **Przykład:** `postgres_lease` · **Zakres / typ:** memory, postgres_lease · **ENV:** `FOD_LOCK_BACKEND`

Backend blokad POSIX. Lease PostgreSQL współdzielą stan między hostami; memory jest lokalny. Dla wspólnych zapisywalnych mountów zachowaj postgres_lease. Mounty tylko do odczytu używają memory niezależnie od ustawienia; nie jest to przełącznik wszystkich mechanizmów własności.

### `lock_lease_ttl_seconds`

**Fallback:** `30` · **Przykład:** `30` · **Zakres / typ:** seconds >0 · **ENV:** `FOD_LOCK_LEASE_TTL_SECONDS`

Czas wygaśnięcia lease blokady. Dłuższy toleruje dłuższe przerwy, ale opóźnia wygaśnięcie; krótszy zwiększa ryzyko wygaśnięcia. Heartbeat musi być znacznie krótszy; nie zastępuje fencing klastra.

### `lock_heartbeat_interval_seconds`

**Fallback:** `10` · **Przykład:** `10` · **Zakres / typ:** seconds >0 · **ENV:** `FOD_LOCK_HEARTBEAT_INTERVAL_SECONDS`

Interwał odnawiania lease blokad. Krótszy zwiększa ruch bazy, ale daje więcej okazji odnowienia; dłuższy grozi wygaśnięciem. Zachowaj znacznie poniżej TTL.

### `lock_poll_interval_seconds`

**Fallback:** `0.05` · **Przykład:** `0.1` · **Zakres / typ:** seconds >0 · **ENV:** `FOD_LOCK_POLL_INTERVAL_SECONDS`

Interwał sprawdzania oczekiwanych blokad. Mniejszy może ograniczyć opóźnienie kosztem zapytań; większy zmniejsza obciążenie i może opóźnić przejęcie.

## [fod-indexer]

### `skip_hidden`

**Fallback:** `true` · **Przykład:** `true` · **Zakres / typ:** bool · **ENV:** `—`

Pomija ukryte pliki i katalogi. False uwzględnia ukryte źródła; sprawdź prywatność i zakres przed skanowaniem.

### `skip_components`

**Fallback:** `empty / pusta` · **Przykład:** `cache,caches,build,dist,node_modules,target,tmp,temp,out,__pycache__` · **Zakres / typ:** list / lista · **ENV:** `—`

Wyklucza dokładne składniki ścieżki (normalizacja wielkości liter). Większa lista ogranicza zakres. Alias ignore_components.

### `skip_prefixes`

**Fallback:** `empty / pusta` · **Przykład:** `— (Android/data/com.example/cache,work/tmp)` · **Zakres / typ:** list / lista · **ENV:** `—`

Wyklucza zagnieżdżone względne prefiksy ścieżek; separatory normalizowane. Alias ignore_prefixes. Sprawdź zakres przed czyszczeniem/importem.

### `skip_paths`

**Fallback:** `empty / pusta` · **Przykład:** `— (.venv,node_modules,work/cache)` · **Zakres / typ:** list / lista · **ENV:** `—`

Lista składników lub prefiksów; wpisy z ukośnikiem traktowane jako prefiksy. Uzupełnia pozostałe wykluczenia. Alias ignore_paths.

### `allow_extensions`

**Fallback:** `unset / brak` · **Przykład:** `— (txt,pdf,jpg,jpeg,png,gif,webp,heic,doc,docx,xls,xlsx,ppt,pptx,csv,odt,ods,odp,gdoc,gsheet,gslides)` · **Zakres / typ:** list / lista · **ENV:** `—`

Lista dozwolonych rozszerzeń, bez rozróżnienia wielkości liter, kropka opcjonalna. Pusta nie ogranicza; niepusta wyklucza pliki bez zgodnego rozszerzenia, także bez rozszerzenia. Dotyczy scan/hash/plan/materialize/clean.

## Geometria i bezpieczeństwo

`block_size` nie jest zwykłym kluczem runtime: nowy system plików domyślnie używa 32768 bajtów, zapisanych w PostgreSQL podczas inicjalizacji. Zmiana istniejącego wymaga migracji formatu. Nie ustawiaj niezależnych zapisywalnych primary, nie wyłączaj kontroli uprawnień dla wydajności i nie utożsamiaj replikacji z backupem. Zobacz [architekturę](architecture.pl.md) oraz [instalację](docker-ghcr.pl.md).
