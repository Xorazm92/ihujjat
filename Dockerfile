# syntax=docker/dockerfile:1
# iHujjat: veb, Telegram bot va nazorat — bitta obraz, uch xizmat (docker-compose.yml).

# --- 1) Interfeys (React + Vite) ---
FROM node:20-alpine AS frontend
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- 2) Ish vaqti (Python 3.12 — server-package/vendor shu versiya uchun) ---
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 \
    WEB_HOST=0.0.0.0 WEB_PORT=8888 BOT_RUNTIME_DIR=/data
RUN useradd --create-home --uid 10001 ihujjat
WORKDIR /app
COPY ihujjat/ ihujjat/
COPY server-package/app/ server-package/app/
COPY server-package/vendor/ server-package/vendor/
COPY outputs/ihujjat-legal/ outputs/ihujjat-legal/
COPY run_local.py run_monitor.py boshqaruv.py ./
COPY --from=frontend /src/frontend/dist/ frontend/dist/
RUN rm -rf server-package/app/runtime && mkdir -p /data && chown -R ihujjat /data && chmod 700 /data
USER ihujjat
VOLUME ["/data"]
EXPOSE 8888
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request,sys;sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8888/api/health',timeout=4).status==200 else 1)"
CMD ["python", "-m", "ihujjat", "serve"]
