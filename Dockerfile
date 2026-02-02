FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY app.py .
COPY __init__.py .
COPY templates ./templates/

# Expose port
EXPOSE 8120

# Run
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8120"]
