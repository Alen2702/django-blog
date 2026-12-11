#!/bin/sh
# Подготовка контейнера перед запуском веб-сервера.
set -e

python manage.py migrate --noinput

# Демо-данные (alice / bob / carol) — включается переменной SEED_DEMO=True, команда идемпотентна.
if [ "${SEED_DEMO:-False}" = "True" ]; then
  python manage.py seed_demo
fi

# Администратор из переменных DJANGO_SUPERUSER_USERNAME / _EMAIL / _PASSWORD (если заданы).
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
  python manage.py createsuperuser --noinput 2>/dev/null || echo "Суперпользователь уже существует."
fi

exec "$@"
