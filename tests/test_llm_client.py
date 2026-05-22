import base64
import socket
import unittest
from unittest.mock import patch

from zhihu_comic_lab.llm_client import (
    LLMRequestError,
    extract_image_result,
    normalize_v1_url,
    parse_api_config,
    request_json,
)


class LLMClientTests(unittest.TestCase):
    def test_parse_newapi_json_config(self):
        config = parse_api_config(
            '{"_type":"newapi_channel_conn","key":"test-api-key-1234567890","url":"https://api.example.com"}'
        )

        self.assertEqual(config.key, "test-api-key-1234567890")
        self.assertEqual(config.v1_url, "https://api.example.com/v1")
        self.assertEqual(config.kind, "newapi_channel_conn")
        self.assertEqual(config.masked_key, "test-a...7890")

    def test_normalize_v1_url_keeps_existing_suffix(self):
        self.assertEqual(normalize_v1_url("https://api.example.com/v1"), "https://api.example.com/v1")

    def test_extract_image_result_supports_url(self):
        result = extract_image_result({"data": [{"url": "https://example.com/image.png"}]})

        self.assertEqual(result["type"], "url")

    def test_extract_image_result_supports_b64(self):
        image = base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode("ascii")
        result = extract_image_result({"data": [{"b64_json": image}]})

        self.assertEqual(result["type"], "data_url")
        self.assertTrue(result["value"].startswith("data:image/png;base64,"))

    def test_request_json_wraps_socket_timeout(self):
        config = parse_api_config({"key": "test-api-key-1234567890", "url": "https://api.example.com"})
        with patch("urllib.request.urlopen", side_effect=socket.timeout("timed out")):
            with self.assertRaisesRegex(LLMRequestError, "Network timeout"):
                request_json(config, "GET", "/models")


if __name__ == "__main__":
    unittest.main()
