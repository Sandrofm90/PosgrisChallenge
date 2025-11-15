FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends build-essential curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini ./alembic.ini
COPY migrations ./migrations
COPY app ./app
COPY start.sh ./start.sh
RUN chmod +x ./start.sh
ENV HOST=0.0.0.0
ENV PORT=8000
EXPOSE 8000
CMD ["./start.sh"]
