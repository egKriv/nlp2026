FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt requirements-test.txt ./
RUN pip install -r requirements.txt -r requirements-test.txt

COPY app ./app
COPY tests ./tests
COPY pytest.ini ./

# По умолчанию — тесты; entrypoint можно переопределить в compose
CMD ["pytest", "-v"]COPY pytest.ini ./
