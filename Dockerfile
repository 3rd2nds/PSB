FROM python:3.11-slim

WORKDIR /app

# Install dependencies first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Install PSB package
RUN pip install --no-cache-dir -e .

# Database lives in /data (mount a volume here)
ENV PSB_DB_PATH=/data/psb.db
VOLUME /data

EXPOSE 8000

CMD ["uvicorn", "psb.api:app", "--host", "0.0.0.0", "--port", "8000"]
