import unittest

from zhihu_comic_lab.fetcher import (
    article_from_zhihu_payload,
    extract_html_title,
    extract_zhihu_answer_id,
    html_to_text,
)


class FetcherTests(unittest.TestCase):
    def test_extract_zhihu_answer_id(self):
        url = "https://www.zhihu.com/question/1/answer/2039744855442712531"
        self.assertEqual(extract_zhihu_answer_id(url), "2039744855442712531")

    def test_html_to_text_removes_scripts(self):
        html = "<main><h1>标题</h1><script>bad()</script><p>第一段。</p><p>第二段。</p></main>"
        text = html_to_text(html)

        self.assertIn("标题", text)
        self.assertIn("第一段。", text)
        self.assertNotIn("bad", text)

    def test_article_from_zhihu_payload(self):
        payload = {
            "id": 123,
            "content": "<p>这是正文。</p>",
            "question": {"title": "一个问题"},
            "author": {"name": "作者"},
        }
        article = article_from_zhihu_payload(payload, url="https://example.com")

        self.assertEqual(article.title, "一个问题")
        self.assertEqual(article.author, "作者")
        self.assertEqual(article.text, "这是正文。")

    def test_extract_html_title(self):
        self.assertEqual(extract_html_title("<title>测试标题</title>"), "测试标题")


if __name__ == "__main__":
    unittest.main()
