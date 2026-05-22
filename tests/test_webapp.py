import base64
import unittest
from unittest.mock import patch

from zhihu_comic_lab.llm_client import LLMRequestError
from zhihu_comic_lab.webapp import create_storyboard_response, generate_image_response


class WebappTests(unittest.TestCase):
    def test_create_storyboard_response_from_upload_payload(self):
        content = "# 测试文章\n\n第一段说明问题。第二段出现反转。第三段给出结论。第四段留下余味。"
        payload = {
            "filename": "article.md",
            "content_base64": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            "style": "zhihu-clean",
            "panels": 4,
            "authorized": True,
            "author": "Tester",
        }

        response = create_storyboard_response(payload)

        self.assertEqual(response["document"]["extension"], ".md")
        self.assertEqual(len(response["storyboard"]["panels"]), 4)

    def test_generate_image_response_requires_prompt(self):
        payload = {"api_config": {"key": "test-api-key-1234567890", "url": "https://example.com"}}
        with self.assertRaisesRegex(ValueError, "Prompt is required"):
            generate_image_response(payload)

    def test_generate_image_response_uses_longer_timeout(self):
        payload = {
            "api_config": {"key": "test-api-key-1234567890", "url": "https://example.com"},
            "prompt": "test image",
            "model": "gpt-image-2",
            "size": "1024x1024",
        }
        with patch("zhihu_comic_lab.webapp.generate_image") as generate:
            generate.return_value = {"ok": True, "image": {"type": "url", "value": "https://example.com/a.png"}}
            response = generate_image_response(payload)

        self.assertTrue(response["ok"])
        self.assertEqual(generate.call_args.kwargs["timeout"], 300)

    def test_storyboard_response_falls_back_when_llm_fails(self):
        content = "# 测试文章\n\n第一段说明问题。第二段出现反转。第三段给出结论。第四段留下余味。"
        payload = {
            "filename": "article.md",
            "content_base64": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            "style": "zhihu-clean",
            "panels": 4,
            "authorized": True,
            "author": "Tester",
            "api_config": {"key": "test-api-key-1234567890", "url": "https://example.com"},
            "use_llm_storyboard": True,
        }

        with patch("zhihu_comic_lab.webapp.create_llm_storyboard", side_effect=LLMRequestError("boom")):
            response = create_storyboard_response(payload)

        self.assertEqual(response["mode"], "llm_failed_fallback")
        self.assertEqual(len(response["storyboard"]["panels"]), 4)
        self.assertTrue(response["warnings"])


if __name__ == "__main__":
    unittest.main()
