FROM python:3.13.18-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS python

FROM python AS build
WORKDIR /app
RUN pip install --no-cache-dir uv==0.13.12
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-python-downloads --no-cache

FROM python AS runtime
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod
WORKDIR /app
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        libc-bin=2.41-12+deb13u6 libc6=2.41-12+deb13u6 \
        libssl3t64=3.5.10-1~deb13u1 openssl=3.5.10-1~deb13u1 \
        openssl-provider-legacy=3.5.10-1~deb13u1 libzstd1=1.5.7+dfsg-1+deb13u1 && \
    rm -rf /var/lib/apt/lists/* && \
    python -m pip uninstall --yes pip && \
    rm -rf /usr/local/lib/python3.13/ensurepip && \
    groupadd --gid 10001 app && \
    useradd --uid 10001 --gid app --no-create-home --no-log-init --shell /usr/sbin/nologin app
COPY --from=build /app/.venv .venv
COPY backend/manage.py .
COPY backend/apps apps
COPY backend/config config
USER 10001:10001
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "--access-logformat", "%(m)s %(U)s %(s)s %(L)s", "--error-logfile", "-"]
