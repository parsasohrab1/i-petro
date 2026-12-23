from pathlib import Path
import tempfile
import unittest
import zipfile

from agent.manuscript_quality_gate import scan

class ManuscriptQualityGateTests(unittest.TestCase):
    def test_scan_never_auto_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.docx"
            document = """<?xml version="1.0" encoding="UTF-8"?>
            <w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
              <w:body><w:p><w:r><w:t>Methods</w:t></w:r></w:p>
              <w:p><w:r><w:t>Sample size n=50</w:t></w:r></w:p></w:body></w:document>"""
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("word/document.xml", document)
            result = scan(path)
            self.assertEqual(result["outcome"], "NOT_ASSESSED")
            self.assertTrue(all(v == "NOT_ASSESSED" for v in result["criteria"].values()))
            self.assertTrue(result["presence_hints"]["methods_heading"])

if __name__ == "__main__":
    unittest.main()
