"""Tests for desktop_app.build_app_html asset and font bundling."""

import unittest
from pathlib import Path

from desktop_app import build_app_html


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


if __name__ == "__main__":
    unittest.main()
