# FOD backup and recovery

[Home](../README.md) · [Polski](backup-recovery.pl.md) · [Troubleshooting](troubleshooting.md)

Applies to FOD source **3.4.676**, schema **44**, checked 2026-12-07.
PostgreSQL examples follow version 18 documentation and the reference 32 KiB
page-size deployment. Check installed versions and schema compatibility;
published client images can lag behind source. These are PostgreSQL-based
operational procedures, not a separately validated FOD backup product.
Test recovery before relying on them.

## 1. What must be protected

FOD stores persistent file contents, namespace, metadata, ownership and
shared-object relationships in PostgreSQL. Back up the entire FOD database,
not just payload tables or the mounted directory. Preserve required roles,
privileges, extensions, tablespaces, database settings, schema version,
client image/build identity, deployment configuration and TLS material.
Protect secrets separately with restricted access. Include external source
collections referenced by indexer metadata where needed; an index is not
a backup of external files.

A database snapshot covers committed state, not dirty kernel or FOD buffers.
An online PostgreSQL backup can be transaction-consistent without being
application-consistent. For a planned recovery point, stop new application
writes on every host, complete copies/imports, check application fsync and
close results, and shut down all mounts normally. Verify no active clients
or schema upgrade. Do not equate an unmount request or expired lease with
proof that all writers have stopped. Keep application databases consistent
with the filesystem where the application depends on both.

## 2. Choose a method

| Method | Scope | Recovery point |
| --- | --- | --- |
| pg_dump + globals | Logical database and separate cluster globals | Dump snapshot |
| pg_basebackup | Entire PostgreSQL cluster | Consistent physical backup with required WAL |
| Base backup + continuous WAL archiving | Entire cluster | Selected reachable point in time |
| File export from FOD mount | Selected file contents and supported attributes | Supplementary export, not a full database backup |

Choose recovery point objective (RPO: tolerable data loss) and recovery time
objective (RTO: tolerable outage). Measure backup duration and restore time.
Replication is not a backup: unwanted changes can replicate. Keep encrypted,
access-controlled, independently stored copies and at least one protected
offline or immutable copy. Retain all WAL needed by retained base backups
and recovery targets. Monitor capacity, failures and backup age.

## 3. Logical backup

The example uses a dedicated backup role with privileges to read all required
objects and export globals (a DBA may need to perform the globals step
separately). Use a protected libpq password file or interactive authentication
and a trusted CA. Replace example hosts, roles and paths. Use compatible
PostgreSQL tools; pg_dump cannot dump a newer server major version than its
own. Coordinate global role changes and database settings with the dump.
Record database encoding, locale, collation, ownership and per-database/role
settings separately, especially when restoring under a different name.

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

Do not accept a directory as a successful backup merely because it exists.
Every command must succeed; keep failed attempts separate. The globals file
can contain password verifiers and other sensitive information. The archive
listing and checksums are preliminary checks, not a restore test.

## 4. Logical restore into an isolated database

Provision a separate PostgreSQL server with compatible FOD requirements
(including the reference 32 KiB PostgreSQL page size), required extensions,
encoding/locale and sufficient capacity. Deny production clients access.
Review globals.sql as privileged executable SQL; prepare required roles,
owners, grants and tablespaces explicitly. Do not blindly replay globals
into a running shared cluster or suppress ownership errors. Use a trusted
backup; restoring an archive can execute source-defined code.

The following example assumes the target has matching database defaults and
required roles, and that fod_restore_test does not exist. Verify the isolated
server identity independently, not only its hostname or database name.
The operator needs creation and restore privileges. For databases requiring
different locale/encoding, specify those when creating the empty database.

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

A failed restore is not a ready filesystem. Investigate before retrying;
use a newly approved empty target. Do not run mkfs.fod init, clean, upgrade
or pg_restore --clean to fix a restore failure. Restore database-level
settings and privileges appropriate to the new database name. Preserve
object ownership and security-definer semantics. The example uses a single
restore transaction for fail-closed behavior; large installations may need
a separately tested parallel procedure.

## 5. Physical base backup

Use matching PostgreSQL tools and a replication-authorized account, with
pg_hba.conf and TLS configured by the administrator. The example assumes
no external tablespaces; otherwise plan explicit tablespace mappings to
separate empty destinations before running plain-format backup. Ensure
sufficient disk space and WAL streaming capacity.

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

