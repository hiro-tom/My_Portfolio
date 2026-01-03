FROM node:18-alpine as react-builder

WORKDIR /app

# Copy package files
COPY package.json package-lock.json* ./

# Install dependencies
RUN npm install

# Copy source
COPY webpack.config.js ./
COPY static ./static

# Build React
RUN npm run build

# ============================================================

FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Set work directory
WORKDIR /app

# Install system dependencies (including Node.js for hot reload during development)
RUN apt-get update && apt-get install -y \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Node.js for development
RUN apt-get update && apt-get install -y \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy npm files
COPY package.json package-lock.json* ./

# Install Node dependencies
RUN npm install

# Copy project
COPY . .

# Copy built React from builder stage
COPY --from=react-builder /app/static/dist ./static/dist

# Create necessary directories
RUN mkdir -p /app/logs /app/media/attachments /app/static

# Expose ports
EXPOSE 8000

# Run the application
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
