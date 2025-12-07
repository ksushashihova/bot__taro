FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    POETRY_VERSION=2.1.2 \
    POETRY_HOME="/opt/poetry" \
    PATH="/opt/poetry/bin:$PATH"

RUN apt-get update && \
    apt-get install -y curl build-essential && \
    apt-get clean

RUN pip install poetry==$POETRY_VERSION

WORKDIR /botaro_app

COPY pyproject.toml poetry.lock* /botaro_app/

RUN poetry config virtualenvs.create false && \
    poetry install --no-root

COPY . /botaro_app

CMD ["poetry", "run", "python", "main.py"]
