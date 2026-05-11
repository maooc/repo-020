FROM postgres:15-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive
ENV PIP_BREAK_SYSTEM_PACKAGES=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    libpq-dev \
    python3 \
    python3-pip \
    python3-venv \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --upgrade pip

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chmod +x /app/docker-entrypoint.sh
RUN chmod +x /app/start.sh

RUN git init && \
    git config user.email "docker@example.com" && \
    git config user.name "Docker Baseline" && \
    git add . && \
    git commit -m "Initial project state"

EXPOSE 8000

ENTRYPOINT ["/bin/bash", "/app/start.sh"]
