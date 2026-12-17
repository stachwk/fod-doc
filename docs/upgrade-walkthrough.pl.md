# Aktualizacja FOD krok po kroku — kontrolowana procedura

[Instalacja](first-install.pl.md) · [Szczegóły migracji](upgrades.pl.md) · [Kopie zapasowe](backup-recovery.pl.md) · [English](upgrade-walkthrough.md)

**Cel:** przeprowadzić użytkownika przez przygotowanie, próbę, zatrzymanie, aktualizację i odbiór istniejącej instalacji FOD. **Nie uruchamiaj na produkcji bez wcześniejszej próby na odtworzonej kopii.** Polecenia dotyczą przykładowego wdrożenia Compose z `/opt/fod/compose.yaml`; dla instalacji natywnej użyj odpowiedniej procedury z [dokumentacji migracji](upgrades.pl.md). Ta instrukcja **nie została jeszcze przetestowana end-to-end na aktualizowanej instalacji**.

## 1. Rozpoznaj rodzaj aktualizacji

Rozdziel: aktualizację samego klienta FOD, migrację schematu, aktualizację PostgreSQL i zmianę geometrii danych. **Nie łącz tych operacji automatycznie.** Nie zakładaj zgodności mieszanych wersji ani możliwości downgrade. Wydanie docelowe musi być oficjalnie dostępne i zgodne z wersją schematu oraz PostgreSQL. Przykładowy `fod-init` służy wyłącznie do **pierwszej inicjalizacji**, nigdy do aktualizacji.

## 2. Inwentaryzacja — bez zmian w systemie

```bash
cd /opt/fod || exit 1
sudo docker compose ps
sudo docker compose images
sudo docker compose config --services
sudo docker compose exec -T primary psql -X -U foduser -d foddbname -Atqc 'SHOW server_version'
sudo docker compose exec -T primary psql -X -U foduser -d foddbname -Atqc 'SHOW block_size'
sudo docker compose exec -T primary psql -X -U foduser -d foddbname -Atqc 'SELECT pg_is_in_recovery()'
```

**Oczekiwany wynik:** znane wersje, rozmiar strony PostgreSQL (dla referencyjnego obrazu 32768), `pg_is_in_recovery()=f` na autorytatywnym primary. Zapisz tagi **i digesty** aktualnych obrazów, wersję schematu i minimalną wersję klienta z `mkfs.fod status`, stan wszystkich hostów oraz skuteczne ustawienia INI. Nie ujawniaj haseł w raportach. Jeśli primary nie jest jednoznaczny, **STOP**.

## 3. Kopia, odtworzenie i próba

Wykonaj spójną kopię bazy **wraz z rolami, konfiguracją, wymaganymi WAL i danymi**, zgodnie z [procedurą backup/restore](backup-recovery.pl.md). **Odtwórz ją do odizolowanego środowiska**, sprawdź integralność i przećwicz dokładnie planowaną aktualizację oraz rollback. Sam sukces `pg_dump` albo kopiowania wolumenu nie jest dowodem możliwości odtworzenia.

**Warunek GO:** udany restore, potwierdzona zgodność docelowych obrazów, wystarczająca przestrzeń, zaplanowane okno serwisowe i lista wszystkich klientów FOD. Jeśli nie — **STOP**.

## 4. Zatrzymaj wszystkie zapisy i klientów

Zatrzymaj aplikacje korzystające z FOD, zakończ otwarte operacje, opróżnij bufory, zamknij deskryptory i odmontuj FOD **na każdym hoście**. Wyłącz automatyczne remounty i restarty. Na hoście referencyjnego Compose:

```bash
cd /opt/fod || exit 1
sudo docker compose stop fod
sudo docker compose ps
```

**Oczekiwany wynik:** kontener klienta zatrzymany. To **nie potwierdza** zatrzymania pozostałych hostów. Zweryfikuj brak aktywnych sesji i konfliktów własności po stronie autorytatywnego PostgreSQL; samo wygaśnięcie lease nie jest fencingiem. Przed jakąkolwiek zmianą bazy wykonaj końcową chronioną kopię.

