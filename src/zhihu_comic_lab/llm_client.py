from __future__ import annotations

import base64
import json
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse


class LLMConfigError(ValueError):
    """Raised when an API config cannot be parsed or used."""


class LLMRequestError(RuntimeError):
    """Raised when the upstream API returns an error."""


@dataclass(slots=True)
class APIConfig:
    key: str
    base_url: str
    kind: str = "openai_compatible"

    @property
    def masked_key(self) -> str:
        if len(self.key) <= 12:
            return "***"
        return f"{self.key[:6]}...{self.key[-4:]}"

    @property
    def v1_url(self) -> str:
        return normalize_v1_url(self.base_url)


def parse_api_config(value: Any) -> APIConfig:
    if isinstance(value, dict):
        data = value
    else:
        raw = str(value or "").strip()
        if not raw:
            raise LLMConfigError("API config is empty.")
        if raw.startswith("{"):
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise LLMConfigError("API config JSON is invalid.") from exc
            if not isinstance(parsed, dict):
                raise LLMConfigError("API config JSON must be an object.")
            data = parsed
        else:
            raise LLMConfigError("Paste a JSON config with key and url.")

    key = str(data.get("key") or data.get("api_key") or "").strip()
    url = str(data.get("url") or data.get("base_url") or "").strip()
    kind = str(data.get("_type") or data.get("type") or "openai_compatible").strip()

    if not key:
        raise LLMConfigError("API config is missing 'key'.")
    if not url:
        raise LLMConfigError("API config is missing 'url'.")
    validate_base_url(url)
    return APIConfig(key=key, base_url=url.rstrip("/"), kind=kind)


def validate_base_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise LLMConfigError("API url must start with http:// or https://.")
    if not parsed.netloc:
        raise LLMConfigError("API url is missing a host.")


def normalize_v1_url(base_url: str) -> str:
    trimmed = base_url.rstrip("/")
    if trimmed.endswith("/v1"):
        return trimmed
    return f"{trimmed}/v1"


def test_connection(config: APIConfig, timeout: int = 20) -> dict[str, Any]:
    response = request_json(config, "GET", "/models", timeout=timeout)
    models = response.get("data", [])
    model_ids = []
    if isinstance(models, list):
        for item in models[:20]:
            if isinstance(item, dict) and item.get("id"):
                model_ids.append(str(item["id"]))
    return {
        "ok": True,
        "base_url": config.v1_url,
        "key": config.masked_key,
        "model_count": len(models) if isinstance(models, list) else None,
        "models": model_ids,
    }


def generate_image(
    config: APIConfig,
    *,
    prompt: str,
    model: str,
    size: str = "1024x1024",
    timeout: int = 300,
) -> dict[str, Any]:
    body = {
        "model": model,
        "prompt": prompt,
        "size": size,
        "n": 1,
    }
    response = request_json(config, "POST", "/images/generations", body=body, timeout=timeout)
    image = extract_image_result(response)
    return {
        "ok": True,
        "model": model,
        "size": size,
        "image": image,
    }


def chat_completion(
    config: APIConfig,
    *,
    model: str,
    messages: list[dict[str, str]],
    temperature: float = 0.4,
    max_tokens: int = 2600,
    timeout: int = 120,
) -> str:
    body = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    response = request_json(config, "POST", "/chat/completions", body=body, timeout=timeout)
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices:
        raise LLMRequestError("Chat response did not contain choices[0].")
    first = choices[0]
    if not isinstance(first, dict):
        raise LLMRequestError("Chat response choices[0] is not an object.")
    message = first.get("message")
    if isinstance(message, dict) and message.get("content") is not None:
        content = message["content"]
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, dict) and item.get("text"):
                    parts.append(str(item["text"]))
            if parts:
                return "\n".join(parts)
    if first.get("text"):
        return str(first["text"])
    raise LLMRequestError("Chat response did not include message content.")


def request_json(
    config: APIConfig,
    method: str,
    path: str,
    *,
    body: dict[str, Any] | None = None,
    timeout: int = 30,
) -> dict[str, Any]:
    url = f"{config.v1_url}{path}"
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {config.key}",
        "Content-Type": "application/json",
        "User-Agent": "ZhihuComicLab/0.1",
    }
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise LLMRequestError(format_upstream_error(exc.code, detail)) from exc
    except urllib.error.URLError as exc:
        raise LLMRequestError(f"Network error: {exc.reason}") from exc
    except (TimeoutError, socket.timeout) as exc:
        raise LLMRequestError(f"Network timeout while reading {url}") from exc
    except OSError as exc:
        raise LLMRequestError(f"Network error while reading {url}: {exc}") from exc

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LLMRequestError("Upstream returned non-JSON response.") from exc
    if not isinstance(payload, dict):
        raise LLMRequestError("Upstream JSON response must be an object.")
    return payload


def extract_image_result(response: dict[str, Any]) -> dict[str, str]:
    data = response.get("data")
    if not isinstance(data, list) or not data:
        raise LLMRequestError("Image response did not contain data[0].")

    first = data[0]
    if not isinstance(first, dict):
        raise LLMRequestError("Image response data[0] is not an object.")

    if first.get("url"):
        return {"type": "url", "value": str(first["url"])}

    b64 = first.get("b64_json") or first.get("base64")
    if b64:
        mime = infer_image_mime(str(b64))
        return {"type": "data_url", "value": f"data:{mime};base64,{b64}"}

    raise LLMRequestError("Image response did not include url or b64_json.")


def infer_image_mime(raw_base64: str) -> str:
    try:
        header = base64.b64decode(raw_base64[:64], validate=False)
    except Exception:
        return "image/png"
    if header.startswith(b"\xff\xd8"):
        return "image/jpeg"
    if header.startswith(b"RIFF") and b"WEBP" in header[:16]:
        return "image/webp"
    return "image/png"


def format_upstream_error(status: int, detail: str) -> str:
    try:
        payload = json.loads(detail)
    except json.JSONDecodeError:
        payload = None
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            message = error.get("message") or error.get("code") or payload
            return f"Upstream HTTP {status}: {message}"
        if error:
            return f"Upstream HTTP {status}: {error}"
    brief = detail.strip().replace("\n", " ")[:300]
    return f"Upstream HTTP {status}: {brief or 'empty error body'}"
