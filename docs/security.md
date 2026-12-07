# Security and hardening

[Home](../README.md) · [Polski](security.pl.md) · [Monitoring](monitoring.md)

Baseline: FOD source 3.4.676, schema 44. Verify the installed release and its
schema compatibility. This is deployment guidance, not a security certification.

## 1. Trust boundaries and database roles

PostgreSQL is the authority for shared filesystem coordination. Linux and
FUSE enforce local access rules. Direct SQL access to FOD storage can bypass
filesystem permission checks and coordination. Treat database credentials,
mount hosts and their administrators as trusted infrastructure; do not offer
untrusted tenants unrestricted SQL access or assume that a shared mount is
a tenant isolation boundary.

Separate cluster administration, schema initialization/upgrades, runtime,
replication, backup and monitoring identities. Use only required privileges;
runtime should not need cluster-wide superuser, CREATEROLE, CREATEDB,
REPLICATION or BYPASSRLS attributes in a hardened deployment. Exact object
grants and function execution privileges must be validated against the
installed release; this guide does not prescribe an untested GRANT script.
Preserve ownership and security-definer semantics. Validate all required
operations with a restricted runtime account before production.

The supplied Compose examples are isolated demonstration deployments, not
least-privilege production templates. They reuse POSTGRES_USER and
POSTGRES_PASSWORD for database initialization and runtime; a bootstrap
POSTGRES_USER may be a superuser. Database services still receive .env, including administrative credentials,
and use local trust authentication. FOD runtime and init services receive
only the explicitly configured connection environment; init also receives
the schema administrator secret as a command argument.
Separate service-specific credentials, restrict local socket access and
replace trust with suitable authentication after adapting health checks.
Do not merely revoke privileges from a live installation without testing.

Inspect roles and the actual authenticated identity:

```sql
SELECT current_user, session_user;
SELECT rolname, rolsuper, rolcreatedb, rolcreaterole,
       rolreplication, rolbypassrls
FROM pg_roles WHERE rolcanlogin;
```

## 2. Network access and TLS

Keep PostgreSQL on private networks; allow only intended client, backup and
replication hosts. The example published ports bind to loopback. Docker
published ports require effective host/network firewall verification.
For remote connections configure server TLS and certificate validation:

```ini
[database]
host = pg-primary.example.net
port = 5432
dbname = foddbname
user = fod_runtime
sslmode = verify-full
sslrootcert = /etc/fod/tls/ca.crt
```

Example only: provision the runtime role and grants first, replace the DNS
name, and mount the CA file read-only at the path visible to FOD. Every
candidate endpoint must match its certificate and belong to the intended
cluster. Optional sslcert and sslkey support client certificates; protect
the private key. require encrypts connections but is not a substitute for
explicit verify-full identity verification. Check INI/environment precedence.

Example pg_hba.conf fragment for one client and one physical standby
(documentation-only IP addresses; replace with actual addresses and roles):

```text
hostssl foddbname fod_runtime 192.0.2.10/32 scram-sha-256
hostssl replication fod_repl 192.0.2.20/32 scram-sha-256
```

These rules are not a complete HBA file. Preserve tested administrator and
local access, review first-match order and remove overlapping permissive
rules, including non-TLS rules for the restricted clients. Configure
password_encryption=scram-sha-256 and provision compatible password verifiers.
Reload HBA through the approved procedure and test allowed and denied
connections, retaining an administrator recovery path. On the actual
connection check:

```sql
SELECT ssl, version, cipher FROM pg_stat_ssl
WHERE pid = pg_backend_pid();
```

TLS usage alone does not demonstrate hostname verification; test an
incorrect hostname and an untrusted CA in isolation.

## 3. Secrets and containers

Keep INI, .env, private keys, backups and logs accessible only to intended
identities; use mode 0600 for secret files where appropriate. Never commit
credentials or include them in support output. Environment variables and
command arguments can be exposed through container inspection, process
inspection and diagnostic logs. The example init command includes a schema
administrator password; restrict access during initialization. Adapt secret
delivery to a mechanism tested with the installed client; do not assume
Docker secrets or a _FILE variable is automatically supported. Rotate
credentials using a coordinated reconnect plan across clients.

The reference rootful Docker deployment uses /dev/fuse, SYS_ADMIN and
rshared propagation. SYS_ADMIN is broad; apparmor=unconfined weakens
isolation. Prefer a dedicated trusted host or VM and a narrower tested
AppArmor profile. Do not grant privileged mode, host Docker socket access,
unnecessary devices, host root mounts or writable host-wide fusectl access.
Keep bind mounts narrowly scoped and configuration read-only. Docker group
membership is root-equivalent. Validate image provenance and record exact
image digests; do not infer signatures or attestations from a tag.

## 4. FUSE permissions and multi-host safety

Keep default_permissions=true and allow_other=false unless other local
users need access. Enable allow_other only with deliberate permission
design and tests under actual UID/GID identities on every host. Align
numeric IDs across hosts. Keep SELinux/AppArmor protections where compatible;
enable ACL/SELinux integration only after validating the installed client,
mount options and host policy. The reference Compose command explicitly
disables FOD SELinux and ACL integration; it is not proof of enforcement.
Consider nosuid/nodev/noexec according to application requirements and verify
effective mount flags and behavior; these are not claimed FOD INI keys.

Use force_read_only for deliberately read-only mounts where appropriate,
but do not treat it as a database authorization boundary. Test denied
writes, traversal, rename and access from unauthorized users. Never disable
permission checks or ownership controls for speed.

Keep postgres_lease for shared POSIX locks on writable mounts. Read-only mounts use local memory locks; do not rely on them for distributed writer coordination. Use one authoritative PostgreSQL
primary; external HA must fence the old writer before promotion. Endpoint
routing is not consensus or fencing. Lease expiry does not establish host
isolation. Never delete ownership records as a recovery shortcut. Stop
new writes when authority is uncertain; follow the recovery guide.

## 5. Data protection and production checklist

TLS protects transport, not data at rest. Use storage encryption and
protected backups as required, including WAL, tablespaces, temporary files,
swap and backup copies; manage encryption keys separately. Restrict direct
database access and audit administrative changes without logging secrets.
Monitor security updates for Linux, FUSE, PostgreSQL, container runtime and
FOD dependencies; test upgrades and restores before production changes.

- [ ] Runtime privileges and distinct service credentials validated.
- [ ] Network allowlist, SCRAM and TLS identity checks tested.
- [ ] Unauthorized filesystem and database access denied.
- [ ] Container devices, capabilities, mount propagation and profiles reviewed.
- [ ] Schema compatibility and exact image identity verified.
- [ ] Backup restore, fencing and credential rotation rehearsed.
- [ ] Monitoring, incident response and security update ownership assigned.

See [configuration](configuration.md), [installation](docker-ghcr.md),
[backup and recovery](backup-recovery.md) and [monitoring](monitoring.md).
PostgreSQL references: [HBA](https://www.postgresql.org/docs/18/auth-pg-hba-conf.html),
[TLS](https://www.postgresql.org/docs/18/libpq-ssl.html).
