# Per l'azienda il Dockerfile lo scrive `cycle-validation qa` (base e certificati della v1).
FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# Dipendenze: solo quelle di requirements.txt, versioni esatte (==) e hash controllati; poi
# pip check controlla che stiano insieme.
COPY requirements.txt ./
RUN pip install --upgrade pip \
    && pip install --require-hashes --no-deps -r requirements.txt \
    && pip check

COPY app_backend.py ./
COPY src ./src
COPY config ./config
COPY prompts ./prompts

EXPOSE 8000
# Un worker per processo, come la v1: le cache (catalogo, dati TM/SP) sono per processo.
CMD ["gunicorn", "app_backend:app", "--worker-class", "uvicorn.workers.UvicornWorker", "--workers", "1", "--bind", "0.0.0.0:8000", "--timeout", "600", "--graceful-timeout", "120", "--keep-alive", "75"]
