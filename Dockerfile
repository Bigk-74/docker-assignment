FROM python:3.12-slim

# Prevent Python from writing .pyc files and enable live, unbuffered logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Set the working directory inside the container
WORKDIR /app

# Copy and install dependencies first to take advantage of Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY app.py .

# Run as a non-root user (security best practice)
RUN adduser --disabled-password --gecos "" appuser
USER appuser

# Document the port Flask listens on
EXPOSE 5000

# Start the application
CMD ["python", "app.py"]
