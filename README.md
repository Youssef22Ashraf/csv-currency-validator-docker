# CSV Currency & NaN Validator (Python + Docker)

A lightweight, zero-dependency Python CLI tool packaged in Docker that reads CSV transaction files, rejects any row containing missing/`NaN` values or unsupported currencies (anything other than `AED` or `SAR`), and generates a structured JSON summary report.

---

## Table of Contents

- [Features](#features)
- [Project Structure](#project-structure)
- [How Every Case Is Handled](#how-every-case-is-handled)
- [JSON Output Format](#json-output-format)
- [Running Locally (Python)](#running-locally-python)
- [Running Tests](#running-tests)
- [Running with Docker](#running-with-docker)
- [CLI Arguments](#cli-arguments)

---

## Features

- **Zero External Dependencies**: Built purely with Python's standard library (`csv`, `json`, `math`, `argparse`, `pathlib`) for fast Docker builds and minimal image size (`python:3.12-slim`).
- **Strict NaN & Missing Value Detection**: Rejects rows with empty cells, `NaN`, `NA`, `N/A`, `NULL`, `None`, or floating-point `NaN` in any column.
- **Strict Currency Whitelist (`AED` / `SAR`)**: Accepts only exact uppercase `AED` and `SAR` with no leading/trailing whitespace. Any lowercase (`aed`), padded (`" SAR "`), or other currency (e.g., `USD`, `EUR`, `EGP`) is rejected with a clear reason.
- **Non-Root Docker Execution**: The container runs as a dedicated unprivileged user (`appuser`) instead of `root` following container security best practices.
- **Numeric Amount Validation**: Ensures the `amount` column contains a valid finite number (rejects text like `"abc"` or `"inf"` / `"-inf"`).
- **Malformed Row Protection**: Detects and rejects CSV rows that contain extra/unexpected columns.
- **UTF-8 BOM Support**: Reads files exported from Excel (`utf-8-sig`) without header corruption.
- **Detailed JSON Summary**: Reports total rows, accepted count, rejected count, per-currency counts and totals, plus a full audit trail of every rejected row with its line number and reason.

---

## Project Structure

```text
.
├── process_csv.py          # Main CSV validation and JSON summary script
├── Dockerfile              # Container definition (python:3.12-slim)
├── .dockerignore           # Excludes cache and output files from Docker context
├── .gitignore              # Excludes Python cache and local output artifacts
├── data/
│   └── sample.csv          # Sample CSV containing both valid and invalid test cases
├── demo/
│   └── index.html          # Interactive UI simulator & client setup guide
├── tests/
│   └── test_process_csv.py # Comprehensive unit test suite
└── README.md               # Project documentation
```

---

## How Every Case Is Handled

| Case | Example Input | Outcome | Reason / Behavior |
| :--- | :--- | :--- | :--- |
| **Valid `AED` / `SAR`** | `1,Ali,150.50,AED` | **Accepted** | Added to `accepted_rows`, `counts_by_currency`, and `totals_by_currency`. |
| **Lowercase / Whitespace Currency** | `6,Noor,450.25,aed` | **Rejected** | Flagged as `Unsupported currency 'aed' (allowed: exact AED, SAR)`. |
| **Explicit `NaN` Value** | `3,Omar,NaN,AED` | **Rejected** | Flagged as `Missing or NaN value in column 'amount'`. |
| **Empty Cell / `NULL` / `NA`** | `5,Zaid,,SAR` | **Rejected** | Empty strings, `NA`, `N/A`, `NULL`, `None` in any column are rejected. |
| **Unsupported Currency** | `4,Mona,300.00,USD` | **Rejected** | Flagged as `Unsupported currency 'USD' (allowed: exact AED, SAR)`. |
| **Non-Numeric or Infinite Amount** | `6,Noor,abc,AED` | **Rejected** | Flagged as `Non-numeric amount 'abc' in 'amount'` (or invalid numeric for `inf`). |
| **Malformed Row (Extra Columns)** | `7,Tariq,50.00,AED,EXTRA` | **Rejected** | Flagged as `Malformed row: extra columns detected`. |
| **Missing File / Empty CSV / Missing Header** | `missing.csv` | **Error** | Raises `FileNotFoundError` or `ValueError` with a clear diagnostic message. |

---

## JSON Output Format

Running the script on `data/sample.csv` produces:

```json
{
  "input_file": "data/sample.csv",
  "total_rows": 8,
  "accepted_rows": 3,
  "rejected_rows_count": 5,
  "counts_by_currency": {
    "AED": 1,
    "SAR": 2
  },
  "totals_by_currency": {
    "AED": 150.5,
    "SAR": 299.5
  },
  "rejected_rows": [
    {
      "row_number": 4,
      "reason": "Missing or NaN value in column 'amount'",
      "data": {
        "id": "3",
        "customer": "Omar",
        "amount": "NaN",
        "currency": "AED"
      }
    },
    {
      "row_number": 5,
      "reason": "Unsupported currency 'USD' (allowed: exact AED, SAR)",
      "data": {
        "id": "4",
        "customer": "Mona",
        "amount": "300.00",
        "currency": "USD"
      }
    },
    {
      "row_number": 6,
      "reason": "Missing or NaN value in column 'amount'",
      "data": {
        "id": "5",
        "customer": "Zaid",
        "amount": "",
        "currency": "SAR"
      }
    },
    {
      "row_number": 7,
      "reason": "Unsupported currency 'aed' (allowed: exact AED, SAR)",
      "data": {
        "id": "6",
        "customer": "Noor",
        "amount": "450.25",
        "currency": "aed"
      }
    },
    {
      "row_number": 8,
      "reason": "Unsupported currency 'EUR' (allowed: exact AED, SAR)",
      "data": {
        "id": "7",
        "customer": "Tariq",
        "amount": "100.00",
        "currency": "EUR"
      }
    }
  ]
}
```

---

## Running Locally (Python)

Requires Python 3.9+.

```bash
# Run with default sample CSV (prints JSON to stdout)
python process_csv.py

# Specify custom input CSV and save JSON output to a file
python process_csv.py --input data/sample.csv --output output/summary.json
```

---

## Running Tests

Run the full `unittest` suite to verify all edge cases:

```bash
python -m unittest discover -s tests -v
```

---

## Running with Docker

### 1. Build the Image

```bash
docker build -t csv-validator .
```

### 2. Run with Built-in Sample Data

```bash
docker run --rm csv-validator
```

### 3. Run with Your Own Local CSV & Save Output

Mount your local `data/` and `output/` directories into the container:

**PowerShell (Windows):**
```powershell
docker run --rm -v "${PWD}/data:/app/data" -v "${PWD}/output:/app/output" csv-validator --input data/sample.csv --output output/summary.json
```

**Bash (Linux / macOS):**
```bash
docker run --rm -v "$(pwd)/data:/app/data" -v "$(pwd)/output:/app/output" csv-validator --input data/sample.csv --output output/summary.json
```

---

## CLI Arguments

| Argument | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--input` | `-i` | `data/sample.csv` | Path to the input CSV file. |
| `--output` | `-o` | `""` (none) | Optional path to write the JSON summary file (always prints to stdout). |
| `--currency-col` | — | `currency` | Column name containing the currency code. |
| `--amount-col` | — | `amount` | Column name containing the transaction amount. |
