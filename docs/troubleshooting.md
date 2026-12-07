# FOD troubleshooting guide

[Home](../README.md) · [Polski](troubleshooting.pl.md) · [Configuration](configuration.md)

Applies to FOD source **3.4.676**, schema **44**, as of 2026-12-07.
Check your installed client version and required schema first. The example
GHCR image may be older; see [verified image versions](docker-ghcr.md).

## 1. Start with non-destructive checks

Identify the exact mount, INI, selected profile, database and endpoint.
Do not initialize, upgrade, clean, delete volumes or remove leases as a
diagnostic shortcut. Stop application writes if integrity or ownership
is uncertain. Preserve logs before restarting. Commands below use example
paths and the reference Compose service names; adapt them to your deployment.
Run filesystem commands as the affected Linux user. Never publish passwords,
connection strings, tokens, private keys or unredacted logs.

For a native installation:

```bash
uname -r
id
ls -l /dev/fuse
fod-rust-fuse --version
fusermount3 --version
findmnt -T /mnt/fod -o TARGET,SOURCE,FSTYPE,MAJ:MIN,PROPAGATION
```

For the reference Docker installation, from its Compose directory:

```bash
docker compose ps
docker compose images
docker compose logs --tail=100 fod
docker compose logs --tail=100 primary
findmnt -T /srv/fod/mount -o TARGET,SOURCE,FSTYPE,MAJ:MIN,PROPAGATION
```

A directory existing on the host does not prove that FOD is mounted.
Confirm the filesystem type and the intended FUSE identity. Do not write to
an underlying directory when the FUSE mount is absent.

## 2. Mount fails or is invisible on the host

| Symptom | Check |
| --- | --- |
| Missing /dev/fuse | Kernel FUSE support and device visibility. |
| Operation not permitted during mount | Container device access, SYS_ADMIN, host security policy and helper availability. |
| Mountpoint not empty | Inspect contents; choose a different empty directory. Never delete existing contents just to mount. |
| Mount exists only inside container | Inspect host and container mount propagation; reference setup requires rshared. |
| Unsupported kernel or helper | Check client startup version diagnostics and the actual helper used. |

Source 3.4.676 requires Linux 6.17.0 or newer; bundled libfuse3 is 3.18.3
and the startup minimum is 3.18.2. In Docker the bundled helper and library
are used, not host libfuse. Follow the [Docker requirements](docker-ghcr.md).
For the reference Compose service, compare the mount inside and outside
the container (paths can differ). Match the FUSE device identity rather than
assuming every layer is a separate filesystem.

## 3. PostgreSQL connection or role errors

