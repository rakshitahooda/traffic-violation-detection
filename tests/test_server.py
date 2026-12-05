import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.server import Handler


class TestServerStatic(unittest.TestCase):
    def test_static_files_exist(self):
        root = Path(__file__).resolve().parent.parent
        self.assertTrue((root / "static" / "index.html").exists())
        self.assertTrue((root / "static" / "app.js").exists())
        self.assertTrue((root / "static" / "style.css").exists())

    def test_no_em_dash_in_repo(self):
        root = Path(__file__).resolve().parent.parent
        bad = chr(8212)
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".md", ".html", ".css", ".js", ".txt"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                if bad in text:
                    self.fail(f"Em dash found in {path}")


if __name__ == "__main__":
    unittest.main()
