# ---------- Этап 1: сборка Tailwind CSS (дизайн-система на компонентах 21st.dev) ----------
FROM node:22-alpine AS assets
WORKDIR /build
COPY package.json package-lock.json tailwind.config.js ./
RUN npm ci --no-audit --no-fund
COPY frontend ./frontend
COPY templates ./templates
COPY static/js ./static/js
COPY blog ./blog
COPY accounts ./accounts
RUN npm run build:css

# ---------- Этап 2: Django-приложение ----------
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
COPY --from=assets /build/static/css/app.css ./static/css/app.css

# collectstatic на этапе сборки: статика уже внутри образа, WhiteNoise отдаёт её сжатой.
# Ключ здесь фиктивный и нужен только для импорта настроек — в рантайме берётся из окружения.
RUN SECRET_KEY=build-only DEBUG=False python manage.py collectstatic --noinput -v0

# Непривилегированный пользователь
RUN useradd --create-home appuser && chown -R appuser /app && chmod +x docker-entrypoint.sh
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:%s/healthz/' % os.environ.get('PORT','8000'), timeout=4)" || exit 1

ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["sh", "-c", "gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers ${WEB_CONCURRENCY:-3} --access-logfile -"]
