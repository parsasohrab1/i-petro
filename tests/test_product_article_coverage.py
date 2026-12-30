"""Portfolio article audit: coverage, no duplicate proposals, and truthful TRL evidence."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

class PortfolioCoverageTest(unittest.TestCase):
    def test_coverage_matches_catalogue_plus_extensions(self):
        seed = read("platform/products_seed.json")
        backlog = read("data/product_trl5_backlog.json")
        rows = read("data/product_article_coverage.json")["products"]
        required = {p["id"] for p in seed["products"] + backlog["portfolio_extensions"]}
        self.assertEqual(len(rows), len(required))
        self.assertEqual({p["id"] for p in rows}, required)
        self.assertNotIn("i-petro", required)
        for row in rows:
            self.assertEqual(row["trl_target"], 5)
            self.assertFalse(row["trl5_verified_this_audit"])
            self.assertTrue(row["trl_gate"])
            if row["article_state"] in ("submitted", "abstract_only"):
                self.assertTrue(row["record_ids"])
                self.assertNotIn("proposal", row)
            if "proposal" in row:
                self.assertIn(row["article_state"], ("no_verified_record", "related_only"))
                self.assertFalse(row["proposal"]["auto_submit"])
                self.assertEqual(row["proposal"]["status"], "proposed_not_submitted")
                self.assertTrue(row["proposal"]["gate"])
    def test_measured_benchmarks_remain_unverified_trl5(self):
        dash = read("data/product_trl5_dashboard.json")["products"]
        coverage = read("data/product_article_coverage.json")["products"]
        self.assertEqual(set(dash), {x["id"] for x in coverage})
        for key in ("hvac", "gas_grid", "neuropredict", "iems", "steelmind_ai", "gas_turbine", "cbm_dash", "controltune", "clincal", "smart_triage", "omicsguard", "telecare", "leakgraph"):
            self.assertTrue(dash[key]["result"]["metric"])
            self.assertNotEqual(dash[key]["result"]["trl_claim"], 5)
            self.assertTrue(dash[key]["result"]["evidence_url"])
    def test_new_research_evidence(self):
        rows = read("data/product_article_coverage.json")["products"]
        p = {x["id"]: x for x in rows}
        self.assertEqual(len([x for x in rows if "proposal" in x]), 5)
        self.assertEqual(p["leakgraph"]["data_status"], "downloaded_and_modelled")
        self.assertIn("WRENG-8084", p["leakgraph"]["record_ids"])
        self.assertFalse(p["cbm_dash"]["proposal"]["auto_submit"])
        dash = read("data/product_trl5_dashboard.json")["products"]
        self.assertTrue(any("WDSEventDB" in s["name"] and s["status"] == "integrated" for s in dash["leakgraph"]["sources"]))
        self.assertIn("previous_result", dash["gas_turbine"]["result"])
        self.assertIn("previous_result", dash["cbm_dash"]["result"])
        reg = read("data/articles_registry_rows.json")["rows"]
        self.assertTrue(any(x.get("reg")=="WRENG-8084" and x.get("product_research_evidence_url") for x in reg))
    def test_rebuild_keeps_explicit_product_research_links(self):
        from agent.articles_registry_xlsx import _link_product_research_evidence
        coverage = read("data/product_article_coverage.json")
        rows = [{"reg": "WRENG-8084", "article_status": "unchanged"},
                {"reg": "CMPB-D-26-10842"},
                {"reg": "UNRELATED"}]
        _link_product_research_evidence(rows, coverage)
        leak = next(p for p in coverage["products"] if p["id"] == "leakgraph")
        self.assertEqual(rows[0]["product_research_evidence_url"], leak["evidence_url"])
        self.assertEqual(rows[1]["product_research_evidence_url"], leak["evidence_url"])
        self.assertEqual(rows[0]["article_status"], "unchanged")
        self.assertNotIn("product_research_evidence_url", rows[2])
    def test_ogim_historical_claim_is_not_a_current_maturity_rating(self):
        def row(path):
            return next(p for p in read(path)["products"] if p["id"] == "ogim")
        seed = row("platform/products_seed.json")
        backlog = row("data/product_trl5_backlog.json")
        coverage = row("data/product_article_coverage.json")
        dashboard = read("data/product_trl5_dashboard.json")["products"]["ogim"]
        self.assertIsNone(seed["trl"])
        self.assertIsNone(backlog["declared_trl"])
        self.assertIsNone(coverage["trl_declared"])
        self.assertIsNone(dashboard["declared_trl"])
        for record in (seed, backlog, coverage, dashboard):
            self.assertEqual(record["historical_declared_trl"], 5)
        self.assertEqual(dashboard["verified_trl"], "not independently verified")
        self.assertIsNone(dashboard["result"]["trl_claim"])
        self.assertEqual(dashboard["result"]["evidence_url"], "https://github.com/parsasohrab1/OGIM---NISOC/pull/13")
        self.assertEqual(coverage["record_ids"], ["ogpi1-00190010", "ogpi1-00190011"])
        self.assertFalse(coverage["trl5_verified_this_audit"])
        self.assertNotIn("proposal", coverage)

    def test_dashboard_links_to_proposals(self):
        html = (ROOT / "platform/index.html").read_text(encoding="utf-8")
        self.assertIn('VIEWS["articles.coverage"]', html)
        self.assertIn('return portfolioArticlePanel(false)+', html)
        self.assertIn('"portfolio_article_coverage"', html)

if __name__ == "__main__":
    unittest.main()
