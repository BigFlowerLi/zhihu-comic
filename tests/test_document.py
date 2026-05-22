import unittest
import zipfile
from io import BytesIO

from zhihu_comic_lab.document import DocumentError, parse_document_bytes


class DocumentTests(unittest.TestCase):
    def test_parse_markdown_bytes(self):
        document = parse_document_bytes("article.md", "# 标题\n\n这是第一段。这里有足够内容生成分镜。".encode("utf-8"))

        self.assertEqual(document.extension, ".md")
        self.assertIn("标题", document.text)

    def test_reject_unsupported_file(self):
        with self.assertRaisesRegex(DocumentError, "Unsupported file type"):
            parse_document_bytes("article.pdf", b"fake")

    def test_parse_minimal_docx(self):
        xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>第一段文字。</w:t></w:r></w:p>
    <w:p><w:r><w:t>第二段文字足够长，可以生成漫画分镜。</w:t></w:r></w:p>
  </w:body>
</w:document>"""
        buffer = BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("word/document.xml", xml)

        document = parse_document_bytes("article.docx", buffer.getvalue())

        self.assertEqual(document.extension, ".docx")
        self.assertIn("第二段文字", document.text)


if __name__ == "__main__":
    unittest.main()
