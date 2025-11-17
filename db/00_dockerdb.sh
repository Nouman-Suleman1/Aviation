#!/bin/bash

# This will ensure we create the DB as necessary.
#psql -U postgres -tc "SELECT 1 FROM pg_database WHERE datname = '$DB_NAME'" | grep -q 1 || psql -U postgres -c "CREATE DATABASE $DB_NAME"
#
#psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" <<-EOSQL
#    DROP ROLE IF EXISTS $DB_USER;
#    CREATE USER $DB_USER WITH PASSWORD '$DB_PASS' CREATEDB;
#    GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;
#EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE USER postgres;
    CREATE USER dev;
    CREATE DATABASE docker;
    GRANT ALL PRIVILEGES ON SCHEMA public TO postgres;
EOSQL
