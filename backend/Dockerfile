FROM python:3.12-slim

WORKDIR /app

# Install system dependencies if any
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend files keeping the package structure
COPY . /app/backend

# Expose backend port
EXPOSE 8000

ENV PYTHONPATH=/app

CMD ["python", "-m", "backend.app.main"]
