"""Regression checks for the aggregate-only Phase 6.4 review path."""
import math
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from verify_phase64_hpc_evidence import FILES, recompute_contingency_mi, sha
from verify_phase64_real_results import RUN, verify_bundle


class AggregateReviewTests(unittest.TestCase):
    def test_contingency_mi_known_answers_and_rejects_bad_cells(self):
        raw, adjust, corrected = recompute_contingency_mi([[8, 0], [0, 8]])
        self.assertAlmostEqual(raw, math.log(2))
        self.assertEqual(adjust, 1 / 32)
        self.assertAlmostEqual(corrected, math.log(2) - 1 / 32)
        self.assertEqual(recompute_contingency_mi([[2, 2], [3, 3]]), (0, .05, 0))
        for counts in ([[5, 0]], [[2, -1], [1, 2]], [[1, 2], [0, 0]]):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                recompute_contingency_mi(counts)

    def test_inventory_hash_and_extracted_bytes_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extracted = root / "extracted"
            assessment = extracted / RUN / "assessment"
            assessment.mkdir(parents=True)
            for file in FILES:
                (assessment / file).write_text(file, encoding="utf-8")
            for file in ("application.log", "exit_status"):
                (assessment.parent / file).write_text(file, encoding="utf-8")
            scheduler = extracted / f"{RUN}.scheduler.txt"
            scheduler.write_text("fixture", encoding="utf-8")
            archive, sidecar = root / "result.tar.gz", root / "result.tar.gz.sha256"
            with tarfile.open(archive, "w:gz") as bundle:
                bundle.add(assessment.parent, arcname=f"./{RUN}")
                bundle.add(scheduler, arcname=scheduler.name)
            digest = sha(archive.read_bytes())
            sidecar.write_text(f"{digest}  {archive.name}\n", encoding="ascii")
            self.assertEqual(verify_bundle(archive, sidecar, extracted), (digest, assessment))
            (assessment / "support.csv").write_text("tampered", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "byte mismatch"):
                verify_bundle(archive, sidecar, extracted)
            (assessment / "support.csv").write_text("support.csv", encoding="utf-8")
            (extracted / "unexpected.txt").touch()
            with self.assertRaisesRegex(ValueError, "extracted inventory"):
                verify_bundle(archive, sidecar, extracted)
            sidecar.write_text(f"{'0' * 64}  {archive.name}\n", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "archive SHA256"):
                verify_bundle(archive, sidecar, extracted)


if __name__ == "__main__":
    unittest.main()
