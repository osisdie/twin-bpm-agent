FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# Install both agents and backend deps
COPY agents/requirements.txt /app/requirements.txt
COPY backend/requirements.txt /tmp/backend-requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt -r /tmp/backend-requirements.txt

COPY agents/ /app/
COPY backend/ /backend/
COPY data/ /data/

ENV PYTHONPATH=/app:/backend:/data

CMD ["python", "agent_runner.py"]
