import json
import tempfile
import unittest
from pathlib import Path

from process_csv import is_nan_or_empty, process_csv, validate_row


class TestIsNanOrEmpty(unittest.TestCase):
    def test_nan_and_empty_variants(self):
        for val in [None, "", "   ", "NaN", "nan", "NA", "n/a", "NULL", "null", "None", "none"]:
            with self.subTest(val=val):
                self.assertTrue(is_nan_or_empty(val))

    def test_valid_values(self):
        for val in ["0", "150.50", "AED", "SAR", "Ali"]:
            with self.subTest(val=val):
                self.assertFalse(is_nan_or_empty(val))


class TestValidateRow(unittest.TestCase):
    def test_valid_exact_aed_and_sar(self):
        valid, reason, amount = validate_row(
            {"id": "1", "customer": "Ali", "amount": "150.50", "currency": "AED"}
        )
        self.assertTrue(valid)
        self.assertIsNone(reason)
        self.assertEqual(amount, 150.50)

        valid, reason, amount = validate_row(
            {"id": "2", "customer": "Sara", "amount": " 200 ", "currency": "SAR"}
        )
        self.assertTrue(valid)
        self.assertIsNone(reason)
        self.assertEqual(amount, 200.0)

    def test_rejects_lowercase_and_whitespace_currency(self):
        for bad_curr in ["aed", "sar", " AED ", "SAR ", " Aed"]:
            with self.subTest(bad_curr=bad_curr):
                valid, reason, amount = validate_row(
                    {"id": "2b", "customer": "Noor", "amount": "100.00", "currency": bad_curr}
                )
                self.assertFalse(valid)
                self.assertIn("Unsupported currency", reason)
                self.assertIsNone(amount)

    def test_rejects_nan_in_any_column(self):
        valid, reason, amount = validate_row(
            {"id": "3", "customer": "Omar", "amount": "NaN", "currency": "AED"}
        )
        self.assertFalse(valid)
        self.assertIn("Missing or NaN", reason)
        self.assertIsNone(amount)

        valid, reason, _ = validate_row(
            {"id": "4", "customer": "", "amount": "100", "currency": "SAR"}
        )
        self.assertFalse(valid)
        self.assertIn("customer", reason)

    def test_rejects_unsupported_currency(self):
        for curr in ["USD", "EUR", "EGP", "GBP"]:
            with self.subTest(curr=curr):
                valid, reason, amount = validate_row(
                    {"id": "5", "customer": "Mona", "amount": "300.00", "currency": curr}
                )
                self.assertFalse(valid)
                self.assertIn("Unsupported currency", reason)
                self.assertIsNone(amount)

    def test_rejects_non_numeric_or_infinite_amount(self):
        for bad_amount in ["abc", "inf", "-inf", "Infinity"]:
            with self.subTest(bad_amount=bad_amount):
                valid, reason, amount = validate_row(
                    {"id": "6", "customer": "Tariq", "amount": bad_amount, "currency": "AED"}
                )
                self.assertFalse(valid)
                self.assertIsNotNone(reason)
                self.assertIsNone(amount)


class TestProcessCsv(unittest.TestCase):
    def _write_temp_csv(self, content: str, encoding: str = "utf-8") -> Path:
        tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding=encoding, newline=""
        )
        tmp.write(content)
        tmp.close()
        self.addCleanup(lambda: Path(tmp.name).unlink(missing_ok=True))
        return Path(tmp.name)

    def test_mixed_rows_summary(self):
        csv_content = (
            "id,customer,amount,currency\n"
            "1,Ali,100.25,AED\n"
            "2,Sara,250.75,SAR\n"
            "3,Omar,NaN,AED\n"
            "4,Mona,300.00,USD\n"
            "5,Zaid,,SAR\n"
            "6,Noor,abc,AED\n"
            "7,Tariq,50.00,AED,EXTRA_COL\n"
            "8,Hana,75.00,aed\n"
        )
        path = self._write_temp_csv(csv_content)
        summary = process_csv(path)

        self.assertEqual(summary["total_rows"], 8)
        self.assertEqual(summary["accepted_rows"], 2)
        self.assertEqual(summary["rejected_rows_count"], 6)
        self.assertEqual(summary["counts_by_currency"], {"AED": 1, "SAR": 1})
        self.assertEqual(summary["totals_by_currency"], {"AED": 100.25, "SAR": 250.75})

        reasons = [r["reason"] for r in summary["rejected_rows"]]
        self.assertIn("Missing or NaN value in column 'amount'", reasons[0])
        self.assertIn("Unsupported currency 'USD'", reasons[1])
        self.assertIn("Missing or NaN value in column 'amount'", reasons[2])
        self.assertIn("Non-numeric amount 'abc'", reasons[3])
        self.assertIn("Malformed row: extra columns detected", reasons[4])
        self.assertIn("Unsupported currency 'aed'", reasons[5])

    def test_utf8_bom_support(self):
        csv_content = "id,customer,amount,currency\n1,Ali,10.00,AED\n"
        path = self._write_temp_csv(csv_content, encoding="utf-8-sig")
        summary = process_csv(path)
        self.assertEqual(summary["accepted_rows"], 1)
        self.assertEqual(summary["totals_by_currency"]["AED"], 10.0)

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            process_csv(Path("non_existent_file.csv"))

    def test_empty_csv_raises(self):
        path = self._write_temp_csv("")
        with self.assertRaises(ValueError):
            process_csv(path)

    def test_missing_currency_column_raises(self):
        path = self._write_temp_csv("id,customer,amount\n1,Ali,100\n")
        with self.assertRaises(ValueError):
            process_csv(path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
