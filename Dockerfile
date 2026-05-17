# Use a modern Python base image
FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set working directory
WORKDIR /app

# Copy requirements file first for better caching
COPY backend/requirements.txt ./backend/

# Install dependencies into a system-wide environment (standard for containers)
RUN cd backend && uv pip install --system -r requirements.txt

# Copy both application source folders
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# Create directory for static files
RUN mkdir -p backend/static/cards

# Set port to what Google Cloud Run expects by default (can be overridden)
ENV PORT=8080
EXPOSE 8080

# Command to run the application using uvicorn
WORKDIR /app/backend
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port $PORT"]
