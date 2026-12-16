import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ALLOWED_CURRENCIES = {"AED", "SAR"}
NAN_STRINGS = {"", "nan", "na", "n/a", "null", "none"}


def is_nan_or_empty(value: Optional[str]) -> bool:
    """Return True if a cell value is None, empty, or represents NaN/null."""
    if value is None:
        return True
    cleaned = value.strip().lower()
    if cleaned in NAN_STRINGS:
        return True
    try:
        if math.isnan(float(cleaned)):
            return True
    except ValueError:
        pass
    return False


def validate_row(
    row: Dict[str, str],
    currency_col: str = "currency",
    amount_col: str = "amount",
) -> Tuple[bool, Optional[str], Optional[float]]:
    """Validate a CSV row for NaN values, allowed currency, and valid amount.

    Returns:
        (is_valid, error_reason, parsed_amount)
    """
    # 1. Reject if any column in the row is missing or NaN
    for col, val in row.items():
        if is_nan_or_empty(val):
            return False, f"Missing or NaN value in column '{col}'", None

    # 2. Reject if currency is not exact 'AED' or 'SAR' (no lowercase or whitespace)
    currency = row.get(currency_col, "")
    if currency not in ALLOWED_CURRENCIES:
        return (
            False,
            f"Unsupported currency '{currency}' (allowed: exact AED, SAR)",
            None,
        )

    # 3. Validate numeric amount if amount column exists
    parsed_amount: Optional[float] = None
    if amount_col in row:
        try:
            parsed_amount = float(row[amount_col].strip())
            if math.isnan(parsed_amount) or math.isinf(parsed_amount):
                return False, f"Invalid numeric amount in '{amount_col}'", None
        except ValueError:
            return (
                False,
                f"Non-numeric amount '{row[amount_col]}' in '{amount_col}'",
                None,
            )

    return True, None, parsed_amount


def process_csv(
    input_path: Path,
    currency_col: str = "currency",
    amount_col: str = "amount",
) -> Dict[str, Any]:
    """Read a CSV file, filter out invalid rows, and return a JSON-ready summary."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input CSV file not found: {input_path}")

    total_rows = 0
    accepted_count = 0
    totals_by_currency: Dict[str, float] = {c: 0.0 for c in sorted(ALLOWED_CURRENCIES)}
    counts_by_currency: Dict[str, int] = {c: 0 for c in sorted(ALLOWED_CURRENCIES)}
    rejected_rows: List[Dict[str, Any]] = []

    with input_path.open(mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV file is empty or missing a header row.")
        if currency_col not in reader.fieldnames:
            raise ValueError(
                f"Currency column '{currency_col}' not found in CSV headers: {reader.fieldnames}"
            )

        for row_num, row in enumerate(reader, start=2):  # Header is line 1
            total_rows += 1
            # Handle malformed rows with extra columns (None key in DictReader)
            if None in row:
                rejected_rows.append(
                    {
                        "row_number": row_num,
                        "reason": "Malformed row: extra columns detected",
                        "data": {k: v for k, v in row.items() if k is not None},
                    }
                )
                continue

            is_valid, reason, parsed_amount = validate_row(
                row, currency_col=currency_col, amount_col=amount_col
            )
            if not is_valid:
                rejected_rows.append(
                    {
                        "row_number": row_num,
                        "reason": reason,
                        "data": row,
                    }
                )
                continue

            accepted_count += 1
            currency = row[currency_col]
            counts_by_currency[currency] += 1
            if parsed_amount is not None:
                totals_by_currency[currency] = round(
                    totals_by_currency[currency] + parsed_amount, 2
                )

    return {
        "input_file": str(input_path),
        "total_rows": total_rows,
        "accepted_rows": accepted_count,
        "rejected_rows_count": len(rejected_rows),
        "counts_by_currency": counts_by_currency,
        "totals_by_currency": totals_by_currency,
        "rejected_rows": rejected_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate CSV rows (reject NaN and currencies other than AED/SAR) and output JSON summary."
    )
    parser.add_argument(
        "--input",
        "-i",
        default="data/sample.csv",
        help="Path to input CSV file (default: data/sample.csv)",
    )
    parser.add_argument(
        "--output",
        "-o",
        default="",
        help="Optional path to save JSON summary (also printed to stdout)",
    )
    parser.add_argument(
        "--currency-col",
        default="currency",
        help="Name of the currency column (default: currency)",
    )
    parser.add_argument(
        "--amount-col",
        default="amount",
        help="Name of the amount column (default: amount)",
    )
    args = parser.parse_args()

    summary = process_csv(
        Path(args.input),
        currency_col=args.currency_col,
        amount_col=args.amount_col,
    )
    json_output = json.dumps(summary, indent=2, ensure_ascii=False)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json_output, encoding="utf-8")

    print(json_output)


if __name__ == "__main__":
    main()
