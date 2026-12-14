import runpy
import tempfile
import unittest
from pathlib import Path

tool = runpy.run_path(str(Path(__file__).with_name("build-compact-views.py")))
transform, manifest, inventory = (tool[k] for k in ("transform", "manifest", "inventory"))


class CompactViews(unittest.TestCase):
    def test_layout_literals_and_formula(self):
        self.assertEqual(transform("606782u 606783 999999u 1606783u 131072u"), "901694u 901695 999999u 1606783u 131072u")
        self.assertIn("(1u << 15u) - (1u << 16u)", transform("NULL_SLOT - 1u - (1u << 17u) - (1u << 18u)"))

    def test_manifest_and_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("no-ray", "nvidia-od"):
                (root / name).mkdir()
            for name in ("a.dxil", "no-ray/b.dxil", "nvidia-od/191ecaed66eea3b1.compute.dxil"):
                (root / name).write_bytes(b"DXBC" + bytes(28))
            (root / "a.views").write_bytes(b"heap\n")
            normal = inventory(root)
            self.assertIn("1000000,901694,901695,32768,65536\n", manifest(normal, normal))
            other = dict(normal)
            other["a.views"] = "00"
            with self.assertRaises(ValueError):
                manifest(normal, other)
            del other["a.views"]
            with self.assertRaises(ValueError):
                manifest(normal, other)


if __name__ == "__main__":
    unittest.main()
