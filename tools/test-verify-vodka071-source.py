import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("verify", Path(__file__).with_name("verify-vodka071-source.py"))
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class SourceVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.file = self.source / "host.rs"
        self.file.write_bytes(b"verified")
        self.ledger = self.root / "ledger.json"
        self.data = {"source_tree": "pinned", "source_files_sha256": {"host.rs": hashlib.sha256(b"verified").hexdigest()}}
        self.write_ledger()

    def write_ledger(self):
        self.ledger.write_text(json.dumps(self.data), encoding="utf-8")

    def test_valid(self):
        self.assertEqual(verify.verify(self.source, self.ledger, "pinned"), 1)

    def test_modified(self):
        self.file.write_bytes(b"old")
        with self.assertRaisesRegex(ValueError, "content differs"):
            verify.verify(self.source, self.ledger, "pinned")

    def test_missing(self):
        self.file.unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            verify.verify(self.source, self.ledger, "pinned")

    def test_wrong_tree(self):
        with self.assertRaisesRegex(ValueError, "expected"):
            verify.verify(self.source, self.ledger, "other")

    def test_legacy_ledger(self):
        del self.data["source_files_sha256"]
        self.write_ledger()
        with self.assertRaisesRegex(ValueError, "no source manifest"):
            verify.verify(self.source, self.ledger, "pinned")

if __name__ == "__main__":
    unittest.main()
