FROM python:3.12-slim

WORKDIR /app

# Create a non-root user for security best practices
RUN useradd --create-home --no-log-init --shell /bin/bash appuser

# Copy the Python script and sample data into the container
COPY process_csv.py .
COPY data/ ./data/

RUN mkdir -p /app/output && chown -R appuser:appuser /app

# Run unbuffered so JSON output appears immediately
ENV PYTHONUNBUFFERED=1

USER appuser

ENTRYPOINT ["python", "process_csv.py"]
CMD ["--input", "data/sample.csv"]
