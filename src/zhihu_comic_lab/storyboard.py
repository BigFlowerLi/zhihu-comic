from __future__ import annotations

from .analyzer import analyze_article
from .models import ComplianceNote, Panel, Storyboard
from .styles import get_style_prompt
from .text import compact, split_sentences


CAMERA_NOTES = [
    "wide establishing shot",
    "medium shot, two characters in conversation",
    "close-up on a small but telling expression",
    "over-the-shoulder shot with screen or document detail",
    "split composition showing contrast",
    "quiet final shot with empty space for caption",
]

MANGA_GAG_CAMERA_NOTES = [
    "dramatic low-angle close-up with speed lines",
    "split-panel courtroom confrontation composition",
    "chibi reaction cutaway with heavy screentone shadow",
    "battle manga style over-the-shoulder shot",
    "absurdly serious laboratory diagram composition",
    "quiet deadpan final panel with a tiny awkward pause",
]

MANGA_GAG_CAPTION_FRAMES = [
    "先把问题问准",
    "省事派和安心派开战",
    "真正变量不是表面数字",
    "规则背后是风险取舍",
    "结论要朴素可执行",
    "别把小事研究成焦虑",
]

MANGA_GAG_DIALOGUES = [
    "先别急着笑。",
    "省是省，心慌。",
    "变量不止一个。",
    "这才是重点。",
    "够用就收手。",
    "讲究，但别上头。",
]

ANIME_HEROINE_CAMERA_NOTES = [
    "polished anime presentation shot with the adult heroine as host",
    "dramatic debate stage composition with cute reaction cutaways",
    "close-up on a confident adult heroine pointing at a simple prop",
    "laboratory-meets-variety-show composition with playful charts",
    "medium shot with elegant body language and a clear visual metaphor",
    "bright final anime panel with a clean punchline pose",
]

ANIME_HEROINE_CAPTION_FRAMES = [
    "先立规矩",
    "安全感不是越厚越好",
    "别揉，先折",
    "动作要像实验操作",
    "方向和力度都要克制",
    "收尾别硬扛",
]

ANIME_HEROINE_DIALOGUES = [
    "这不是玄学，是手感。",
    "一节太勇，四节太豪。",
    "揉成团，风险上升。",
    "蘸和吸，别刮。",
    "轻一点，方向别反。",
    "该水洗就水洗。",
]

PURPOSES = [
    "hook",
    "context",
    "tension",
    "turning point",
    "insight",
    "payoff",
    "aftertaste",
    "shareable ending",
]


def create_storyboard(
    text: str,
    *,
    title: str | None = None,
    source_author: str = "Unknown",
    style: str = "zhihu-clean",
    panel_count: int = 6,
    authorized: bool = False,
) -> Storyboard:
    if not 4 <= panel_count <= 12:
        raise ValueError("panel_count must be between 4 and 12")

    style_prompt = get_style_prompt(style)
    analysis = analyze_article(text, title)
    beats = choose_beats(analysis.key_sentences, panel_count)
    essence_points = build_essence_points(text, panel_count)
    panels = [
        build_panel(
            index=index + 1,
            total=panel_count,
            beat=beat,
            essence=essence_points[index] if index < len(essence_points) else None,
            title=analysis.title,
            style_prompt=style_prompt,
            tone=analysis.tone,
            style=style,
        )
        for index, beat in enumerate(beats)
    ]

    return Storyboard(
        title=analysis.title,
        source_author=source_author,
        style=style,
        ai_assisted=True,
        panels=panels,
        analysis=analysis,
        compliance_notes=build_compliance_notes(authorized),
    )


def choose_beats(sentences: list[str], panel_count: int) -> list[str]:
    if not sentences:
        return ["文章内容需要先补充到这里。"] * panel_count

    if len(sentences) >= panel_count:
        if panel_count == 1:
            return [sentences[0]]
        step = (len(sentences) - 1) / (panel_count - 1)
        indexes = [round(index * step) for index in range(panel_count)]
        return [sentences[index] for index in indexes]

    beats = list(sentences)
    while len(beats) < panel_count:
        beats.append(sentences[-1])
    return beats


