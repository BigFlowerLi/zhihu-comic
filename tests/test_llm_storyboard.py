import unittest

from zhihu_comic_lab.llm_storyboard import (
    build_article_brief,
    build_storyboard_prompt,
    polish_panel_texts,
    parse_json_object,
    storyboard_from_llm_payload,
)
from zhihu_comic_lab.models import Panel


class LLMStoryboardTests(unittest.TestCase):
    def test_parse_json_object_from_fenced_response(self):
        payload = parse_json_object('```json\n{"title":"测试","panels":[]}\n```')

        self.assertEqual(payload["title"], "测试")

    def test_parse_json_object_with_preamble_and_trailing_commas(self):
        payload = parse_json_object('好的：\n{"title":"测试","panels":[{"x":1,}],}\n谢谢')

        self.assertEqual(payload["panels"][0]["x"], 1)

    def test_storyboard_from_llm_payload(self):
        payload = {
            "title": "便宜 API 的错觉",
            "thesis": "便宜不是魔法，而是风险被转移了。",
            "emotional_engine": "用户想省钱，但害怕把代码和信誉交给陌生中间人。",
            "visual_metaphor": "一张价格标签遮住了后面的账单。",
            "golden_line": "便宜不等于可靠。",
            "panels": [
                {
                    "purpose": "hook",
                    "beat": "价格低得像捡漏。",
                    "joke_or_tension": "价格标签大到挡住后面的风险清单。",
                    "scene": "开发者盯着低价 API 广告，旁边堆着账单和日志。",
                    "camera": "wide shot with price tag foreground",
                    "caption": "便宜先让人心动",
                    "dialogue": "这价格，合理吗？",
                    "visual_prompt": "a Chinese developer staring at an absurdly cheap API price tag",
                    "negative_prompt": "long text, watermark",
                }
            ],
        }
        storyboard = storyboard_from_llm_payload(
            payload,
            fallback_text="第一段。第二段。第三段。这是一篇测试文章。",
            fallback_title="测试",
            source_author="Tester",
            style="zhihu-dry-humor",
            panel_count=4,
            authorized=True,
        )

        self.assertEqual(storyboard.title, "便宜 API 的错觉")
        self.assertEqual(len(storyboard.panels), 4)
        self.assertIn("价格标签", storyboard.panels[0].visual_prompt)

    def test_build_article_brief_is_bounded(self):
        text = "\n\n".join([f"第{i}段，这是一个关于便宜 API 和风险转移的句子。" for i in range(200)])
        brief = build_article_brief(text, title="测试", panel_count=6)

        self.assertLessEqual(len(brief), 7200)
        self.assertIn("高信息量句子", brief)

    def test_storyboard_prompt_requires_readable_simplified_chinese_overlays(self):
        prompt = build_storyboard_prompt(
            "文章简报",
            title="测试",
            style="manga-gag",
            panel_count=6,
            topic_tags=["生活"],
            tone="dry_humor",
        )

        self.assertIn("简体中文", prompt)
        self.assertIn("只看 panels", prompt)
        self.assertIn("每格只讲一个新的信息点", prompt)
        self.assertIn("18-60 个汉字", prompt)
        self.assertIn("不要让图片模型直接渲染中文文字", prompt)

    def test_polish_panel_texts_removes_repeated_filler(self):
        panels = [
            Panel(1, "hook", "问题不是张数，而是安全感。", "scene", "camera", "论证开始失控", "等等，这也能算战力？", "prompt", "negative"),
            Panel(2, "context", "三张纸省，但五张纸更安心。", "scene", "camera", "论证开始失控", "等等，这也能算战力？", "prompt", "negative"),
        ]

        polish_panel_texts(panels)

        self.assertNotEqual(panels[0].caption, panels[1].caption)
        self.assertEqual(panels[0].dialogue, "")
        self.assertEqual(panels[1].dialogue, "")

    def test_polish_panel_texts_replaces_cut_caption_with_essence(self):
        panels = [
            Panel(1, "hook", "开头很宏大。", "scene", "camera", "这是一项关于全人类每日生存质量的课题，涉及流体力学…", "", "prompt", "negative"),
            Panel(2, "context", "数量选择。", "scene", "camera", "第二格", "", "prompt", "negative"),
            Panel(3, "tension", "折叠方式。", "scene", "camera", "第三格", "", "prompt", "negative"),
            Panel(4, "turning_point", "动作方式。", "scene", "camera", "第四格", "", "prompt", "negative"),
            Panel(5, "insight", "方向方式。", "scene", "camera", "第五格", "", "prompt", "negative"),
            Panel(6, "shareable_ending", "最后建议。", "scene", "camera", "第六格", "", "prompt", "negative"),
        ]
        fallback_text = (
            "上厕所应该用几张纸？先说结论，每次建议取2到3节。"
            "折叠优于揉团。正确动作是按压、微旋、轻提，核心是蘸和吸。"
            "方向要从前往后。"
        )

        polish_panel_texts(panels, fallback_text=fallback_text)

        self.assertNotIn("…", panels[0].caption)
        self.assertIn("安全", panels[0].caption)
        self.assertEqual(panels[0].beat, panels[0].caption)
        self.assertIn("2到3节", " ".join(panel.caption for panel in panels))


if __name__ == "__main__":
    unittest.main()
