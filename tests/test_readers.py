import json
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beacon_qa.document_intake import readers  # noqa: E402


class ReaderTests(unittest.TestCase):
    def setUp(self):
        import tempfile

        self.tmp_dir = Path(tempfile.mkdtemp(prefix="beacon_qa_reader_test_"))

    def test_markdown_and_txt_are_read_verbatim(self):
        md_path = self.tmp_dir / "spec.md"
        md_path.write_text("# Heading\n\nBody text.", encoding="utf-8")
        docs = readers.read_source(md_path)
        self.assertEqual(len(docs), 1)
        self.assertIn("Body text.", docs[0].text)

    def test_json_is_pretty_printed(self):
        json_path = self.tmp_dir / "data.json"
        json_path.write_text(json.dumps({"feature": "redeem", "steps": [1, 2]}), encoding="utf-8")
        docs = readers.read_source(json_path)
        self.assertIn("feature", docs[0].text)
        self.assertIn("redeem", docs[0].text)

    def test_html_strips_tags_and_scripts(self):
        html_path = self.tmp_dir / "page.html"
        html_path.write_text(
            "<html><body><script>evil()</script><h1>Title</h1><p>Hello</p></body></html>",
            encoding="utf-8",
        )
        docs = readers.read_source(html_path)
        self.assertIn("Title", docs[0].text)
        self.assertIn("Hello", docs[0].text)
        self.assertNotIn("evil", docs[0].text)

    def test_xml_walks_nested_elements(self):
        xml_path = self.tmp_dir / "req.xml"
        xml_path.write_text(
            "<requirements><item priority=\"high\">Login must support SSO</item></requirements>",
            encoding="utf-8",
        )
        docs = readers.read_source(xml_path)
        self.assertIn("Login must support SSO", docs[0].text)
        self.assertIn("priority=\"high\"", docs[0].text)

    def test_zip_expands_every_supported_file_inside(self):
        zip_path = self.tmp_dir / "bundle.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            archive.writestr("notes.md", "Some notes")
            archive.writestr("data.json", json.dumps({"a": 1}))
            archive.writestr("ignore.bin", b"\x00\x01")

        docs = readers.read_source(zip_path)
        sources = [d.source for d in docs]
        self.assertEqual(len(docs), 2)  # the .bin file is skipped
        self.assertTrue(any("notes.md" in s for s in sources))
        self.assertTrue(any("data.json" in s for s in sources))

    def test_unsupported_suffix_raises(self):
        bad_path = self.tmp_dir / "image.png"
        bad_path.write_bytes(b"\x89PNG")
        with self.assertRaises(ValueError):
            readers.read_source(bad_path)

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            readers.read_source(self.tmp_dir / "does_not_exist.md")

    def test_combine_labels_each_source(self):
        docs = [
            readers.RequirementsDocument(source="a.md", text="first"),
            readers.RequirementsDocument(source="b.md", text="second"),
        ]
        combined = readers.combine(docs)
        self.assertIn("Source: a.md", combined)
        self.assertIn("Source: b.md", combined)
        self.assertIn("first", combined)
        self.assertIn("second", combined)


if __name__ == "__main__":
    unittest.main()
