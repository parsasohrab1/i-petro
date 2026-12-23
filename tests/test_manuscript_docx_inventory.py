import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ManuscriptDocxInventoryTests(unittest.TestCase):
    def test_inventory_covers_all_registered_manuscript_docx_files(self):
        report_path = ROOT / "outputs/manuscript_quality_gate_docx_inventory.json"
        self.assertTrue(report_path.exists(), "CI must build the DOCX inventory before tests")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        registry = json.loads((ROOT / "data/articles_export/article_registry.json").read_text(encoding="utf-8"))
        expected = sum(bool(x.get("status_key") == "ms" or (x.get("status_key") == "pack_ready" and x.get("manuscript_file"))) for x in registry.get("list", []))
        self.assertEqual(report["registered_manuscript_count"], expected)
        self.assertEqual(report["docx_file_count"], expected)
        self.assertEqual(report["extraction_success_count"], expected)
        self.assertTrue(all(x["file_exists"] for x in report["entries"]))
        self.assertTrue(all(x["gate_outcome"] == "NOT_ASSESSED" for x in report["entries"]))
        self.assertTrue(all(isinstance(x.get("review_flags"), list) for x in report["entries"]))

    def test_inventory_is_explicitly_not_a_scientific_audit(self):
        report = json.loads((ROOT / "outputs/manuscript_quality_gate_docx_inventory.json").read_text(encoding="utf-8"))
        self.assertIn("not_scientific_audit", report["report_type"])
        self.assertGreaterEqual(len(report["limitations"]), 5)

if __name__ == "__main__":
    unittest.main()
