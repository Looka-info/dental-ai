"""Weight-free integrity checks that run in CI without private assets.

The trained-model suites (test_flow.py, test_conditions.py, test_detector.py)
need local weights, sample radiographs and PyTorch, which are excluded from
GitHub on purpose, so they stay local-only. These checks guard the public
record instead: metrics files, the Hugging Face link, chart assets, and the
rule that weights, datasets and secrets never enter the repository.
"""
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class PublicRecordTests(unittest.TestCase):
    def test_readme_links_hugging_face_model_and_charts(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "huggingface.co/Looka-info/dentalguard-panoramic-detector", readme
        )
        for chart in (
            "docs/assets/segmentation-metrics.svg",
            "docs/assets/internal-vs-external.svg",
            "docs/assets/condition-ap-by-label.svg",
        ):
            self.assertIn(chart, readme)
            self.assertTrue((ROOT / chart).is_file(), chart)

    def test_readme_keeps_research_only_warning(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("No clinical validation", readme)
        self.assertIn("de-identified", readme)

    def test_metrics_json_is_valid(self):
        for name in ("metrics.json", "conditions.json", "detector.json"):
            data = json.loads((ROOT / "models" / name).read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict, name)

    def test_no_weights_datasets_or_secrets_tracked(self):
        banned_suffixes = {".pt", ".pth", ".safetensors", ".onnx", ".db", ".dcm"}
        offenders = [
            str(p.relative_to(ROOT))
            for p in ROOT.rglob("*")
            if p.is_file()
            and ".git" not in p.parts
            and "node_modules" not in p.parts
            and p.suffix.lower() in banned_suffixes
        ]
        self.assertEqual(offenders, [])
        self.assertFalse((ROOT / ".env").exists())


if __name__ == "__main__":
    unittest.main()
