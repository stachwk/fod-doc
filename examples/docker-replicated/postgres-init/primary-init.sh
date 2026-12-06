#!/bin/sh
set -eu

: "${POSTGRES_USER:?POSTGRES_USER is required}"
: "${POSTGRES_DB:?POSTGRES_DB is required}"
: "${FOD_REPLICATION_USER:?FOD_REPLICATION_USER is required}"
: "${FOD_REPLICATION_PASSWORD:?FOD_REPLICATION_PASSWORD is required}"

case "${FOD_REPLICATION_USER}" in
  ''|*[!A-Za-z0-9_]*)
    echo "FOD_REPLICATION_USER must contain only letters, digits and underscore" >&2
    exit 2
    ;;
esac

psql -v ON_ERROR_STOP=1 \
  --username "${POSTGRES_USER}" \
  --dbname "${POSTGRES_DB}" \
  --set=repl_user="${FOD_REPLICATION_USER}" \
  --set=repl_password="${FOD_REPLICATION_PASSWORD}" <<'SQL'
SELECT format('CREATE ROLE %I WITH REPLICATION LOGIN PASSWORD %L', :'repl_user', :'repl_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'repl_user')
\gexec
SELECT format('ALTER ROLE %I WITH REPLICATION LOGIN PASSWORD %L', :'repl_user', :'repl_password')
\gexec
SELECT pg_create_physical_replication_slot('fod_replica_1')
WHERE NOT EXISTS (SELECT 1 FROM pg_replication_slots WHERE slot_name = 'fod_replica_1');
SQL

printf '%s\n' \
  "host replication ${FOD_REPLICATION_USER} 172.30.0.0/16 scram-sha-256" \
  >> "${PGDATA}/pg_hba.conf"
