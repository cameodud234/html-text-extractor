import tempfile
import unittest
from pathlib import Path

from html_text_extractor import html_to_text, read_html_source


class HtmlToTextTests(unittest.TestCase):
    def test_extracts_main_text_and_ignores_noise(self):
        markup = """
        <html>
          <head>
            <title>Ignored title</title>
            <style>body { color: red; }</style>
            <script>alert("nope")</script>
          </head>
          <body>
            <h1>Example Domain</h1>
            <p>This domain is for use in illustrative examples.</p>
            <img alt="Example diagram" src="diagram.png">
            <noscript>Enable JavaScript</noscript>
          </body>
        </html>
        """

        self.assertEqual(
            html_to_text(markup),
            "Example Domain\n\n"
            "This domain is for use in illustrative examples.\n\n"
            "[Image: Example diagram]",
        )

    def test_normalizes_inline_spacing(self):
        markup = "<p>Hello <strong>there</strong> , friend !</p>"

        self.assertEqual(html_to_text(markup), "Hello there, friend!")

    def test_reads_html_from_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "page.html"
            path.write_text("<h1>Saved page</h1>", encoding="utf-8")

            self.assertEqual(read_html_source(str(path), timeout=1), "<h1>Saved page</h1>")


if __name__ == "__main__":
    unittest.main()
