# Upgrades and migrations

[Home](../README.md) · [Polski](upgrades.pl.md) · [Backup and recovery](backup-recovery.md)

Baseline: FOD source 3.4.676, schema 44. Verify the installed and target
releases independently. The latest published client image is 3.5.28 (schema
contract 44); image-only preflight passed. The 3.5.27 client passed a controlled
mounted restart and SHA-256 persistence check. With 3.5.28, two-host checks covered FUSE writes, reads and rejection of writes on a `readonly` mount (EROFS).
This does not establish mixed-version compatibility. Since 3.5.21,
replace explicit single-worker FUSE configurations before upgrading.

Source builds from FOD 3.5.103 require schema 45. A fresh initialization
creates the complete session and lock schema. For an existing schema 44
filesystem, use the matching target administrative tool to run the offline
upgrade in section 3, including when a previous read-write mount already
created the runtime objects. Qualify the actual primary, any proxies and
every failover candidate before returning clients to service.

## 1. Identify the change

| Change | Required action |
| --- | --- |
| FOD client update | Check supported schema, minimum client version, kernel, FUSE and configuration. |
| FOD schema upgrade | Explicit administrative upgrade on the authoritative primary, with all clients stopped. |
| PostgreSQL minor update | Follow the vendor procedure; preserve build geometry and extensions. |
| PostgreSQL major upgrade | Rehearse a supported cluster migration and standby rebuild. |
| FOD storage block size | Separate data-format migration into a new filesystem; not a runtime setting. |
| PostgreSQL page size (BLCKSZ) | Separate physical-format change; requires a logical migration and compatibility validation. |

A client image pull does not upgrade the schema. A schema upgrade may raise
the minimum client version even when the schema number does not change.
Do not assume rolling mixed-version operation or downgrade compatibility.
Perform one kind of change at a time where feasible.

## 2. Inventory and rehearsal

Record exact installed and target client/admin builds or image digests,
schema status, minimum client version, effective INI and environment,
PostgreSQL version, page size, WAL geometry, extensions, roles, endpoints,
replication state and all mount hosts. Record the persisted FOD block size
and quota separately. Review changes in defaults and configuration precedence.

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

Adapt paths and verify the actual endpoint. Take a consistent backup of the
complete required state, including roles and configuration, and restore it
in an isolated environment. Rehearse the exact target upgrade there, measure
duration and storage requirements, and record acceptance tests and rollback
steps. See [backup and recovery](backup-recovery.md).

## 3. Client and schema upgrade

1. Schedule a maintenance window, stop application writes, finish or safely
   resolve pending copy/import work, flush and close handles normally.
2. Stop all mounts and other FOD writers on every host; disable automatic
   restarts and remounts. Confirm no active client sessions and no conflicting
   ownership. A lease timeout is not proof of fencing.
3. Confirm the authoritative writable primary and create the final protected
   pre-upgrade backup. Keep old binaries/images and configuration.
4. Stage the verified target client and matching administrative binary on
   every relevant host. Compare effective configuration; do not start mounts.
5. Check status with the target administrative binary. A pending migration
   is expected before an intentional upgrade; an unexplained incomplete
   schema, wrong endpoint or upgrade marker is a stop condition.
6. If the release requires an upgrade (including a minimum-client-version
   change), invoke the supported administrative action once on the selected
   database. The source baseline accepts the following syntax:

```bash
# Example only: replace placeholder using an approved secret-handling procedure.
FOD_CONFIG=/etc/fod/fod_config.ini mkfs.fod upgrade --schema-admin-password '<SCHEMA_ADMIN_SECRET>'
```

The schema administrator secret is distinct from PostgreSQL login privileges.
The connection also needs the required database DDL and object permissions.
The baseline CLI accepts the secret as an argument, which may expose it to
process inspection or shell history; use a restricted maintenance context,
avoid recording the command with the actual secret and disable tracing.
Do not publish the secret. Check the target binary help and exit status.
For Compose, use the matching target administrative image and verified
configuration; the supplied init service is not an upgrade procedure.

