# Use Python 3.13 slim image for smaller size
FROM python:3.13-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
	PYTHONUNBUFFERED=1 \
	FLASK_APP=run.py

# Install system dependencies
RUN apt-get update && apt-get install -y \
	gcc \
	postgresql-client \
	libpq-dev \
	&& rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
	pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create a non-root user
RUN useradd -m -u 1000 appuser && \
	mkdir -p /home/appuser/.IdentityService && chmod 700 /home/appuser/.IdentityService && \
	chown -R appuser:appuser /app /home/appuser/.IdentityService

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 5000

# Health check


# Run the application with Flask development server for local development
CMD ["python", "run.py"]