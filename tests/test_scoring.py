import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from score_vendors import score_csv, score_vendor


class TestScoring(unittest.TestCase):
    def test_approved_primary_vendor(self):
        row = {
            "vendor_id": "V001",
            "vendor_name": "Good Supplier",
            "category": "Solar Cells",
            "unit_price": "100",
            "on_time_delivery_pct": "98",
            "defect_rate_pct": "0.5",
            "lead_time_days": "15",
            "iso_certified": "true",
            "financial_health_ok": "true",
            "single_source": "false",
        }
        result = score_vendor(row)
        self.assertEqual(result["recommendation"], "Approved / Primary")
        self.assertEqual(result["risk_flags"], [])

    def test_high_risk_vendor_flagged(self):
        row = {
            "vendor_id": "V002",
            "vendor_name": "Risky Supplier",
            "category": "Copper Busbars",
            "unit_price": "220",
            "on_time_delivery_pct": "75",
            "defect_rate_pct": "6",
            "lead_time_days": "90",
            "iso_certified": "false",
            "financial_health_ok": "false",
            "single_source": "true",
        }
        result = score_vendor(row)
        self.assertEqual(result["recommendation"], "Hold / Audit Required")
        self.assertIn("MISSING_ISO_CERTIFICATION", result["risk_flags"])
        self.assertIn("LONG_LEAD_TIME_SINGLE_SOURCE_RISK", result["risk_flags"])

    def test_sample_csv_scoring(self):
        sample_path = Path(__file__).resolve().parent.parent / "data" / "sample_vendors.csv"
        results = score_csv(sample_path)
        self.assertEqual(len(results), 5)
        self.assertGreaterEqual(results[0]["total_score"], results[-1]["total_score"])


if __name__ == "__main__":
    unittest.main()
