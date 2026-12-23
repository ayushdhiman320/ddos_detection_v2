"""Generated-only bridge failure cases and the GPU probe logic on CPU."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from verify_binary_target_compat import check_generated, export_generated


class GeneratedBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="portable-b-test-")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve()
        cls.bridge = cls.root / "bridge"
        export_generated(cls.bridge, portable_test=True)

    def test_generated_state_roundtrip_and_producer_mode(self):
        result = check_generated(self.bridge, portable_test=True)
        self.assertEqual(set(result), {"ML1", "ML2", "ML3"})
        self.assertTrue(all(r["vectors_compared"] == 16 for r in result.values()))
        with self.assertRaisesRegex(ValueError, "verification mode"):
            check_generated(self.bridge)

    def test_modified_artifact_refused(self):
        copy = self.root / "changed"
        shutil.copytree(self.bridge, copy)
        artifact = copy / "ML2" / "preprocessing_b.json"
        artifact.write_bytes(artifact.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "producer artifact checksum"):
            check_generated(copy, portable_test=True)

    def test_gpu_probe_logic_on_local_cpu(self):
        from verify_binary_gpu_synthetic import exercise
        result = exercise("cpu")
        self.assertEqual(result["device"], "cpu")
        self.assertEqual(set(result["models"]), {"DL1", "DL2"})
        self.assertTrue(all(r["checkpoint_reload"] and r["deterministic_forward_backward"]
                            and r["peak_device_allocated_bytes"] is None for r in result["models"].values()))
