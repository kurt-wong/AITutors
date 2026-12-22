#!/bin/bash
set -e

# Idempotent bootstrap: create the application role and the two runtime DBs.
# Passwords come from the NAS env file; nothing secret is baked into this file.
if [ -n "${QCORE_APP_PASSWORD:-}" ]; then
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
    -v app_password="$QCORE_APP_PASSWORD" <<'SQL'
SELECT format('CREATE ROLE qcore_app LOGIN PASSWORD %L', :'app_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'qcore_app')\gexec
SELECT format('ALTER ROLE qcore_app WITH LOGIN PASSWORD %L', :'app_password')\gexec
SELECT format('CREATE DATABASE qcore_six_subject_accept_01 OWNER qcore_app')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'qcore_six_subject_accept_01')\gexec
SELECT format('CREATE DATABASE qcore_dev_test OWNER qcore_app')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'qcore_dev_test')\gexec
SQL
fi