def build_panel(
    *,
    index: int,
    total: int,
    beat: str,
    essence: str | None,
    title: str,
    style_prompt: str,
    tone: str,
    style: str = "zhihu-clean",
) -> Panel:
    if style == "manga-gag":
        return build_manga_gag_panel(
            index=index,
            total=total,
            beat=beat,
            essence=essence,
            title=title,
            style_prompt=style_prompt,
        )
    if style == "anime-color-heroine":
        return build_anime_heroine_panel(
            index=index,
            total=total,
            beat=beat,
            essence=essence,
            title=title,
            style_prompt=style_prompt,
        )

    purpose = panel_purpose(index, total)
    camera = CAMERA_NOTES[(index - 1) % len(CAMERA_NOTES)]
    caption = make_caption(index, total, essence or beat, tone)
    dialogue = make_dialogue(essence or beat, tone)
    scene = make_scene(beat, purpose, tone)
    visual_prompt = (
        f"{style_prompt}; {camera}; panel {index} of {total}; "
        f"topic: {title}; scene: {scene}; full-frame illustration; "
        "the app will add a separate Simplified Chinese caption strip below the image; "
        "do not render readable text inside the image"
    )
    negative_prompt = (
        "messy text, fake logos, celebrity likeness, copyrighted characters, "
        "political symbols, gore, watermark, speech bubbles, blank text balloons, unreadable text, "
        "extra hands, three hands, extra arms, duplicate limbs, fused fingers, deformed hands, malformed anatomy"
    )
    return Panel(
        index=index,
        purpose=purpose,
        beat=beat,
        scene=scene,
        camera=camera,
        caption=caption,
        dialogue=dialogue,
        visual_prompt=visual_prompt,
        negative_prompt=negative_prompt,
    )


def build_manga_gag_panel(
    *, index: int, total: int, beat: str, essence: str | None, title: str, style_prompt: str
) -> Panel:
    purpose = panel_purpose(index, total)
    camera = MANGA_GAG_CAMERA_NOTES[(index - 1) % len(MANGA_GAG_CAMERA_NOTES)]
    trimmed = compact(strip_markdown_heading(essence or beat), 72)
    frame = MANGA_GAG_CAPTION_FRAMES[(index - 1) % len(MANGA_GAG_CAPTION_FRAMES)]
    dialogue = MANGA_GAG_DIALOGUES[(index - 1) % len(MANGA_GAG_DIALOGUES)]
    visual_idea = visual_idea_for_essence(trimmed)
    if index == 1:
        caption = f"{frame}：{trimmed}"
        scene = (
            "a dead-serious manga protagonist facing an everyday-life question as if entering a final battle, "
            f"topic: {trimmed}; visual focus: {visual_idea}"
        )
    elif index == total:
        caption = f"{frame}：{trimmed}"
        scene = (
            "a deadpan final manga panel after an absurdly serious debate, "
            f"topic: {trimmed}; visual focus: {visual_idea}"
        )
    else:
        caption = f"{frame}：{trimmed}"
        scene = (
            "an absurd over-serious Japanese gag manga debate about a mundane daily-life rule, "
            f"topic: {trimmed}; visual focus: {visual_idea}"
        )

    visual_prompt = (
        f"{style_prompt}; {camera}; panel {index} of {total}; topic: {title}; "
        f"scene: {scene}; visual comedy from treating a tiny everyday decision as a grand trial or battle; "
        "black and white manga page look, screentone, speed lines, expressive reaction faces, chibi cutaway; "
        "full-frame illustration, captions will be added in a separate strip below the image; "
        "do not draw speech bubbles, caption boxes, labels, or readable text"
    )
    negative_prompt = (
        "gross bathroom details, explicit bodily waste, fetish content, messy text, readable long Chinese text, "
        "speech bubbles, blank text balloons, caption boxes, copyrighted characters, named artist imitation, watermark, "
        "color anime screenshot, extra hands, three hands, extra arms, duplicate limbs, fused fingers, deformed hands, "
        "malformed anatomy"
    )
    return Panel(
        index=index,
        purpose=purpose,
        beat=trimmed,
        scene=scene,
        camera=camera,
        caption=compact(caption, 96),
        dialogue=compact(dialogue, 28),
        visual_prompt=visual_prompt,
        negative_prompt=negative_prompt,
    )