Physical backup is cluster-wide. Recover with a compatible PostgreSQL major
version, architecture and build format, including page/WAL block sizes.
Do not start a 32 KiB cluster with stock 8 KiB binaries. Preserve required
external configuration and tablespace contents; do not copy live PGDATA
with ordinary cp or rsync as a substitute for a consistent backup.
pg_verifybackup checks the manifest and required WAL, not every possible
application-level failure. Keep the original backup unchanged; restore a
working copy to a separate, stopped server with isolated paths and ports.
Review inherited archive, replication and connection settings before start.

## 6. Continuous WAL archiving and PITR

For recovery between base backups, configure PostgreSQL with wal_level at
least replica, archive_mode enabled and a reliable archive_command or
archive_library. The archive destination must survive loss of the primary.
Use an established backup tool or a tested archive implementation that
does not overwrite different WAL content and returns success only after
durable storage. Monitor pg_stat_archiver, archive delays, retained WAL
and disk space. Never delete pg_wal manually or remove WAL still needed
for a retained backup.

For PITR, select a verified base backup preceding the desired target and
the complete WAL chain on the correct timeline. Restore into an isolated
server; configure restore_command, target and timeline deliberately.
Illustrative configuration for an administrator-managed local archive:

```ini
# Example only: configure on a separate recovery server.
restore_command = 'cp /secure/wal-archive/%f %p'
recovery_target_time = '2026-12-01 10:15:00+00'
recovery_target_action = 'pause'
```

The timestamp is a placeholder, not a recommended recovery point. Create
recovery.signal in the restored working data directory while PostgreSQL
is stopped. Review standby.signal, primary_conninfo, tablespace links and
inherited settings so recovery cannot reconnect to production or write
into its paths or archive. Start the compatible server, verify it reaches
the requested target and inspect recovered state while paused (hot standby
must permit read-only queries). Missing WAL or an unreachable target is a
failure, not successful recovery. Complete recovery only after explicit
approval; PostgreSQL recovery_target_action=pause is not permanent
write protection. Never promote an isolated recovery server into production
without a separate cutover plan and fencing.

## 7. Validate the restored FOD filesystem

1. Confirm isolated endpoint identity, PostgreSQL version, block size, role
   and schema. Use the compatible client and a separate protected INI pointing
   only at the restored database. Check environment overrides and endpoint lists.
2. Run `FOD_CONFIG=/etc/fod/fod-restore.ini mkfs.fod status` with that INI.
   Require successful status, compatible schema/minimum client version and
   no upgrade in progress. Do not initialize restored data.
3. Inspect copied session/lease/cache state and unfinished copy/import work.
   A backup can contain historical ownership records. Never manually clear
   these or impersonate a live owner. If admission is blocked, follow the
   supported fencing/recovery procedure with real external isolation evidence.
4. Only after admission checks, mount the recovered filesystem read-only
   using a compatible client. Verify paths, file hashes against independent
   known-good references, sizes, UID/GID, permissions, hardlinks, symlinks,
   sparse files and capacity. A read-only mount is not proof of zero database
   control-plane writes; use only the isolated restored instance.
5. On a disposable restored copy, test writes, fsync, rename, concurrent
   ownership and clean unmount. Validate application data consistency,
   incomplete copy recovery and any required external indexed sources.
6. Record measured RPO/RTO, restore errors and acceptance results. Keep the
   original backup until validation and retention requirements are met.

## 8. Production cutover and retention

Recovery validation does not authorize cutover. Stop all production clients,
fence old writable servers, verify one authoritative primary, review roles,
credentials and endpoint routing, and explicitly approve the selected
recovery point. Reconnect clients with new handles and verify application
state. Preserve the old instance and original backups according to policy.
Never allow two independent writable copies to serve the same FOD clients.

Schedule recurring backup checks and periodic full restore drills. Monitor
backup freshness, archive failures, recovery chain completeness, available
space and credential expiration. Repeat validation after FOD schema,
PostgreSQL version/build, storage or HA changes. A successful dump or
replication health check alone does not demonstrate recoverability.

## PostgreSQL references

- [PostgreSQL 18: Backup and Restore](https://www.postgresql.org/docs/18/backup.html)
- [pg_dump](https://www.postgresql.org/docs/18/app-pgdump.html), [pg_dumpall](https://www.postgresql.org/docs/18/app-pg-dumpall.html), [pg_restore](https://www.postgresql.org/docs/18/app-pgrestore.html)
- [pg_basebackup](https://www.postgresql.org/docs/18/app-pgbasebackup.html), [pg_verifybackup](https://www.postgresql.org/docs/18/app-pgverifybackup.html)
- [Continuous archiving and PITR](https://www.postgresql.org/docs/18/continuous-archiving.html), [WAL settings](https://www.postgresql.org/docs/18/runtime-config-wal.html)

