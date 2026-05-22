from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

from .text import normalize_text


SUPPORTED_EXTENSIONS = {".txt", ".md", ".markdown", ".docx"}


class DocumentError(ValueError):
    """Raised when an uploaded document cannot be read as article text."""


@dataclass(slots=True)
class ParsedDocument:
    filename: str
    text: str
    extension: str


def parse_document_bytes(filename: str, data: bytes) -> ParsedDocument:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise DocumentError(f"Unsupported file type '{extension}'. Supported: {supported}.")
    if not data:
        raise DocumentError("Uploaded file is empty.")

    if extension in {".txt", ".md", ".markdown"}:
        text = decode_text(data)
    elif extension == ".docx":
        text = read_docx_text(data)
    else:
        raise DocumentError(f"Unsupported file type '{extension}'.")

    text = normalize_text(text)
    if len(text) < 20:
        raise DocumentError("Document text is too short to create a useful storyboard.")
    return ParsedDocument(filename=filename, text=text, extension=extension)


def parse_document_path(path: Path) -> ParsedDocument:
    return parse_document_bytes(path.name, path.read_bytes())


def decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def read_docx_text(data: bytes) -> str:
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            xml = archive.read("word/document.xml")
    except KeyError as exc:
        raise DocumentError("DOCX file does not contain word/document.xml.") from exc
    except zipfile.BadZipFile as exc:
        raise DocumentError("Uploaded DOCX file is not a valid zip document.") from exc

    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError as exc:
        raise DocumentError("DOCX document XML could not be parsed.") from exc

    namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs: list[str] = []
    for paragraph in root.findall(".//w:p", namespace):
        parts: list[str] = []
        for node in paragraph.iter():
            if node.tag == f"{{{namespace['w']}}}t" and node.text:
                parts.append(node.text)
            elif node.tag == f"{{{namespace['w']}}}tab":
                parts.append(" ")
            elif node.tag == f"{{{namespace['w']}}}br":
                parts.append("\n")
        line = re.sub(r"[ \t]+", " ", "".join(parts)).strip()
        if line:
            paragraphs.append(line)

    if not paragraphs:
        raise DocumentError("No readable paragraphs were found in the DOCX file.")
    return "\n\n".join(paragraphs)
