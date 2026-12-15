# Profile konfiguracji FOD

[Strona główna](../README.pl.md) · [English](profiles.md) · [Katalog parametrów](parameters.pl.md)

Dotyczy źródeł **3.4.676**, schematu **44**. Wszystkie profile są **przykładami do walidacji**, nie gotowymi rekomendacjami wydajnościowymi. Nie przeprowadzono nowych benchmarków ani testów montowania dla tych kombinacji. Zweryfikuj zgodność z zainstalowanym wydaniem. Dostępny jest obraz 3.5.22; kombinacje profili pozostają przykładami. Zobacz [wspólne strojenie PostgreSQL i FOD](postgresql-tuning.pl.md).

## Wybór profilu

Pobierz [kompletny przykładowy INI z profilami](../examples/fod_config.profiles.ini) albo dołącz [same sekcje profili](../examples/profiles.ini) jeden raz do kopii własnego INI. Nie nadpisuj istniejącego pliku produkcyjnego. Uzupełnij [database], prawdziwy endpoint i bezpiecznie podaj hasło; sprawdź nazwę bazy, wersję i uprawnienia. Profil nadpisuje bazową sekcję [fod], nie zmienia [database], [logging], [fod-indexer] ani utrwalonej geometrii. Wybierany jest jeden profil, bez dziedziczenia między profilami. Niewymienione klucze pozostają z konfiguracji bazowej.

W sekcji `[fod]` ustaw `profile = balanced` lub wybierz profil jawnie przy uruchomieniu. Przykład wymaga już zainicjalizowanej właściwej bazy i pustego katalogu montowania; nie inicjalizuje bazy.

```bash
fod-bootstrap --config /etc/fod/fod_config.ini --mountpoint /mnt/fod --profile balanced
```

CLI ma pierwszeństwo przy wyborze profilu. Przy `env_first_than_ini=true` (domyślnie) zmienne środowiskowe mogą zmienić poszczególne wartości. Sprawdź efektywną rolę, tryb read-only, strict I/O, rozmiary FUSE i limity w logach. Nie traktuj nazwy profilu jako dowodu obowiązywania jego ustawień. Zmiany wykonuj po zamknięciu plików i prawidłowym zakończeniu bieżącego mounta.

## Porównanie ustawień

| Profile | Cache blocks | Flush | Payload budget | Persist blocks | Threads | Read-only |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `balanced` | 1024 | 64MiB | 64MiB | 128 | 8 | false |
| `low_memory` | 256 | 16MiB | 16MiB | 32 | 4 | false |
| `bulk_write` | 512 | 128MiB | 128MiB | 256 | 8 | false |
| `read_heavy` | 4096 | 32MiB | 64MiB | 128 | 8 | false |
| `strict_multi_host` | 0 | 64MiB | 64MiB | 128 | 8 | false |
| `archive` | 512 | 64MiB | 64MiB | 128 | 4 | true |
| `readonly_replica` | 512 | 64MiB | 64MiB | 128 | 4 | true |

Przy bloku FOD 32 KiB cache 256/1024/4096 bloków to 8/32/128 MiB danych, a porcje 32/128/256 bloków to 1/4/8 MiB. To wartości logiczne, nie limit RAM. Bufory mogą istnieć równocześnie, a pojedyncze żądanie przekraczające budżet payload może zostać dopuszczone samotnie.

## `balanced`

Punkt wyjścia ogólnego przeznaczenia, oparty na głównych ustawieniach przykładu, z jawnym zapisywalnym primary i wyłączonym automatycznym ponawianiem na innym primary.

## `low_memory`

Zmniejsza cache, próg opróżniania, prefetch, porcje i współbieżność. Możliwe częstsze zapytania do bazy i opróżnianie buforów. Nie jest twardym limitem RAM; mierz RSS przy równoległych zapisach.

## `bulk_write`

Kandydat do sekwencyjnego zapisu dużych plików. Większe porcje i próg mogą zmniejszyć narzut, ale zwiększają ilość oczekujących danych, pamięć i czas flush. Zachowaj synchronous_commit=on; testuj fsync i operacje konkurencyjne.

## `read_heavy`

Kandydat do powtarzalnych odczytów na primary, z większym cache i prefetch. Może marnować RAM i pasmo przy losowych odczytach; nie wymusza read-only ani nie gwarantuje aktualności między mountami.

## `strict_multi_host`

Preferuje autorytatywne dopuszczenie między mountami zamiast cache. Wszystkie aktywne mounty muszą spełniać warunki strict direct I/O dla fod-copy. Sprawdź niezgodność mmap, obciążenie bazy i opóźnienia. Nie jest dowodem pełnej zgodności POSIX ani HA.

## `archive`

Dostęp tylko do odczytu do istniejącego archiwum na primary. Zasilaj je osobno przez zapisywalny mount i przetestowany import. Read-only dotyczy tego mounta, nie innych klientów ani bazy. Nie jest niezmiennym magazynem ani retencją backupu.

## `readonly_replica`

Mount repliki tylko do odczytu, nie routing odczytów na zapisywalnym mouncie. Ustaw [database] replica_hosts na potwierdzone fizyczne standby tego samego klastra. Nie inicjalizuj ani nie aktualizuj schematu standby tym profilem. Możliwe opóźnienie replay.

Przykład sekcji bazy (uzupełnij dane logowania i TLS w istniejącej sekcji, nie dodawaj drugiej sekcji [database]):

```ini
[database]
# Replace example hostnames with verified endpoints.
primary_hosts = primary.example.invalid:5432
replica_hosts = standby.example.invalid:5432
```

Usuń przejściową listę `hosts`, jeżeli istnieje. Nie używaj profilu, jeśli replika nie jest gotowa i zgodna ze schematem. Sprawdź, że zapis na mouncie jest odrzucany oraz oceń opóźnienie WAL.

## Wspólne zabezpieczenia i walidacja

Profile jawnie zachowują `synchronous_commit=on`, `default_permissions=true`, `use_fuse_context=true`, `lock_backend=postgres_lease`, natychmiastowe sprzątanie obiektów, aktywny hang guard i wyłączony writeback cache. Wszystkie wyłączają runtime failover i routing odczytów na repliki w zapisywalnym mouncie; to świadomy konserwatywny wybór, nie zmiana domyślnych wartości programu. Mounty tylko do odczytu używają lokalnych blokad POSIX memory niezależnie od konfiguracji backendu. Profile nie zastępują fencing, backupu ani procedury HA.

Przed zastosowaniem na ważnych danych:

1. Uruchom w izolowanym środowisku z odpowiednim schematem; zweryfikuj faktyczny profil i rolę.
2. Sprawdź odczyt, zapis (dla profili zapisywalnych), fsync, rename, blokady i uprawnienia; dla read-only sprawdź odrzucenie zapisu.
3. Porównaj z balanced: przepustowość, p95 opóźnień, RSS, połączenia, WAL i opóźnienie repliki.
4. Zbadaj konkurencyjne mounty, utratę połączenia i kontrolowane zamknięcie. Dla strict sprawdź ograniczenia mmap i wymagania fod-copy.
5. Zachowaj wynik i konfigurację, przetestuj backup/restore. Zmieniaj pojedyncze ustawienia, nie uznawaj profilu za optymalny bez pomiarów.
