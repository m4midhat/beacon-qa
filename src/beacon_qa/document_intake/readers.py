"""Turns whatever requirements material someone hands us into plain text.

One dispatcher, one function per format. Anything added later (another
markup format, another archive type) is a new branch in `read_source` and a
new `_read_*` function — nothing else in the pipeline needs to know formats
exist.
"""

from __future__ import annotations

import json
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_SUFFIXES = {
    ".docx", ".pdf", ".html", ".htm", ".md", ".markdown",
    ".txt", ".json", ".xml", ".zip",
}


@dataclass
class RequirementsDocument:
    source: str
    text: str


def _read_docx(path: Path) -> str:
    from docx import Document

    document = Document(str(path))
    parts: list[str] = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            parts.append(paragraph.text.strip())
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


def _read_html(path: Path) -> str:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)


def _read_plain(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def _read_json(path: Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8"))
    return json.dumps(data, indent=2, ensure_ascii=False)


def _read_xml(path: Path) -> str:
    tree = ET.parse(str(path))
    lines: list[str] = []

    def walk(element: ET.Element, depth: int = 0) -> None:
        label = element.tag.split("}")[-1]  # drop XML namespace noise
        text = (element.text or "").strip()
        attrs = " ".join(f'{k}="{v}"' for k, v in element.attrib.items())
        header = f"{'  ' * depth}{label}" + (f" ({attrs})" if attrs else "")
        if text:
            header += f": {text}"
        lines.append(header)
        for child in element:
            walk(child, depth + 1)

    walk(tree.getroot())
    return "\n".join(lines)


_READERS = {
    ".docx": _read_docx,
    ".pdf": _read_pdf,
    ".html": _read_html,
    ".htm": _read_html,
    ".md": _read_plain,
    ".markdown": _read_plain,
    ".txt": _read_plain,
    ".json": _read_json,
    ".xml": _read_xml,
}


def read_source(path: str | Path) -> list[RequirementsDocument]:
    """Reads one file and returns one document, or — for an archive — one
    document per supported file found inside it."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"requirements source not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".zip":
        return _read_zip(path)
    if suffix not in _READERS:
        raise ValueError(
            f"unsupported requirements format '{suffix}' for {path.name}; "
            f"supported: {sorted(SUPPORTED_SUFFIXES)}"
        )
    return [RequirementsDocument(source=str(path), text=_READERS[suffix](path))]


def _read_zip(path: Path) -> list[RequirementsDocument]:
    documents: list[RequirementsDocument] = []
    with tempfile.TemporaryDirectory(prefix="beacon_qa_zip_") as tmp:
        tmp_dir = Path(tmp)
        with zipfile.ZipFile(path) as archive:
            archive.extractall(tmp_dir)
        for member in sorted(tmp_dir.rglob("*")):
            if member.is_file() and member.suffix.lower() in _READERS:
                documents.extend(read_source(member))
                # Relabel the source so it reads as "archive.zip -> inner/path"
                # rather than a temp-dir path that won't exist after this call.
                relative = member.relative_to(tmp_dir)
                documents[-1].source = f"{path.name} -> {relative.as_posix()}"
    return documents


def read_many(paths: list[str | Path]) -> list[RequirementsDocument]:
    documents: list[RequirementsDocument] = []
    for path in paths:
        documents.extend(read_source(path))
    return documents


def combine(documents: list[RequirementsDocument]) -> str:
    sections = []
    for doc in documents:
        sections.append(f"=== Source: {doc.source} ===\n{doc.text.strip()}")
    return "\n\n".join(sections)
