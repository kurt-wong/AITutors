# syntax=docker/dockerfile:1.7
# NAS-specific DeepTutor image (Option A): code + data root is /app/DeepTutor.
FROM node:22.23.4-slim AS frontend-builder
WORKDIR /app/web
COPY web/package.json web/package-lock.json* ./
RUN --mount=type=cache,target=/root/.npm npm ci --legacy-peer-deps
COPY web/ ./
COPY deeptutor/__version__.py /app/deeptutor/__version__.py
RUN printf 'NEXT_PUBLIC_APP_VERSION=\n' > .env.local && npm run build

FROM python:3.12-slim-bookworm AS python-builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential pkg-config libssl-dev git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY requirements/ /build/requirements/
COPY requirements.txt /build/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    pip wheel --wheel-dir=/wheels -r /build/requirements.txt

FROM python:3.12-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MALLOC_ARENA_MAX=2 \
    TZ=Asia/Shanghai \
    HOME=/tmp \
    DEEPTUTOR_HOME=/app/DeepTutor \
    PYTHONPATH=/app/DeepTutor \
    DEEPTUTOR_SQLITE_TEMP_PRIMARY=/app/DeepTutor/data/tmp/sqlite-temp \
    DEEPTUTOR_SQLITE_TEMP_FALLBACK=/tmp/aitutor-sqlite-temp
WORKDIR /app/DeepTutor

RUN apt-get update && apt-get install -y --no-install-recommends \
      curl ca-certificates bash git supervisor \
      ffmpeg \
      libreoffice-writer libreoffice-calc libreoffice-impress \
      fonts-noto-cjk fonts-liberation fonts-wqy-zenhei \
      libgl1 libglib2.0-0 libsm6 libxext6 libxrender1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=node:22.23.4-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22.23.4-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -sf /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -sf /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

COPY --from=python-builder /wheels /wheels
COPY requirements/ /tmp/req/requirements/
COPY requirements.txt /tmp/req/requirements.txt
RUN pip install --no-index --find-links=/wheels -r /tmp/req/requirements.txt \
    && pip install --no-cache-dir psycopg2-binary==2.9.12 \
    && rm -rf /wheels /tmp/req

COPY --from=frontend-builder /app/web/.next/standalone/ /app/DeepTutor/web/
COPY --from=frontend-builder /app/web/.next/static/ /app/DeepTutor/web/.next/static/
COPY --from=frontend-builder /app/web/public/ /app/DeepTutor/web/public/
COPY deeptutor/ /app/DeepTutor/deeptutor/
COPY deeptutor_cli/ /app/DeepTutor/deeptutor_cli/
COPY scripts/ /app/DeepTutor/scripts/
COPY pyproject.toml build_metadata.py requirements.txt /app/DeepTutor/
COPY runtime/entrypoint.sh /app/DeepTutor/entrypoint.sh
COPY runtime/supervisord.conf /etc/supervisor/conf.d/aitutor.conf
RUN sed -i 's/\r$//' /app/DeepTutor/entrypoint.sh /etc/supervisor/conf.d/aitutor.conf \
    && chmod +x /app/DeepTutor/entrypoint.sh \
    && mkdir -p /app/DeepTutor/data/user/settings /app/DeepTutor/data/user/workspace
RUN (groupadd --gid 100 users 2>/dev/null || true) \
    && useradd --uid 1026 --gid 100 --no-create-home --shell /usr/sbin/nologin deeptutor \
    && mkdir -p /app/DeepTutor/runs/sqlite-temp /app/DeepTutor/data/tmp/sqlite-temp /tmp/aitutor-sqlite-temp \
    && chown -R 1026:100 /app/DeepTutor/data /app/DeepTutor/runs /tmp/aitutor-sqlite-temp

USER 1026:100
EXPOSE 18010 3782
ENTRYPOINT ["/app/DeepTutor/entrypoint.sh"]
