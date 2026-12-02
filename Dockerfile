FROM python:3.12-slim

WORKDIR /app

# Instalar somente pacotes binarios
COPY requirements.txt ./
RUN python -m pip install \
    --no-cache-dir \
    --only-binary=:all: \
    -r requirements.txt

# Copiar os arquivos da aplicacao
COPY app ./app

# Criar usuario sem privilegios administrativos
RUN groupadd --system appgroup \
    && useradd --system --uid 10001 --gid appgroup appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appgroup /app/data

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]