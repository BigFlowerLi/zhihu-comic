from __future__ import annotations

import argparse
import base64
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path
from typing import Any

from .document import DocumentError, parse_document_bytes
from .llm_client import LLMConfigError, LLMRequestError, generate_image, parse_api_config, test_connection
from .llm_storyboard import create_llm_storyboard
from .storyboard import create_storyboard
from .styles import STYLE_PRESETS


MAX_UPLOAD_BYTES = 8 * 1024 * 1024


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zcomic-web",
        description="Run the local Zhihu Comic Lab upload and preview interface.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host.")
    parser.add_argument("--port", type=int, default=8765, help="Bind port.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    server = ThreadingHTTPServer((args.host, args.port), ComicLabHandler)
    url = f"http://{args.host}:{args.port}"
    safe_print(f"Zhihu Comic Lab is running at {url}")
    safe_print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        safe_print("\nStopping server.")
    finally:
        server.server_close()
    return 0


class ComicLabHandler(BaseHTTPRequestHandler):
    server_version = "ZhihuComicLab/0.1"

    def do_GET(self) -> None:
        if self.path in {"/", "/index.html"}:
            self.send_static_file("index.html", "text/html; charset=utf-8")
            return
        if self.path.startswith("/static/"):
            asset_name = self.path.removeprefix("/static/").split("?", 1)[0].split("#", 1)[0]
            self.send_static_file(asset_name)
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:
        if self.path not in {"/api/storyboard", "/api/test-connection", "/api/generate-image"}:
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")
            return

        try:
            payload = self.read_json_payload()
            if self.path == "/api/storyboard":
                response = create_storyboard_response(payload)
            elif self.path == "/api/test-connection":
                response = test_connection_response(payload)
            else:
                response = generate_image_response(payload)
        except (DocumentError, LLMConfigError, LLMRequestError, ValueError, KeyError, json.JSONDecodeError) as exc:
            safe_print(f"ERROR {self.path}: {exc}")
            self.send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return
        except Exception as exc:
            safe_print(f"ERROR {self.path}: Unexpected server error: {exc}")
            self.send_json({"error": f"Unexpected server error: {exc}"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        self.send_json(response)

    def read_json_payload(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            raise ValueError("Request body is empty.")
        if length > MAX_UPLOAD_BYTES * 2:
            raise ValueError("Request is too large.")

        raw = self.rfile.read(length)
        payload = json.loads(raw.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Request body must be a JSON object.")
        return payload

    def send_static_file(self, name: str, content_type: str | None = None) -> None:
        if "/" in name or "\\" in name or name.startswith("."):
            self.send_error(HTTPStatus.BAD_REQUEST, "Invalid asset path")
            return

        web_root = resources.files("zhihu_comic_lab").joinpath("web")
        asset = web_root.joinpath(name)
        if not asset.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Asset not found")
            return

        data = asset.read_bytes()
        guessed_type = content_type or mimetypes.guess_type(name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", guessed_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: Any) -> None:
        safe_print(f"{self.address_string()} - {format % args}")


def create_storyboard_response(payload: dict[str, Any]) -> dict[str, Any]:
    filename = str(payload["filename"])
    content_base64 = str(payload["content_base64"])
    panel_count = int(payload.get("panels", 6))
    style = str(payload.get("style", "zhihu-clean"))
    title = clean_optional_string(payload.get("title"))
    author = clean_optional_string(payload.get("author")) or "Unknown"
    authorized = bool(payload.get("authorized", False))
    use_llm_storyboard = bool(payload.get("use_llm_storyboard", False))
    text_model = clean_optional_string(payload.get("text_model")) or "aws/claude-sonnet-4-6"

    if style not in STYLE_PRESETS:
        raise ValueError(f"Unknown style '{style}'.")

    try:
        data = base64.b64decode(content_base64, validate=True)
    except ValueError as exc:
        raise ValueError("Uploaded file content is not valid base64.") from exc
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Uploaded file is too large.")

    parsed = parse_document_bytes(filename, data)
    warnings: list[str] = []
    if use_llm_storyboard:
        config = parse_api_config(payload.get("api_config"))
        try:
            storyboard = create_llm_storyboard(
                parsed.text,
                config=config,
                model=text_model,
                title=title,
                source_author=author,
                style=style,
                panel_count=panel_count,
                authorized=authorized,
            )
            mode = "llm"
        except LLMRequestError as exc:
            safe_print(f"WARNING /api/storyboard: LLM storyboard failed, falling back: {exc}")
            warnings.append(f"AI 精修分镜失败，已退回快速模式：{exc}")
            storyboard = create_storyboard(
                parsed.text,
                title=title,
                source_author=author,
                style=style,
                panel_count=panel_count,
                authorized=authorized,
            )
            mode = "llm_failed_fallback"
    else:
        storyboard = create_storyboard(
            parsed.text,
            title=title,
            source_author=author,
            style=style,
            panel_count=panel_count,
            authorized=authorized,
        )
        mode = "heuristic"
    return {
        "document": {
            "filename": parsed.filename,
            "extension": parsed.extension,
            "characters": len(parsed.text),
        },
        "mode": mode,
        "warnings": warnings,
        "storyboard": storyboard.to_dict(),
    }


def test_connection_response(payload: dict[str, Any]) -> dict[str, Any]:
    config = parse_api_config(payload.get("api_config"))
    return test_connection(config)


def generate_image_response(payload: dict[str, Any]) -> dict[str, Any]:
    config = parse_api_config(payload.get("api_config"))
    prompt = clean_optional_string(payload.get("prompt"))
    model = clean_optional_string(payload.get("model")) or "gpt-image-2"
    size = clean_optional_string(payload.get("size")) or "1024x1024"
    if not prompt:
        raise ValueError("Prompt is required.")
    if size not in {"1024x1024", "1536x1024", "1024x1536"}:
        raise ValueError("Unsupported image size.")
    return generate_image(config, prompt=prompt, model=model, size=size, timeout=300)


def clean_optional_string(value: Any) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


def safe_print(message: str) -> None:
    try:
        print(message, flush=True)
    except OSError:
        pass


if __name__ == "__main__":
    raise SystemExit(main())
