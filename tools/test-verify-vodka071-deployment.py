import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("verify", Path(__file__).with_name("verify-vodka071-deployment.py"))
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.pack = self.root / "pack"
        self.compiled = self.root / "compiled"
        for name in (verify.SHADOW, "e4a9f58e3acfcf7b.compute"):
            self.write(self.source, f"shaders/replace/{name}.hlsl", b"shader")
            self.write(self.source, f"shaders/nomesh-variants/heap-2097152/{name}.hlsl", b"shader")
        self.write(self.source, "shaders/replace/e4a9f58e3acfcf7b.compute.interface", b"interface")
        for name, origin in verify.expected(self.source).items():
            data = b"DXBC" + bytes(32) if name.endswith(".dxil") else origin.read_bytes()
            self.write(self.pack, name, data)
            self.write(self.compiled, name, data)

    def write(self, root, name, data):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_complete(self):
        self.assertEqual(verify.verify(self.source, self.pack, self.compiled), (7, 6))

    def test_fingerprint_covers_nested_variants_and_exact_metadata(self):
        entries = sorted(verify.expected(self.source))
        encoded = [name.encode() + b"\0" + hashlib.sha256((self.pack / name).read_bytes()).digest()
                   for name in entries]
        expected = hashlib.sha256(b"".join(encoded)).hexdigest()
        self.assertEqual(verify.fingerprint(self.source, self.pack), expected)
        self.write(self.pack, "heap-2097152/" + verify.SHADOW + ".dxil", b"DXBC" + bytes(36))
        self.assertNotEqual(verify.fingerprint(self.source, self.pack), expected)

    def test_missing_interface(self):
        (self.pack / "e4a9f58e3acfcf7b.compute.interface").unlink()
        with self.assertRaisesRegex(ValueError, "missing .*interface"):
            verify.verify(self.source, self.pack)

    def test_stale_shader(self):
        self.write(self.pack, "heap-2097152/" + verify.SHADOW + ".dxil", b"DXBC" + bytes(36))
        with self.assertRaisesRegex(ValueError, "differs from fresh build"):
            verify.verify(self.source, self.pack, self.compiled)

    def test_wrong_metadata(self):
        self.write(self.pack, "e4a9f58e3acfcf7b.compute.interface", b"old")
        with self.assertRaisesRegex(ValueError, "metadata differs"):
            verify.verify(self.source, self.pack)


if __name__ == "__main__":
    unittest.main()