Typical causes include incorrect hostname/port, DNS, firewall, TLS,
authentication, incorrect database name or conflicting environment overrides.
Check [precedence](configuration.md#precedence) and [database parameters](parameters.md).
A Compose service hostname is not normally resolvable from another host.
For TLS verify-full, check the certificate chain and hostname.

Use a separately verified connection from the same network context as FOD.
For example, with psql installed and an appropriate password prompt or
protected libpq credential file:

```bash
psql -X -h pg.example.invalid -p 5432 -U foduser -d foddbname \
  -v ON_ERROR_STOP=1 \
  -c "SELECT current_database(), current_user, pg_is_in_recovery(), current_setting('transaction_read_only'), current_setting('block_size');"
```

Replace the example hostname and credentials with the intended endpoint.
Match TLS options to the FOD connection. This query does not write data.
A writable primary must report recovery=false and transaction_read_only=off.
A physical standby should report recovery=true and read-only transactions.
The reference PostgreSQL build uses 32768-byte pages, distinct from the FOD
storage block size. Do not change server roles just to pass a mount check.
For endpoint lists, verify each candidate belongs to the same cluster and
has the expected live role. Do not combine hosts with role-specific lists.

## 4. Schema mismatch or interrupted upgrade

Use the installed administrative binary with the exact intended INI:

```bash
FOD_CONFIG=/etc/fod/fod_config.ini mkfs.fod status
```

Check the exit status, reported schema version, minimum client version,
upgrade marker and FOD ready field. A successful connection alone is not
readiness. For source 3.4.676 the required schema is 44; older clients can
have different requirements. If status fails, resolve the connection or
configuration first. If FOD ready is no, distinguish a new empty database
from an existing incompatible or partially initialized schema.

Never run init on an existing database to fix a status error. An intentional
upgrade requires a verified backup, compatible administrative binary,
schema-admin credentials, all mounts stopped on every host and no active
client sessions. An interrupted upgrade keeps its admission gate until the
supported upgrade procedure completes; do not edit the marker manually.
Ensure standby replay has caught up before admitting clients. See the
[installation guide](docker-ghcr.md) for deployment preparation.

## 5. Permission denied, read-only or busy

| Error | Interpretation and next check |
| --- | --- |
| EACCES / EPERM | Check actual UID/GID, directory ownership/mode, path traversal, ACL/SELinux and allow_other. |
| EROFS | Check actual mount role, force_read_only, degraded mode and PostgreSQL role. |
| EBUSY | A conflicting open handle, ownership, lock or incomplete whole-file copy may prevent admission. |
| ENOENT | Verify mount identity, exact path and concurrent rename/unlink; do not assume a cached name still exists. |
| ENOSPC | Check logical FOD quota, active reservations and real PostgreSQL storage capacity. |
| EIO | Investigate connection, schema, persistence, cache coherence or session/lease failure in logs. Do not treat it as successful write. |

For a responsive mount, inspect permissions as the affected user:

```bash
id
namei -l /mnt/fod
stat -c '%A %a %u:%g %n' /mnt/fod
```

Check the actual parent of the failing path as well. If the mount is
unresponsive, do not repeatedly issue stat or other filesystem requests.
Keep default_permissions enabled. Do not use chmod 777 or root access to
hide a permissions problem. allow_other permits access by other local users
subject to permissions and host policy; it does not grant write rights.
For busy operations, identify the owner and close its handles normally.
For incomplete fod-copy destinations see
[whole-file copy and recovery](architecture.md#whole-file-copy-and-recovery).
Never abandon an operation merely because a client connection failed.

## 6. Capacity and write failures

On a responsive mount:

```bash
df -h /mnt/fod
df -i /mnt/fod
```

For a specific file, compare logical size and allocated bytes:

```bash
stat -c 'size=%s blocks=%b block-unit=%B' /mnt/fod/example.bin
```

FOD's canonical payload quota is stored in PostgreSQL and enforced across
mounts. Sparse ranges and shared data objects mean logical size, attributed
allocation and unique stored payload need not agree. PostgreSQL indexes,
WAL, TOAST, dead tuples and filesystem free space also affect physical
capacity. A client INI change is not a quota migration. Check the PostgreSQL
data and WAL filesystems on the database host with the administrator.
Do not delete PostgreSQL files, WAL segments or FOD rows to reclaim space.
After ENOSPC or EIO verify the actual committed data before retrying.

## 7. Low performance

Start with the [balanced example](profiles.md) and an isolated representative
workload. Separate sequential/random reads and writes, small-file metadata
operations, and fsync latency. Compare cold and warm cache runs. Record
client RSS/CPU, PostgreSQL connections, waits, WAL and storage latency.
Do not benchmark by writing into a live application directory.

```sql
SELECT state, wait_event_type, wait_event, count(*)
FROM pg_stat_activity
WHERE datname = current_database()
GROUP BY state, wait_event_type, wait_event;
```

Run on the intended database with suitable monitoring privileges. Some
details may be unavailable to ordinary roles. Check negotiated FUSE request
sizes in startup logs, not just INI values. Tune one setting at a time:
cache, prefetch, worker count, task limits, transaction limits and payload
budget are separate. See [parameter reference](parameters.md).
Do not disable synchronous_commit, permissions or ownership controls just
to improve a benchmark. Published profile combinations are illustrative,
not benchmark-qualified.

## 8. Hung mount, database outage or lost session

Stop issuing new application I/O. Preserve FOD and database logs and inspect
the actual mount and service state. A timeout is not proof that a write
failed before commit. Do not blindly retry non-idempotent operations.
FOD can reject operations and detach a mount when ownership or session
trust is lost; the hang guard can terminate an unresponsive frontend.
Neither proves that existing descriptors or memory mappings are revoked.
Restarting a container is not a guarantee of application recovery.

Close applications and use the normal service shutdown procedure. If a
mount is busy, identify and stop users of that mount before attempting a
controlled unmount. Avoid forced/lazy unmount as routine recovery. Never
remove the underlying shared bind mount while a FOD service is running.
For Docker see [stop containers](docker-ghcr.md#stop-containers-and-retain-postgresql-data).

Before remount, confirm the authoritative primary, compatible schema,
healthy connection and absence of conflicting ownership. External HA must
fence the old primary before promotion. Do not manually delete sessions,
leases or cache watermarks. Expiry or a missing local process alone does
not prove a remote client is fenced. Obtain operator evidence and follow
the supported administrative fencing procedure if necessary. Verify
committed data and reopen application handles after recovery.

## 9. Information to collect for a support request

Include installed client/image version, kernel/helper version, redacted
configuration and selected profile, database version/page size/role,
schema status, mount identity, exact operation and errno, timestamped
relevant logs, and a minimal reproduction using disposable data. State
whether the workload uses multiple hosts, strict I/O, mmap or replication.
Redact sensitive paths, usernames, addresses and secrets as appropriate.
Do not attach raw production database dumps or private keys.

Next: [configuration profiles](profiles.md) · [parameter reference](parameters.md).

For planned protection and restore validation, see [backup and recovery](backup-recovery.md).
