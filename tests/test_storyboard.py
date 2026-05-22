import unittest

from zhihu_comic_lab.storyboard import create_storyboard


class StoryboardTests(unittest.TestCase):
    def test_create_storyboard_panel_count(self):
        text = "第一段说明问题。第二段出现反转。第三段给出结论。第四段留下余味。"
        storyboard = create_storyboard(text, panel_count=4, authorized=True)

        self.assertEqual(len(storyboard.panels), 4)
        self.assertEqual(storyboard.compliance_notes[0].status, "pass")

    def test_create_storyboard_requires_reasonable_panel_count(self):
        text = "这是一个测试。"
        with self.assertRaisesRegex(ValueError, "between 4 and 12"):
            create_storyboard(text, panel_count=3)

    def test_manga_gag_fallback_has_manga_prompt(self):
        text = "上厕所应该用几张纸？有人从成本、舒适度和安全感三个角度认真分析。结论并不复杂，但过程很严肃。"
        storyboard = create_storyboard(text, panel_count=4, style="manga-gag", authorized=True)

        self.assertEqual(len(storyboard.panels), 4)
        self.assertIn("speed lines", storyboard.panels[0].visual_prompt)
        self.assertIn("gross bathroom details", storyboard.panels[0].negative_prompt)
        self.assertIn("extra hands", storyboard.panels[0].negative_prompt)
        self.assertEqual(len({panel.dialogue for panel in storyboard.panels}), 4)
        self.assertNotIn("等等，这也能算战力？", [panel.dialogue for panel in storyboard.panels])

    def test_toilet_paper_article_uses_complete_essence_points(self):
        text = (
            "上厕所应该用几张纸？先说结论，每次建议取2到3节。"
            "一节太薄，四节以上浪费且失去触感。折叠优于揉团，受力更均匀。"
            "正确动作是按压、微旋、轻提，核心是蘸和吸，不是来回刮蹭。"
            "方向要从前往后，力度要轻。通常两三次解决，第三次仍不干净就换水洗或湿纸巾。"
        )
        storyboard = create_storyboard(text, panel_count=6, style="manga-gag", authorized=True)
        captions = " ".join(panel.caption for panel in storyboard.panels)

        self.assertIn("2到3节", captions)
        self.assertIn("折叠", captions)
        self.assertIn("按压", captions)
        self.assertIn("从前往后", captions)
        self.assertNotIn("…", captions)
        self.assertIn("折叠", storyboard.panels[2].beat)
        self.assertIn("folded square", storyboard.panels[2].visual_prompt)
        self.assertIn("press", storyboard.panels[3].visual_prompt)

    def test_anime_color_heroine_style_mentions_adult(self):
        text = "上厕所应该用几张纸？这件事被认真分析成了生活风险管理问题。"
        storyboard = create_storyboard(text, panel_count=4, style="anime-color-heroine", authorized=True)

        self.assertIn("adult heroine", storyboard.panels[0].visual_prompt)
        self.assertIn("no minors", storyboard.panels[0].visual_prompt)

    def test_anime_color_heroine_has_distinct_comic_text(self):
        text = (
            "上厕所应该用几张纸？先说结论，每次建议取2到3节。"
            "折叠优于揉团。正确动作是按压、微旋、轻提。"
            "方向要从前往后，第三次仍不干净就换水洗或湿纸巾。"
        )
        storyboard = create_storyboard(text, panel_count=6, style="anime-color-heroine", authorized=True)
        captions = " ".join(panel.caption for panel in storyboard.panels)
        dialogues = [panel.dialogue for panel in storyboard.panels]

        self.assertIn("adult heroine", storyboard.panels[0].visual_prompt)
        self.assertIn("2到3节", captions)
        self.assertIn("按压", captions)
        self.assertEqual(len(set(dialogues)), 6)
        self.assertNotIn("重点是机制。", dialogues)
        self.assertNotIn("…", captions)
        self.assertIn("折叠", storyboard.panels[2].beat)
        self.assertIn("folded square", storyboard.panels[2].visual_prompt)
        self.assertIn("press", storyboard.panels[3].visual_prompt)


if __name__ == "__main__":
    unittest.main()
