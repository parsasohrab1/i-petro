import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ManuscriptQualityGateUiTests(unittest.TestCase):
    def test_quality_gate_is_registered_in_articles_tabs(self):
        html = (ROOT / "platform/index.html").read_text(encoding="utf-8")
        self.assertIn('["quality","کنترل کیفیت علمی (MIG)"]', html)
        self.assertIn('VIEWS["articles.quality"]', html)
        self.assertIn('/data/manuscript_quality_gate_rollout.json', html)
        self.assertIn('/data/manuscript_quality_gate_policy.json', html)
        self.assertIn('/outputs/manuscript_quality_gate_docx_inventory.json', html)

    def test_rollout_is_conservative_and_only_contains_active_tasks(self):
        data = json.loads((ROOT / "data/manuscript_quality_gate_rollout.json").read_text(encoding="utf-8"))
        self.assertEqual(data["default_gate_outcome"], "NOT_ASSESSED")
        self.assertEqual(len(data["entries"]), 79)
        self.assertEqual(sum(x["record_type"] == "open_correction_task" for x in data["entries"]), 76)
        self.assertEqual(sum(x["record_type"] == "assigned_doing" for x in data["entries"]), 3)
        self.assertTrue(all(x["gate_outcome"] == "NOT_ASSESSED" for x in data["entries"]))
        self.assertTrue(all(x["record_type"] != "correction_task" for x in data["entries"]))
        # The two verified, superseded RESS formatting tasks may remain in history,
        # but must not be queued in the active quality-gate rollout.
        ids = {x["record_id"] for x in data["entries"]}
        self.assertTrue(ids.isdisjoint({"art_corr_RESS-returned-2026-12-17-1",
                                        "art_corr_RESS-returned-2026-12-17-2", "art_corr_omicsguard", "art_corr_pr-2026-011017"}))

if __name__ == "__main__":
    unittest.main()
