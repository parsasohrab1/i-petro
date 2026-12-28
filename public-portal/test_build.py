import tempfile
import unittest
from pathlib import Path
from build import build, validate_origin


class PublicPortalTests(unittest.TestCase):
    def test_https_origin_only(self):
        self.assertEqual(validate_origin("https://ipetro.petropala.com/"), "https://ipetro.petropala.com")
        for value in ("http://example.org", "https://127.0.0.1", "https://10.103.29.102", "https://localhost",
                      "https://foo.local", "https://user:pass@example.org", "https://example.org/path",
                      "https://example.org?q=x", "https://example.org#token", "https://example.org:8088"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_origin(value)

    def test_only_public_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            build("https://ipetro.petropala.com", out)
            self.assertEqual(sorted(x.name for x in out.iterdir()), [".nojekyll", "index.html"])
            html = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="https://ipetro.petropala.com/login"', html)
            self.assertNotIn("__IPETRO_ORIGIN__", html)
            self.assertNotIn("<form", html)
            self.assertNotIn("<script", html)


if __name__ == "__main__":
    unittest.main()
