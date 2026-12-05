"""Tests for desktop app metadata, AboutDialog, ICO icon generator, and packaging files."""

from pathlib import Path
import struct
import unittest

from PySide6.QtWidgets import QApplication

from core.meta import APP_AUMID, APP_ID, APP_NAME, APP_VERSION, REPO_URL
from scripts.generate_icon import build_ico_bytes
from ui.about_dialog import AboutDialog

_APP = QApplication.instance() or QApplication([])
_ROOT = Path(__file__).resolve().parent.parent


class PackagingAndDesktopAppTests(unittest.TestCase):
    def test_app_metadata_and_about_dialog(self) -> None:
        self.assertTrue(APP_NAME)
        self.assertTrue(APP_ID)
        self.assertTrue(APP_AUMID)
        self.assertTrue(APP_VERSION)
        self.assertTrue(REPO_URL.startswith("https://github.com/"))

        dlg = AboutDialog(always_on_top=False)
        self.assertIn(APP_NAME, dlg.windowTitle())
        dlg.close()

    def test_ico_generator_produces_valid_multi_size_ico(self) -> None:
        sizes = (16, 32, 64)
        ico = build_ico_bytes(sizes=sizes)
        reserved, img_type, count = struct.unpack("<HHH", ico[:6])
        self.assertEqual(reserved, 0)
        self.assertEqual(img_type, 1)
        self.assertEqual(count, len(sizes))

        # Verify each directory entry points to a valid embedded PNG stream
        for idx in range(count):
            entry = ico[6 + idx * 16 : 6 + (idx + 1) * 16]
            _, _, _, _, planes, bpp, size, offset = struct.unpack("<BBBBHHII", entry)
            self.assertEqual(planes, 1)
            self.assertEqual(bpp, 32)
            self.assertGreater(size, 50)
            self.assertEqual(ico[offset : offset + 4], b"\x89PNG")

    def test_required_packaging_and_opensource_files_exist(self) -> None:
        required = (
            "LICENSE",
            ".gitignore",
            "CHANGELOG.md",
            "README.md",
            "SECURITY.md",
            "pyproject.toml",
            "requirements.txt",
            "build_exe.ps1",
            "assets/icon.svg",
            "packaging/MoyuSalaryCard.spec",
            "packaging/version_info.txt",
            "packaging/MoyuSalaryCard.iss",
            ".github/workflows/ci.yml",
            ".github/workflows/release.yml",
        )
        for rel in required:
            with self.subTest(file=rel):
                self.assertTrue((_ROOT / rel).is_file(), f"Missing {rel}")

    def test_packaging_hardening_and_release_security_controls(self) -> None:
        spec_text = (_ROOT / "packaging" / "MoyuSalaryCard.spec").read_text(encoding="utf-8")
        self.assertIn("upx=False", spec_text)
        self.assertNotIn("upx=True", spec_text)

        release_text = (_ROOT / ".github" / "workflows" / "release.yml").read_text(
            encoding="utf-8"
        )
        for token in (
            "id-token: write",
            "attestations: write",
            "actions/attest-build-provenance@v2",
            "signpath/github-action-submit-signing-request@v3",
        ):
            with self.subTest(release_token=token):
                self.assertIn(token, release_text)

        security_text = (_ROOT / "SECURITY.md").read_text(encoding="utf-8")
        for token in (
            "## Privacy Policy",
            "## Code Signing Policy",
            "SignPath Foundation",
        ):
            with self.subTest(security_token=token):
                self.assertIn(token, security_text)


if __name__ == "__main__":
    unittest.main()