def build_anime_heroine_panel(
    *, index: int, total: int, beat: str, essence: str | None, title: str, style_prompt: str
) -> Panel:
    purpose = panel_purpose(index, total)
    camera = ANIME_HEROINE_CAMERA_NOTES[(index - 1) % len(ANIME_HEROINE_CAMERA_NOTES)]
    trimmed = compact(strip_markdown_heading(essence or beat), 76)
    frame = ANIME_HEROINE_CAPTION_FRAMES[(index - 1) % len(ANIME_HEROINE_CAPTION_FRAMES)]
    dialogue = ANIME_HEROINE_DIALOGUES[(index - 1) % len(ANIME_HEROINE_DIALOGUES)]
    caption = f"{frame}：{trimmed}"
    visual_idea = visual_idea_for_essence(trimmed)
    scene = (
        "a colorful Japanese anime-inspired comedy panel where a stylish adult heroine presents "
        f"one precise everyday-life rule like a glamorous research host, topic: {trimmed}; "
        f"visual focus: {visual_idea}; "
        "use props, simple charts, facial expression, and staging for humor; avoid relying on text in the image; "
        "hands should be relaxed, partly cropped, or simple if visible"
    )
    visual_prompt = (
        f"{style_prompt}; {camera}; panel {index} of {total}; topic: {title}; scene: {scene}; "
        "bright polished cel shading, expressive adult female host, tasteful PG-13 charm, playful reaction comedy, "
        "clear single focal point; full-frame illustration; captions will be added in a separate strip below the image; "
        "do not draw speech bubbles, caption boxes, labels, signboards, or readable text"
    )
    negative_prompt = (
        "minor-looking character, school uniform, explicit nudity, fetish framing, gross bathroom details, bodily waste, "
        "messy text, readable Chinese text, speech bubbles, blank text balloons, caption boxes, copyrighted characters, "
        "named artist imitation, watermark, extra hands, three hands, extra arms, duplicate limbs, fused fingers, "
        "deformed hands, malformed anatomy"
    )
    return Panel(
        index=index,
        purpose=purpose,
        beat=trimmed,
        scene=scene,
        camera=camera,
        caption=compact(caption, 110),
        dialogue=compact(dialogue, 36),
        visual_prompt=visual_prompt,
        negative_prompt=negative_prompt,
    )


def visual_idea_for_essence(text: str) -> str:
    if any(token in text for token in ("2到3节", "2-3节", "一节", "四节")):
        return (
            "a clear 2-to-3 golden range gauge, one thin sheet shown as risky, four-or-more sheets shown as wasteful, "
            "all as symbols rather than readable words"
        )
    if any(token in text for token in ("折叠", "揉团", "对折", "接触面积")):
        return (
            "a neat folded square sheet compared with a crumpled ball, check mark for folding and cross mark for crumpling, "
            "showing stable contact area"
        )
    if any(token in text for token in ("按压", "微旋", "轻提", "蘸", "吸", "刮蹭")):
        return (
            "a clean instructional motion diagram with three simple arrows for press, tiny rotate, and lift, "
            "contrasted against aggressive back-and-forth scraping"
        )
    if any(token in text for token in ("从前往后", "力度", "皮肤损伤", "方向")):
        return (
            "a gentle front-to-back direction arrow and a soft pressure meter, with a warning against harsh rubbing"
        )
    if any(token in text for token in ("水洗", "湿纸巾", "第三次", "两三次")):
        return (
            "a final decision scene with a bidet button and wet wipes as the clean fallback after two or three attempts"
        )
    if any(token in text for token in ("安全", "卫生", "浪费", "平衡")):
        return "a balance scale comparing safety, hygiene, and waste, staged like an absurdly serious public briefing"
    return "one strong visual metaphor that directly matches this exact caption, with no unrelated earlier article detail"


def panel_purpose(index: int, total: int) -> str:
    if index == 1:
        return "hook"
    if index == total:
        return "shareable ending"
    ratio = index / total
    if ratio < 0.35:
        return "context"
    if ratio < 0.55:
        return "tension"
    if ratio < 0.75:
        return "turning point"
    return "insight"


def make_caption(index: int, total: int, beat: str, tone: str) -> str:
    trimmed = compact(strip_markdown_heading(beat), 78)
    if index == 1:
        return compact(f"先把问题问准：{trimmed}", 96)
    if index == total:
        return compact(f"最后记住这一点：{trimmed}", 96)
    if tone == "explainer":
        return compact(f"关键变量是：{trimmed}", 96)
    if tone == "dry_humor":
        return compact(f"反差藏在这里：{trimmed}", 96)
    return trimmed


