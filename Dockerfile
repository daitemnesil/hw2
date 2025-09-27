FROM python:3.9-alpine

WORKDIR /app

# Установка зависимостей для PostgreSQL
RUN apk update && apk add --no-cache \
    gcc \
    musl-dev \
    postgresql-dev \
    && rm -rf /var/cache/apk/*


COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pinger.py .
COPY config.json .

CMD ["python", "pinger.py"]