## 5. Zmień wyłącznie zatwierdzony komponent

Zachowaj kopie `.env`, `fod.ini`, pliku Compose i digesty starych obrazów w chronionym miejscu. Zmień w `.env` tylko `FOD_CLIENT_IMAGE` na **uprzednio zweryfikowany tag/digest docelowego klienta**; nie zmieniaj `POSTGRES_IMAGE` w tym samym kroku. Przed uruchomieniem porównaj parametry nowej wersji, w tym ustawienia FUSE — jawna konfiguracja jednego wątku jest niedozwolona od 3.5.21.

```bash
cd /opt/fod || exit 1
sudoedit .env
sudo docker compose config --quiet
sudo docker compose pull fod
```

**Oczekiwany wynik:** poprawna konfiguracja, dostępny docelowy obraz. Samo pobranie obrazu **nie aktualizuje schematu**.

## 6. Sprawdź, czy potrzebna jest migracja schematu

Przy zatrzymanych wszystkich klientach uruchom **zgodne docelowe** narzędzie `mkfs.fod status` w kontrolowanym środowisku administracyjnym. Porównaj stan schematu i minimalną wersję klienta z wymaganiami wydania.

Jeżeli wydanie wymaga `mkfs.fod upgrade`, **nie uruchamiaj `fod-init`**. Zastosuj procedurę z [rozdziału aktualizacji schematu](upgrades.pl.md#3-aktualizacja-klienta-i-schematu), wyłącznie raz na autorytatywnym primary, po zweryfikowaniu sposobu bezpiecznego podania hasła administratora. Nie wstawiaj rzeczywistego hasła do historii terminala ani argumentów poleceń bez oceny ryzyka.

**STOP:** błąd migracji, niekompletny schemat, zły primary, aktywne sesje, nieznana minimalna wersja klienta. Nie próbuj naprawiać tego przez `init`, usuwanie wolumenu lub ręczną edycję tabel.

## 7. Kontrolowany start i test odbiorczy

Dopiero po potwierdzeniu zgodności schematu, uprawnień i wersji klienta:

```bash
cd /opt/fod || exit 1
sudo docker compose up -d fod
sudo docker compose ps
sudo docker compose logs --tail=100 fod
findmnt -T /srv/fod/mount -o TARGET,SOURCE,FSTYPE,PROPAGATION
sudo docker exec fod-client grep ' /mnt/fod ' /proc/mounts
```

**Oczekiwany wynik:** klient zdrowy, właściwe montowanie FUSE widoczne na hoście i w kontenerze, bez błędów inicjalizacji. Wykonaj test zapisu/odczytu/**fsync** na jednorazowych danych i porównaj wcześniej zapisane sumy oraz metadane rzeczywistych plików. Sprawdź `rename`, `unlink`, uprawnienia i zachowanie wielu hostów zgodnie z zastosowaniem. Dopiero wtedy etapami wznów pozostałe klienty i aplikacje.

## 8. Błędy, rollback i kryterium zakończenia

**Przed zmianą schematu** powrót do poprzedniego obrazu klienta może być możliwy, jeśli zgodność została potwierdzona. **Po zmianie schematu** nie zakładaj, że stary klient zadziała. Konserwatywny rollback to odtworzenie zweryfikowanej kopii i zgodnych starych obrazów w izolacji, z kontrolowanym przełączeniem i fencingiem. Nie dopuszczaj równoległych zapisów do starej i nowej bazy. Dane zapisane po migracji mogą zostać utracone przy odtworzeniu starego backupu.

**PASS** dopiero po: prawidłowym statusie schematu, montowaniu, testach danych i metadanych, braku nieoczekiwanych błędów oraz sprawdzeniu wszystkich klientów. W razie niepowodzenia pozostaw system zatrzymany i postępuj według [pełnej procedury aktualizacji](upgrades.pl.md).

**Osobno:** aktualizacja PostgreSQL minor/major i zmiana 32 KiB geometrii wymagają niezależnej próby migracji; **nie** zmieniaj obrazu PostgreSQL ani nie podłączaj starego katalogu danych do innego major/builda w ramach powyższych poleceń.
