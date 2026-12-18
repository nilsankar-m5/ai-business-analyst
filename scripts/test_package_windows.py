"""Exercise archive safety using synthetic fixtures and temporary outputs."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
import unittest
from warnings import catch_warnings, simplefilter
from zipfile import ZipFile

import package_windows as release


class PackageTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="release verification ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = "AI-Business-Analyst-v1.0.0"
        self.archive = self.root / (self.folder + ".zip")
        self.entries = {self.folder + "/README.txt": b"synthetic settings"}

    def write(self, entries):
        with catch_warnings(), ZipFile(self.archive, "w") as output:
            simplefilter("ignore", UserWarning)
            for name, data in entries:
                output.writestr(name, data)

    def test_creation_is_repeatable_and_cannot_overwrite(self):
        a, b = self.root / "first", self.root / "second"
        with redirect_stdout(StringIO()):
            release.create(a, self.folder, self.entries)
            release.create(b, self.folder, self.entries)
            release.validate(a / self.archive.name, self.folder, self.entries,
                             a / (self.folder + ".inventory.txt"), a / "SHA256SUMS.txt")
            with self.assertRaisesRegex(ValueError, "exists"):
                release.create(a, self.folder, self.entries)
        for path in a.iterdir():
            self.assertEqual(path.read_bytes(), (b / path.name).read_bytes())

    def test_bad_entries_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            release.path_parts("parent\\outside")
        expected = list(self.entries.items())
        for name, error in [
            ("../outside", "Unsafe"),
            ("C:/outside", "Unsafe"),
            (self.folder + "/file:stream", "Unsafe"),
            (self.folder + "/storage/private.csv", "Unexpected"),
            (expected[0][0], "Duplicate"),
            (expected[0][0].lower(), "Duplicate"),
        ]:
            with self.subTest(name=name):
                self.write([*expected, (name, b"synthetic")])
                with self.assertRaisesRegex(ValueError, error):
                    release.validate(self.archive, self.folder, self.entries)

    def test_missing_entries_and_tampered_sidecars_are_rejected(self):
        self.write([])
        with self.assertRaisesRegex(ValueError, "missing"):
            release.validate(self.archive, self.folder, self.entries)
        self.write(self.entries.items())
        invalid = self.root / "invalid.txt"
        invalid.write_text("0" * 64, encoding="ascii")
        with self.assertRaisesRegex(ValueError, "Inventory"):
            release.validate(self.archive, self.folder, self.entries, inventory=invalid)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            release.validate(self.archive, self.folder, self.entries, checksums=invalid)

    def test_mandatory_file_policy_and_content_screening(self):
        with self.assertRaisesRegex(ValueError, "Excluded"):
            release.check_policy_path("backend/.venv/python.exe")
        with self.assertRaisesRegex(ValueError, "Dataset outside"):
            release.check_policy_path("data/customer.csv")
        with self.assertRaisesRegex(ValueError, "Privacy"):
            release.scan("README.txt", b"sk-" + b"x" * 30)

    def test_real_checkout_and_cli_error_code(self):
        target = self.root / "candidate"
        tool = release.ROOT / "scripts/package_windows.py"
        result = run([sys.executable, str(tool), "create", str(target)], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        archive, = target.glob("*.zip")
        inventory, = target.glob("*.inventory.txt")
        args = [sys.executable, str(tool), "verify", str(archive), "--inventory", str(inventory),
                "--checksums", str(target / "SHA256SUMS.txt")]
        result = run(args, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        result = run([*args, "--expected-sha256", "0" * 64], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"SHA-256", result.stderr)


if __name__ == "__main__":
    unittest.main()
