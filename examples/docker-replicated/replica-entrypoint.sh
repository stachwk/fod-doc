#!/bin/sh
set -eu

: "${PGDATA:=/var/lib/postgresql/data/pgdata}"
: "${PRIMARY_HOST:=primary}"
: "${PRIMARY_PORT:=5432}"
: "${FOD_REPLICATION_USER:?FOD_REPLICATION_USER is required}"
: "${FOD_REPLICATION_PASSWORD:?FOD_REPLICATION_PASSWORD is required}"
: "${FOD_REPLICATION_SLOT:=fod_replica_1}"

if [ ! -s "${PGDATA}/PG_VERSION" ]; then
  until PGPASSWORD="${FOD_REPLICATION_PASSWORD}" pg_isready \
      -h "${PRIMARY_HOST}" -p "${PRIMARY_PORT}" \
      -U "${FOD_REPLICATION_USER}" >/dev/null 2>&1; do
    sleep 2
  done

  mkdir -p "${PGDATA}"
  # Refuse to erase unknown or partially initialized standby data.
  existing_entry=$(find "${PGDATA}" -mindepth 1 -maxdepth 1 -print -quit) || exit 2
  if [ -n "${existing_entry}" ]; then
    echo "Standby data directory is not empty and has no PG_VERSION; inspect it before retrying." >&2
    exit 2
  fi
  export PGPASSWORD="${FOD_REPLICATION_PASSWORD}"
  pg_basebackup \
    -h "${PRIMARY_HOST}" -p "${PRIMARY_PORT}" \
    -U "${FOD_REPLICATION_USER}" -D "${PGDATA}" \
    -Fp -Xs -P -S "${FOD_REPLICATION_SLOT}"
  unset PGPASSWORD

  cat >> "${PGDATA}/postgresql.auto.conf" <<EOF
primary_conninfo = 'host=${PRIMARY_HOST} port=${PRIMARY_PORT} user=${FOD_REPLICATION_USER} password=${FOD_REPLICATION_PASSWORD} application_name=${FOD_REPLICATION_SLOT}'
primary_slot_name = '${FOD_REPLICATION_SLOT}'
EOF
  touch "${PGDATA}/standby.signal"
fi

chown -R postgres:postgres /var/lib/postgresql/data
chmod 700 "${PGDATA}"
exec /usr/local/bin/docker-entrypoint.sh postgres \
  -c listen_addresses='*' \
  -c hot_standby=on \
  -c shared_preload_libraries=pg_stat_statements
