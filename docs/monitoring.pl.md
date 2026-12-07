# Monitorowanie FOD i PostgreSQL

[Strona główna](../README.pl.md) · [English](monitoring.md) · [Diagnostyka](troubleshooting.pl.md)

Punkt odniesienia: źródła FOD 3.4.676, schemat 44. Sprawdź zainstalowaną wersję.
Przewodnik wykorzystuje obserwacje hosta i PostgreSQL, nie zakłada istnienia publicznego API metryk FOD.

## Klient i montowanie

Sprawdź tożsamość montowania przez `findmnt -T /mnt/fod`, stan usługi i logi. Sam katalog lub działający proces nie świadczy o gotowości. Na odpowiadającym montowaniu sprawdź znany plik kontrolny tylko do odczytu; nie zapisuj do katalogu pod montowaniem. Gotowość schematu: `FOD_CONFIG=/etc/fod/fod_config.ini mkfs.fod status`. Dostosuj ścieżki. Zachowaj logi przy EIO, nieoczekiwanym EROFS lub utracie własności. Nie ponawiaj w ciemno zapisów o nieznanym wyniku.

Mierz RSS, CPU, opóźnienia p50/p95/p99, przepustowość i błędy każdego klienta. Rozdziel metadane, odczyt, zapis, fsync oraz zimny i rozgrzany cache. Kontroluj limity pamięci kontenera. Liczba bloków cache razy utrwalony rozmiar bloku FOD szacuje tylko dane, nie RSS. Porównaj pool_max_connections, pg_write_transaction_limit, pg_control_transaction_limit i pg_payload_in_flight_limit_bytes z obciążeniem; ustawienia nie są licznikami bieżącego użycia. Zobacz [parametry](parameters.pl.md).

## Własność między hostami

PostgreSQL jest centralnym punktem koordynacji. Obserwuj w logach błędy odnawiania, utratę sesji, odrzucenie własności i nieoczekiwane EBUSY. Dla blokad POSIX opartych na lease PostgreSQL domyślne lock_heartbeat_interval_seconds to 10 s, a lock_lease_ttl_seconds to 30 s; stosuj efektywną konfigurację. Nie są to uniwersalne limity wszystkich sesji i mechanizmów własności. Brak odnowienia wymaga szybkiej analizy; wygaśnięcie nie dowodzi odcięcia klienta. Nie usuwaj ręcznie rekordów sesji ani lease. Przed promocją potwierdź izolację starego primary. Nie zakładamy stabilnego kontraktu wewnętrznych tabel ani eksportera.

## PostgreSQL — zapytania tylko do odczytu

Użyj odrębnej roli monitorującej z odpowiednimi uprawnieniami pg_monitor; nie ujawniaj haseł ani tekstów zapytań aplikacji. Uruchom w odpowiedniej bazie (widoki PostgreSQL 16–18). Ostatnie zapytanie tylko na primary. Próbkuj liczniki, obliczaj przyrosty przy niezmienionym stats_reset; nie zeruj statystyk. Brak wierszy lub NULL w replikacji nie oznacza zerowego opóźnienia.
```sql
SELECT pg_is_in_recovery(), current_setting('transaction_read_only');
SELECT state, wait_event_type, wait_event, count(*)
FROM pg_stat_activity WHERE datname=current_database()
GROUP BY 1,2,3;
SELECT count(*) FROM pg_stat_activity;
SHOW max_connections;
SELECT pid, now()-xact_start AS age, pg_blocking_pids(pid) AS blockers
FROM pg_stat_activity WHERE datname=current_database()
AND xact_start IS NOT NULL AND pid<>pg_backend_pid()
ORDER BY xact_start;
SELECT pg_database_size(current_database());
SELECT wal_bytes, stats_reset FROM pg_stat_wal;
SELECT archived_count, failed_count, last_failed_time FROM pg_stat_archiver;
-- On primary / Na primary:
SELECT state, sync_state, pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)
AS replay_gap_bytes FROM pg_stat_replication;
```

Kontroluj osobno wolne miejsce danych i WAL, tablespace oraz WAL zatrzymany przez sloty replikacji. Analizuj pg_replication_slots, pg_stat_user_tables i age(datfrozenxid) w pg_database względem ustawień vacuum. Rozmiar bazy nie jest logicznym limitem FOD. Na odpowiadającym montowaniu porównaj df -h z pojemnością hosta bazy. Czas od ostatniego replay może rosnąć na bezczynnym standby bez zaległości; uwzględnij różnicę LSN i oczekiwaną dostępność repliki.

## Początkowe progi alarmów (przykładowe, nie domyślne FOD)

| Sygnał | Ostrzeżenie | Krytyczny |
|---|---|---|
| Zajętość dysku | 80% | 90% lub przewidywane wyczerpanie przed interwencją |
| Połączenia serwera / max_connections | 70% utrzymujące się | 85% utrzymujące się lub odrzucanie połączeń |
| Opóźnienie p95 | 2 razy poziom bazowy przez 5 min | 5 razy lub przekroczenie SLO aplikacji |
| Własność / odnawianie | pominięte odnowienie | utrata sesji lub niepewna własność |
| Wymagana replika | lag ponad budżet wdrożenia | niedostępna lub przekroczone RPO |
| Montowanie / schemat | powtarzające się błędy przejściowe | brak montowania, niezgodny schemat, nieoczekiwany tryb read-only lub EIO |

Dostosuj progi do połączeń zarezerwowanych, tempa wzrostu, obciążenia i RPO. Próbkowanie pojemności i liczników co 30–60 s; błędy lease odbieraj zdarzeniowo z logów. Próbkowanie co 60 s nie pozwala niezawodnie ostrzec przed wygaśnięciem lease 30 s. Alarm integralności wymaga natychmiastowej analizy, a nie automatycznego odblokowania lub failover.

Zbieraj obserwacje klienta i bazy ze znacznikami czasu na wszystkich dotkniętych hostach. Wstrzymaj nowe zapisy przy niepewnej własności lub integralności. Zobacz [kopie zapasowe i odtwarzanie](backup-recovery.pl.md). SQL i progi wymagają walidacji na wdrożeniu; nie deklarujemy wykonania testu na żywo.

Dokumentacja PostgreSQL: [monitorowanie aktywności](https://www.postgresql.org/docs/18/monitoring-stats.html).
