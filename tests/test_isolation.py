"""Rule 11: labels are read only by the grader. The checker must pass on the real code and fail on bad code."""
import shutil
import tempfile
import unittest
from pathlib import Path

try:
    from tests import isolation
except ImportError:
    import isolation

PKG = Path(__file__).resolve().parent.parent / "substitute"


class RealCode(unittest.TestCase):
    def test_real_package_is_isolated(self):
        violations, visible = isolation.check(PKG)
        self.assertEqual(violations, [])
        for required in ("substitute.websnap", "substitute.roster", "substitute.vendors.base",
                         "substitute.vendors.apollo", "substitute.vendors.companyenrich",
                         "substitute.vendors.cache", "substitute.vendors.record"):
            self.assertIn(required, visible)


class SeededViolations(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.pkg = self.tmp / "substitute"
        shutil.copytree(PKG, self.pkg, ignore=shutil.ignore_patterns("__pycache__"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def violations_with(self, relpath: str, source: str) -> list[str]:
        target = self.pkg / relpath
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding="utf-8")
        return isolation.check(self.pkg)[0]

    def test_prompt_builder_importing_grader_fails(self):
        v = self.violations_with("prompts.py", "from .grading import grade_answer\n")
        self.assertTrue(any("substitute.prompts reaches substitute.grading" in x for x in v), v)

    def test_absolute_and_submodule_imports_fail(self):
        v = self.violations_with("tools.py", "import substitute.truth\n")
        self.assertTrue(any("substitute.tools reaches substitute.truth" in x for x in v), v)
        v = self.violations_with("policies.py", "from substitute import grading\n")
        self.assertTrue(any("substitute.policies reaches substitute.grading" in x for x in v), v)

    def test_transitive_import_fails(self):
        (self.pkg / "helper_x.py").write_text("from . import truth\n", encoding="utf-8")
        v = self.violations_with("adapters/mock.py", "from ..helper_x import *\n")
        self.assertTrue(any("helper_x -> substitute.truth" in x for x in v), v)

    def test_reading_truth_path_fails(self):
        v = self.violations_with("runner.py", "def f():\n    return open('truth/labels.csv').read()\n")
        self.assertTrue(any("refers to labels or truth/" in x for x in v), v)

    def test_dynamic_import_fails(self):
        v = self.violations_with("ledger.py", "import importlib\nm = importlib.import_module('x' + 'y')\n")
        self.assertTrue(any("dynamic import" in x for x in v), v)

    def test_websnap_reading_truth_fails(self):
        src = (self.pkg / "websnap.py").read_text(encoding="utf-8") + "\nLABELS = 'truth/labels.csv'\n"
        v = self.violations_with("websnap.py", src)
        self.assertTrue(any(x.startswith("substitute.websnap") for x in v), v)


if __name__ == "__main__":
    unittest.main()
