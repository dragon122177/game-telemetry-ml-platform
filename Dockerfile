FROM python:3.12-slim AS builder
WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
  && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml setup.py README.md ./
COPY backend ./backend
COPY native ./native
RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN groupadd --system astra && useradd --system --gid astra --home /app astra
COPY --from=builder /install /usr/local
COPY backend ./backend
COPY samples ./samples
RUN mkdir -p /app/models /app/.data && chown -R astra:astra /app
USER astra
EXPOSE 8000
CMD ["uvicorn", "astra_arena.main:app", "--host", "0.0.0.0", "--port", "8000"]
