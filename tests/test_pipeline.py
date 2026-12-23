import sys
import unittest
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import enquiry_pipeline as pipeline


class EnquiryPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_records = pipeline.read_input()
        cls.records, cls.errors = pipeline.process_records(cls.source_records)
        cls.by_id = {record["Enquiry_ID"]: record for record in cls.records}

    def test_all_18_input_records_are_processed(self):
        self.assertEqual(len(self.source_records), 18)
        self.assertEqual(len(self.records), 18)
        self.assertEqual(self.errors, [])

    def test_enquiry_ids_are_unique(self):
        ids = [record["Enquiry_ID"] for record in self.records]
        self.assertEqual(len(ids), len(set(ids)))

    def test_category_counts_match_expected_results(self):
        counts = Counter(record["Category"] for record in self.records)
        self.assertEqual(counts["Home cleaning"], 8)
        self.assertEqual(counts["Minor household repairs"], 5)
        self.assertEqual(counts["Customer complaint"], 2)
        self.assertEqual(counts["Other / Unclear"], 3)

    def test_complaint_category_takes_priority(self):
        self.assertEqual(
            self.by_id["BH-006"]["Category"],
            "Customer complaint",
        )

    def test_high_urgency_cases_are_flagged(self):
        high_ids = {
            record["Enquiry_ID"]
            for record in self.records
            if record["Urgency"] == "High"
        }
        self.assertEqual(high_ids, {"BH-004", "BH-015"})

    def test_booking_is_medium_and_requires_review(self):
        record = self.by_id["BH-005"]
        self.assertEqual(record["Urgency"], "Medium")
        self.assertEqual(record["Human_Review_Required"], "Yes")

    def test_suspected_duplicate_is_retained_and_flagged(self):
        self.assertEqual(self.by_id["BH-011"]["Duplicate_Flag"], "Yes")
        self.assertEqual(self.by_id["BH-001"]["Duplicate_Flag"], "No")
        self.assertEqual(len(self.records), 18)

    def test_invalid_and_missing_values_are_flagged(self):
        self.assertIn("Missing customer name", self.by_id["BH-010"]["Data_Quality_Issues"])
        self.assertIn("Invalid email address", self.by_id["BH-012"]["Data_Quality_Issues"])
        self.assertIn("Invalid submission date", self.by_id["BH-017"]["Data_Quality_Issues"])
        self.assertIn("Missing customer message", self.by_id["BH-017"]["Data_Quality_Issues"])
        self.assertIn("Missing phone number", self.by_id["BH-018"]["Data_Quality_Issues"])

    def test_valid_dates_are_standardized_and_invalid_date_is_blank(self):
        self.assertEqual(self.by_id["BH-001"]["Submission_Date"], "2026-12-23")
        self.assertEqual(self.by_id["BH-003"]["Submission_Date"], "2026-12-23")
        self.assertEqual(self.by_id["BH-017"]["Submission_Date"], "")

    def test_original_message_is_preserved(self):
        self.assertEqual(
            self.by_id["BH-001"]["Original_Message"],
            self.by_id["BH-001"]["Cleaned_Message"],
        )

    def test_summary_and_cleaned_output_exist(self):
        self.assertTrue(pipeline.CLEANED_FILE.exists())
        self.assertTrue(pipeline.SUMMARY_FILE.exists())
        summary = pipeline.SUMMARY_FILE.read_text(encoding="utf-8")
        self.assertIn("Input records: 18", summary)
        self.assertIn("Suspected duplicates (retained): 1", summary)
        self.assertIn("BH-004", summary)
        self.assertIn("BH-015", summary)


if __name__ == "__main__":
    unittest.main(verbosity=2)
