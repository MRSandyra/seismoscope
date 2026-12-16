FROM python:3.12.16-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS build
RUN pip install --no-cache-dir uv==0.13.15
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/ ./
RUN uv sync --frozen --no-dev
FROM python:3.12.16-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN groupadd -g 10001 app && useradd -u 10001 -g app -m app
WORKDIR /app/backend
COPY --from=build --chown=app:app /app/backend /app/backend
COPY --chown=app:app data /app/data
RUN mkdir /app/storage && chown app:app /app/storage
ENV PATH="/app/backend/.venv/bin:$PATH" TZ=UTC
USER app
CMD ["uvicorn", "seismoscope.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
