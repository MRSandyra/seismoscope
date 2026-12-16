#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv migrator_password MIGRATOR_PASSWORD
\getenv worker_password WORKER_PASSWORD
\getenv api_password API_PASSWORD
SELECT format('CREATE ROLE seismo_migrator LOGIN PASSWORD %L', :'migrator_password') WHERE NOT EXISTS(SELECT FROM pg_roles WHERE rolname='seismo_migrator') \gexec
SELECT format('CREATE ROLE seismo_worker LOGIN PASSWORD %L', :'worker_password') WHERE NOT EXISTS(SELECT FROM pg_roles WHERE rolname='seismo_worker') \gexec
SELECT format('CREATE ROLE seismo_api LOGIN PASSWORD %L', :'api_password') WHERE NOT EXISTS(SELECT FROM pg_roles WHERE rolname='seismo_api') \gexec
GRANT CONNECT ON DATABASE seismoscope TO seismo_migrator,seismo_worker,seismo_api;
GRANT USAGE,CREATE ON SCHEMA public TO seismo_migrator;
GRANT USAGE ON SCHEMA public TO seismo_worker,seismo_api;
ALTER DEFAULT PRIVILEGES FOR ROLE seismo_migrator IN SCHEMA public GRANT SELECT ON TABLES TO seismo_api;
ALTER DEFAULT PRIVILEGES FOR ROLE seismo_migrator IN SCHEMA public GRANT SELECT,INSERT,UPDATE,DELETE ON TABLES TO seismo_worker;
ALTER DEFAULT PRIVILEGES FOR ROLE seismo_migrator IN SCHEMA public GRANT USAGE,SELECT ON SEQUENCES TO seismo_worker;
ALTER ROLE seismo_api SET default_transaction_read_only=on;
SQL
