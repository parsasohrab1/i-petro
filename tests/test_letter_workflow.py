import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class LetterWorkflowTests(unittest.TestCase):
    def test_registry_contains_existing_word_files(self):
        registry = json.loads((ROOT / "data/letters_registry.json").read_text(encoding="utf-8"))
        self.assertEqual(registry["count"], len(registry["items"]))
        for item in registry["items"]:
            self.assertTrue((ROOT / "outputs/letters" / item["file"]).is_file(), item["file"])

    def test_tire_industry_letters_are_indexed(self):
        registry = json.loads((ROOT / "data/letters_registry.json").read_text(encoding="utf-8"))
        companies = " ".join(item["company"] for item in registry["items"] if item["group"] == "شستا-تاپیکو")
        for name in ("ایران یاسا", "صنایع لاستیک", "بارز", "یزد تایر"):
            self.assertIn(name, companies)

    def test_workflow_has_product_and_contract_milestones(self):
        page = (ROOT / "platform/index.html").read_text(encoding="utf-8")
        for field in ("product_status", "product_scope", "contract_meeting_date", "contract_status", "contract_no"):
            self.assertIn(field, page)
        progress = page[page.index("function archProgress"):page.index('VIEWS["letters.progress"]')]
        self.assertNotIn(".slice(-60)", progress)
        self.assertIn('"contract_scheduled"', page)

if __name__ == "__main__":
    unittest.main()