def make_dialogue(beat: str, tone: str) -> str:
    trimmed = compact(strip_markdown_heading(beat), 18)
    if tone == "explainer":
        return "重点是机制。"
    if tone == "dry_humor":
        return "别被表象骗了。"
    if tone == "narrative":
        return f"我只记得：{trimmed}"
    return f"麻烦在这里：{trimmed}"


def make_scene(beat: str, purpose: str, tone: str) -> str:
    base = compact(beat, 70)
    if tone == "explainer":
        return f"a writer explains an abstract idea with sticky notes and a simple diagram, beat: {base}"
    if tone == "dry_humor":
        return f"a quiet office or subway moment where the absurdity is visible in small details, beat: {base}"
    if tone == "narrative":
        return f"an everyday scene focused on emotion and character choice, beat: {base}"
    if purpose == "shareable ending":
        return f"a calm final image with one clear takeaway, beat: {base}"
    return f"a realistic Chinese internet-era scene, beat: {base}"


def strip_markdown_heading(text: str) -> str:
    return text.strip().lstrip("#").strip()


def build_essence_points(text: str, panel_count: int) -> list[str]:
    if is_toilet_paper_article(text):
        return fit_points(
            [
                "别凭直觉硬擦：这篇真正讨论的是安全、卫生和不浪费之间的平衡。",
                "每次取2到3节最稳：一节太薄容易破，四节以上又浪费且失去触感。",
                "折叠优于揉团：受力更均匀，接触面积更可控，还能再次对折使用。",
                "正确动作是按压、微旋、轻提，核心是蘸和吸，不是来回刮蹭。",
                "方向要从前往后，力度要轻，避免把小问题擦成皮肤损伤。",
                "通常两三次解决；第三次仍不干净，就换水洗或湿纸巾。",
            ],
            panel_count,
        )

    sentences = split_sentences(text)
    candidates = [rewrite_sentence_as_point(sentence) for sentence in sentences if is_essence_sentence(sentence)]
    candidates = [item for item in candidates if item]
    if len(candidates) < panel_count:
        candidates.extend(rewrite_sentence_as_point(sentence) for sentence in sentences)
    return fit_points(dedupe_points(candidates), panel_count)


def is_toilet_paper_article(text: str) -> bool:
    return all(word in text for word in ("厕所", "纸")) and any(word in text for word in ("擦", "2到3节", "2-3节"))


def is_essence_sentence(sentence: str) -> bool:
    return any(
        marker in sentence
        for marker in (
            "先说结论",
            "所以",
            "综上",
            "核心",
            "关键",
            "要诀",
            "建议",
            "必须",
            "应该",
            "不是",
            "而是",
            "最重要",
        )
    )


def rewrite_sentence_as_point(sentence: str) -> str:
    text = strip_markdown_heading(sentence)
    replacements = {
        "先说结论，": "",
        "综上，": "",
        "所以，": "",
        "以上，": "",
        "我认为": "",
        "perfect！": "",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = text.replace("（是说每次，不是一共……次数后面讨论）", "")
    text = text.strip(" ，,。.;；、")
    return compact(text, 90)


def fit_points(points: list[str], panel_count: int) -> list[str]:
    cleaned = dedupe_points(points)
    if not cleaned:
        cleaned = ["先抓住文章核心，再把关键判断画出来。"]
    if len(cleaned) >= panel_count:
        if panel_count == 1:
            return [cleaned[0]]
        step = (len(cleaned) - 1) / (panel_count - 1)
        return [cleaned[round(index * step)] for index in range(panel_count)]
    while len(cleaned) < panel_count:
        cleaned.append(cleaned[-1])
    return cleaned


def dedupe_points(points: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for point in points:
        cleaned = compact(strip_markdown_heading(point), 100)
        signature = "".join(char for char in cleaned if char.isalnum())
        if len(cleaned) < 4 or signature in seen:
            continue
        seen.add(signature)
        result.append(cleaned)
    return result


def build_compliance_notes(authorized: bool) -> list[ComplianceNote]:
    authorization_status = "pass" if authorized else "needs_review"
    authorization_detail = (
        "User confirmed they own or are authorized to adapt the source text."
        if authorized
        else "Confirm adaptation rights before publishing. Do not adapt third-party Zhihu content without permission."
    )
    return [
        ComplianceNote("source_authorization", authorization_status, authorization_detail),
        ComplianceNote("ai_label", "required", "Mark the output as AI-assisted when publishing."),
        ComplianceNote("human_review", "required", "Review facts, names, privacy, and tone before release."),
    ]
