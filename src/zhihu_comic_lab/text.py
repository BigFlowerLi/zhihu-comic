from __future__ import annotations

import re


HEADING_RE = re.compile(r"^\s{0,3}#{1,2}\s+(?P<title>.+?)\s*$")
SENTENCE_BOUNDARY_RE = re.compile(r"(?<=[。！？!?；;])\s+|(?<=[。！？!?；;])")
MARKDOWN_NOISE_RE = re.compile(r"!\[[^\]]*]\([^)]*\)|\[[^\]]+]\([^)]*\)|`{1,3}")


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = MARKDOWN_NOISE_RE.sub("", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_title(text: str, fallback: str = "Untitled Article") -> str:
    for line in text.splitlines():
        match = HEADING_RE.match(line)
        if match:
            return compact(match.group("title"), 60)
    for line in text.splitlines():
        stripped = line.strip(" #\t")
        if stripped:
            return compact(stripped, 60)
    return fallback


def split_paragraphs(text: str) -> list[str]:
    normalized = normalize_text(text)
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", normalized)]
    return [part for part in paragraphs if meaningful(part)]


def split_sentences(text: str) -> list[str]:
    normalized = normalize_text(text)
    raw_parts: list[str] = []
    for paragraph in split_paragraphs(normalized):
        raw_parts.extend(SENTENCE_BOUNDARY_RE.split(paragraph))

    sentences: list[str] = []
    for part in raw_parts:
        cleaned = compact(part, 120)
        if meaningful(cleaned):
            sentences.append(cleaned)
    return sentences


def meaningful(text: str) -> bool:
    stripped = text.strip()
    if len(stripped) < 2:
        return False
    if stripped.startswith(("---", "===")):
        return False
    return True


def compact(text: str, limit: int = 80) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: max(0, limit - 1)].rstrip("，,。.;；、 ") + "…"
