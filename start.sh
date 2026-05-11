#!/bin/bash
set -e

export DATABASE_NAME="${DATABASE_NAME:-schedule_db}"
export DATABASE_USER="${DATABASE_USER:-schedule_user}"
export DATABASE_PASSWORD="${DATABASE_PASSWORD:-schedule_pass}"
export DATABASE_HOST="${DATABASE_HOST:-127.0.0.1}"
export DATABASE_PORT="${DATABASE_PORT:-5432}"
export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-localhost,127.0.0.1,0.0.0.0}"
export DJANGO_DEBUG="${DJANGO_DEBUG:-True}"

echo "Checking PostgreSQL data directory..."
if [ ! -f /var/lib/postgresql/data/PG_VERSION ]; then
    echo "Initializing PostgreSQL database cluster..."
    mkdir -p /var/lib/postgresql/data
    chown -R postgres:postgres /var/lib/postgresql/data
    su postgres -c "/usr/lib/postgresql/15/bin/initdb -D /var/lib/postgresql/data"
    echo "host all all 0.0.0.0/0 md5" >> /var/lib/postgresql/data/pg_hba.conf
    echo "listen_addresses='*'" >> /var/lib/postgresql/data/postgresql.conf
fi

echo "Starting PostgreSQL..."
mkdir -p /var/log/postgresql
chown postgres:postgres /var/log/postgresql
su postgres -c "/usr/lib/postgresql/15/bin/pg_ctl -D /var/lib/postgresql/data -l /var/log/postgresql/postgresql.log start"

echo "Waiting for PostgreSQL to be ready..."
for i in {1..30}; do
    if su postgres -c "pg_isready -q"; then
        echo "PostgreSQL is ready!"
        break
    fi
    if [ "$i" -eq 30 ]; then
        echo "PostgreSQL failed to start"
        cat /var/log/postgresql/postgresql.log 2>/dev/null || echo "No log file found"
        exit 1
    fi
    sleep 1
done

echo "Creating database and user..."
su - postgres -c "psql -c \"CREATE USER schedule_user WITH PASSWORD 'schedule_pass';\"" 2>/dev/null || true
su - postgres -c "psql -c \"CREATE DATABASE schedule_db OWNER schedule_user;\"" 2>/dev/null || true
su - postgres -c "psql -c \"ALTER ROLE schedule_user CREATEDB;\"" 2>/dev/null || true

echo "Running Django migrations..."
cd /app
python3 manage.py migrate --noinput

echo "Seeding initial data..."
python3 manage.py seed_data

echo "Collecting static files..."
python3 manage.py collectstatic --noinput 2>/dev/null || true

cd /app
git add staticfiles/
git commit -m "Add staticfiles" 2>/dev/null || true

echo "Starting Django development server on 0.0.0.0:8000..."
exec python3 manage.py runserver 0.0.0.0:8000