The upgrade serializes administrative upgrades, checks active sessions,
sets an admission gate and updates the minimum client version. Migrations
and final privilege handling are not guaranteed to be one atomic operation.
A nonzero exit is NO-GO even if a subsequent status looks ready. Preserve
logs and investigate; do not manually clear the marker, lower the client
floor, edit migration records, run clean/init, or admit clients after a failure.
Rehearse any recovery/retry on an isolated copy before applying it.

7. Require successful upgrade exit (if invoked), successful target status,
   expected schema and client floor, no upgrade in progress, and FOD ready.
   Verify runtime privileges and wait for required standby replay.
8. Start one target client in a controlled environment and validate it,
   then admit other compatible hosts in stages. Reopen application handles;
   old descriptors are not restored by remounting.

## 4. PostgreSQL upgrades

For a minor update follow the PostgreSQL release notes and image/build
provider instructions. For major versions, evaluate logical dump/restore
or pg_upgrade with the exact source and target binaries, extensions,
architecture and supported physical format. Run pg_upgrade --check before
choosing that method; a check is not a full migration rehearsal.
The reference custom PostgreSQL build uses 32 KiB pages. A standard 8 KiB
build cannot directly open that data directory or serve as its physical
standby. Do not mount an old data volume under a different major version
and assume conversion. Physical backup/replication requires compatible
formats; rebuild or migrate standbys using a tested version-specific plan.
Logical dump/restore does not guarantee FOD support for the target build:
validate extensions, privileges, schema, data and performance.

## 5. Storage geometry

FOD block size is persisted at initialization (new default 32768 bytes);
PostgreSQL block_size describes database pages, not FOD blocks. Changing
one does not change the other. A schema upgrade does not rewrite FOD blocks.
Do not modify the stored block-size value in place. If a change is needed,
prepare a separate new FOD filesystem with supported geometry and perform
a validated file-level or explicitly supported format migration. Account
for hardlinks, sparse files, ownership, permissions, timestamps, supported
ACL/xattrs, quota and data-object sharing; plain file copies may not preserve
all metadata or internal identities. Validate required semantics and capacity
before cutover. No automatic reblock tool is claimed.

## 6. Acceptance and rollback

| GO only when | NO-GO examples |
| --- | --- |
| Target schema and client floor match all admitted clients | Wrong schema, failed upgrade or unsupported mixed versions |
| Single authoritative primary; required replicas caught up | Unfenced old primary, unknown ownership, missing required replica |
| Verified backup and restore, enough space and time | Unverified restore or insufficient resources |
| File content and metadata checks pass | Checksum, permissions, sparse/hardlink or quota discrepancy |
| Controlled write/fsync/read/rename/unlink and multi-host conflict tests pass | Unexpected EIO, EROFS, EBUSY, stale data or lost writes |

Run mutation tests on disposable data; compare known checksums and metadata,
exercise required application and copy/recovery workflows, monitor errors,
latency, WAL and resource use. Record all results. Production writes resume
only after explicit approval.

Before any database change, reverting only the client may be possible if
compatibility is verified. After a schema or format change, do not assume
that an older image can mount the upgraded database. The conservative
rollback is restoring the verified pre-change state with compatible old
binaries/configuration into an isolated target and conducting a fenced
cutover. Prevent concurrent writers on both targets. Preserve the failed
target for investigation. Once new production writes have been accepted,
restoring the earlier backup can lose them; reconcile or explicitly accept
that loss before rollback. Record recovery point and outage implications.

See [monitoring](monitoring.md), [security](security.md) and
[troubleshooting](troubleshooting.md).
PostgreSQL references: [upgrading](https://www.postgresql.org/docs/18/upgrading.html),
[pg_upgrade](https://www.postgresql.org/docs/18/pgupgrade.html).
