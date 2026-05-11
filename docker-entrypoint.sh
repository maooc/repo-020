#!/bin/bash
set -e

echo "Starting PostgreSQL..."
service postgresql start

echo "Waiting for PostgreSQL to be ready..."
for i in {1..30}; do
    if su - postgres -c "psql -c 'SELECT 1'" > /dev/null 2>&1; then
        break
    fi
    echo "PostgreSQL is not ready yet... $i"
    sleep 1
done

echo "Creating database and user..."
su - postgres -c "psql -c \"CREATE USER schedule_user WITH PASSWORD 'schedule_pass';\"" 2>/dev/null || true
su - postgres -c "psql -c \"CREATE DATABASE schedule_db OWNER schedule_user;\"" 2>/dev/null || true
su - postgres -c "psql -c \"ALTER ROLE schedule_user CREATEDB;\"" 2>/dev/null || true

echo "Running Django migrations..."
cd /app
python manage.py migrate

echo "Seeding initial data..."
python manage.py seed_data

echo "Collecting static files..."
python manage.py collectstatic --noinput 2>/dev/null || true

echo "Starting Django development server..."
exec python manage.py runserver 0.0.0.0:8000
