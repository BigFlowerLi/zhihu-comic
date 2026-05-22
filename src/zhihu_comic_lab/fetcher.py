from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

from .text import compact


ZHihu_ANSWER_RE = re.compile(r"/answer/(?P<answer_id>\d+)")


class FetchError(RuntimeError):
    """Raised when an article URL cannot be fetched or parsed."""


@dataclass(slots=True)
class FetchedArticle:
    url: str
    title: str | None
    author: str | None
    text: str


def fetch_article_url(url: str, timeout: int = 20) -> FetchedArticle:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise FetchError("Only http and https URLs are supported.")

    if is_zhihu_answer_url(url):
        try:
            return fetch_zhihu_answer(url, timeout=timeout)
        except FetchError:
            return fetch_generic_page(url, timeout=timeout)

    return fetch_generic_page(url, timeout=timeout)


def is_zhihu_answer_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.netloc.endswith("zhihu.com") and ZHihu_ANSWER_RE.search(parsed.path) is not None


def extract_zhihu_answer_id(url: str) -> str | None:
    match = ZHihu_ANSWER_RE.search(urlparse(url).path)
    return match.group("answer_id") if match else None


def fetch_zhihu_answer(url: str, timeout: int = 20) -> FetchedArticle:
    answer_id = extract_zhihu_answer_id(url)
    if not answer_id:
        raise FetchError("This is not a Zhihu answer URL.")

    api_url = (
        f"https://www.zhihu.com/api/v4/answers/{answer_id}"
        "?include=content,question,author,voteup_count,created_time,updated_time"
    )
    try:
        payload = json.loads(http_get_text(api_url, referer=url, timeout=timeout))
    except (json.JSONDecodeError, FetchError) as exc:
        raise FetchError(f"Could not read Zhihu answer API: {exc}") from exc

    return article_from_zhihu_payload(payload, url=url)


def fetch_generic_page(url: str, timeout: int = 20) -> FetchedArticle:
    html = http_get_text(url, referer=url, timeout=timeout)

    if is_zhihu_answer_url(url):
        answer_id = extract_zhihu_answer_id(url)
        payload = extract_zhihu_payload_from_html(html, answer_id)
        if payload:
            return article_from_zhihu_payload(payload, url=url)

    title = extract_html_title(html)
    text = html_to_text(html)
    if len(text) < 120:
        raise FetchError("The page was fetched, but no readable article body was found.")

    return FetchedArticle(url=url, title=title, author=None, text=text)


def http_get_text(url: str, *, referer: str | None = None, timeout: int = 20) -> str:
    headers = {
        "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.7",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        ),
    }
    if referer:
        headers["Referer"] = referer

    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            return response.read().decode(charset, errors="replace")
    except urllib.error.HTTPError as exc:
        raise FetchError(f"HTTP {exc.code} while reading {url}") from exc
    except urllib.error.URLError as exc:
        raise FetchError(f"Network error while reading {url}: {exc.reason}") from exc


def article_from_zhihu_payload(payload: dict[str, Any], *, url: str) -> FetchedArticle:
    content_html = str(payload.get("content") or "")
    text = html_to_text(content_html)
    if not text:
        raise FetchError("Zhihu payload did not include readable answer content.")

    question = payload.get("question") if isinstance(payload.get("question"), dict) else {}
    author = payload.get("author") if isinstance(payload.get("author"), dict) else {}
    title = question.get("title") if isinstance(question, dict) else None
    author_name = author.get("name") if isinstance(author, dict) else None
    return FetchedArticle(
        url=url,
        title=compact(str(title), 80) if title else None,
        author=compact(str(author_name), 40) if author_name else None,
        text=text,
    )


def extract_zhihu_payload_from_html(html: str, answer_id: str | None) -> dict[str, Any] | None:
    if not answer_id:
        return None

    for script_id in ("js-initialData", "__NEXT_DATA__"):
        data = extract_json_script(html, script_id)
        if data is None:
            continue
        found = find_answer_payload(data, answer_id)
        if found:
            return found

    return None


def extract_json_script(html: str, script_id: str) -> Any | None:
    pattern = re.compile(
        rf"<script[^>]+id=[\"']{re.escape(script_id)}[\"'][^>]*>(?P<json>.*?)</script>",
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(html)
    if not match:
        return None
    raw = unescape(match.group("json")).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def find_answer_payload(value: Any, answer_id: str) -> dict[str, Any] | None:
    if isinstance(value, dict):
        if str(value.get("id")) == answer_id and "content" in value:
            return value
        for child in value.values():
            found = find_answer_payload(child, answer_id)
            if found:
                return found
    elif isinstance(value, list):
        for child in value:
            found = find_answer_payload(child, answer_id)
            if found:
                return found
    return None


def extract_html_title(html: str) -> str | None:
    meta_match = re.search(
        r"<meta[^>]+property=[\"']og:title[\"'][^>]+content=[\"'](?P<title>.*?)[\"']",
        html,
        re.IGNORECASE | re.DOTALL,
    )
    if meta_match:
        return compact(unescape(meta_match.group("title")), 80)

    title_match = re.search(r"<title[^>]*>(?P<title>.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    if title_match:
        return compact(unescape(title_match.group("title")), 80)
    return None


def html_to_text(html: str) -> str:
    parser = ReadableHTMLParser()
    parser.feed(html)
    parser.close()
    return normalize_extracted_text(parser.text())


def normalize_extracted_text(text: str) -> str:
    text = unescape(text)
    text = re.sub(r"[ \t\u3000]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


class ReadableHTMLParser(HTMLParser):
    block_tags = {
        "address",
        "article",
        "aside",
        "blockquote",
        "br",
        "div",
        "figcaption",
        "footer",
        "h1",
        "h2",
        "h3",
        "h4",
        "header",
        "li",
        "main",
        "p",
        "section",
        "tr",
    }

    ignored_tags = {"script", "style", "noscript", "svg"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._ignored_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.ignored_tags:
            self._ignored_depth += 1
            return
        if self._ignored_depth:
            return
        if tag in self.block_tags:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.ignored_tags and self._ignored_depth:
            self._ignored_depth -= 1
            return
        if self._ignored_depth:
            return
        if tag in self.block_tags:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._ignored_depth:
            return
        cleaned = data.strip()
        if cleaned:
            self._parts.append(cleaned)
            self._parts.append(" ")

    def text(self) -> str:
        return "".join(self._parts)
