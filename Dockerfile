FROM python:3.12-slim

WORKDIR /app

# Copy the Python script and sample data into the container
COPY process_csv.py .
COPY data/ ./data/

# Run unbuffered so JSON output appears immediately
ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["python", "process_csv.py"]
CMD ["--input", "data/sample.csv"]
