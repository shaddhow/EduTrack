"""Tests for desktop_app.build_app_html asset and font bundling."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop_app import build_app_html
from modules.offline_llm import _resolve_root_dir


class TestDesktopBundle(unittest.TestCase):
    def test_build_app_html_inlines_styles_fonts_and_scripts(self):
        web_ui_dir = Path(__file__).resolve().parent.parent / "web_ui"
        html = build_app_html(web_ui_dir)

        self.assertNotIn('<link rel="stylesheet" href="styles.css">', html)
        self.assertIn("<style>", html)
        self.assertIn("data:font/woff2;base64,", html)
        self.assertNotIn('<script src="app.js"></script>', html)
        self.assertNotIn('<script src="assets/chart.umd.min.js"></script>', html)
        self.assertIn("Inter", html)
        self.assertIn("JetBrains Mono", html)

    def test_resolve_root_dir_prefers_frozen_exe_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bin").mkdir()
            (root / "models").mkdir()
            fake_exe = root / "EduTrack.exe"
            with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(fake_exe)):
                self.assertEqual(_resolve_root_dir().resolve(), root.resolve())


if __name__ == "__main__":
    unittest.main()
