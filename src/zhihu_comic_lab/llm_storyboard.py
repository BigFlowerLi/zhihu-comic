from __future__ import annotations

import json
import re
from typing import Any

from .analyzer import analyze_article
from .llm_client import APIConfig, LLMRequestError, chat_completion
from .models import Panel, Storyboard
from .storyboard import build_compliance_notes, build_essence_points, create_storyboard, panel_purpose
from .styles import STYLE_PRESETS, get_style_prompt
from .text import compact, split_paragraphs


STYLE_BRIEFS = {
    "zhihu-clean": "清爽、聪明、信息密度高，像知乎高赞回答的漫画版，不卖萌，不堆装饰。",
    "zhihu-dry-humor": "冷幽默、都市观察、轻微讽刺，笑点来自反差和细节，不靠夸张表情包。",
    "warm-story": "温暖、克制、有生活温度，适合个人经历、关系和职业转折。",
    "knowledge-card": "知识解释型，重视概念拆解、因果链和可视化比喻。",
    "manga-gag": (
        "日漫搞笑改编：黑白漫画、网点、速度线、夸张反应脸、Q版插入镜头、战斗番/法庭番/研究番的戏剧化误用。"
        "适合把一本正经的生活小题大做成荒诞喜剧。不能模仿具体漫画家，不能使用已有角色。"
    ),
    "anime-color-heroine": (
        "彩色日漫女主轻喜剧：画面漂亮、角色有魅力，使用成年女性角色作为主持人、辩手、研究员或吐槽役。"
        "可以有元气少女感或成熟女性气质，但必须明确成年、得体、PG-13，不做露骨内容。"
    ),
}

STYLE_CREATIVE_RULES = {
    "manga-gag": [
        "把文章里的严肃论证改成荒诞但清楚的日漫搞笑桥段：像厕纸数量辩论、纸张审判、生活实验室、卫生间战斗番。",
        "每格必须有明确漫画效果：速度线、网点阴影、夸张特写、Q版崩溃、旁观者沉默、戏剧化分镜切割。",
        "把抽象观点拟人化或道具化，例如'三张纸派'和'五张纸派'对峙、卷纸像圣物、统计表像战力面板。",
        "允许小题大做、一本正经地胡说八道式幽默，但核心信息不能乱编。",
        "避免恶心画面，不要画排泄物；用纸卷、表情、门牌、洗手台、战力表等隐喻表达。"
    ],
    "anime-color-heroine": [
        "把文章改成彩色日漫轻喜剧：让成年女主担任一本正经的主持人、生活研究员、辩论裁判或吐槽役。",
        "人物可以漂亮、有魅力、时尚，带元气少女感或成熟女性气质，但必须明确成年，避免未成年感和露骨性感。",
        "笑点来自反差：漂亮女主用严肃表情分析荒诞小问题，把生活小事讲成学术发布会、偶像舞台、法庭辩论或作战会议。",
        "每格要有可画的角色表情和肢体动作：wink、扶额、震惊、得意展示、冷静吐槽、Q版崩溃。",
        "避免恶心画面，不要画排泄物；用卷纸、图表、白板、战力面板、舞台灯光、反应特写表达。"
    ],
}


def create_llm_storyboard(
    text: str,
    *,
    config: APIConfig,
    model: str,
    title: str | None = None,
    source_author: str = "Unknown",
    style: str = "zhihu-dry-humor",
    panel_count: int = 6,
    authorized: bool = False,
) -> Storyboard:
    if style not in STYLE_PRESETS:
        raise ValueError(f"Unknown style '{style}'.")
    if not 4 <= panel_count <= 12:
        raise ValueError("panel_count must be between 4 and 12")

    analysis = analyze_article(text, title)
    payload = ask_llm_for_storyboard(
        text,
        config=config,
        model=model,
        title=analysis.title,
        style=style,
        panel_count=panel_count,
    )
    return storyboard_from_llm_payload(
        payload,
        fallback_text=text,
        fallback_title=analysis.title,
        source_author=source_author,
        style=style,
        panel_count=panel_count,
        authorized=authorized,
    )


def ask_llm_for_storyboard(
    text: str,
    *,
    config: APIConfig,
    model: str,
    title: str,
    style: str,
    panel_count: int,
) -> dict[str, Any]:
    analysis = analyze_article(text, title)
    article = build_article_brief(text, title=title, panel_count=panel_count)
    messages = [
        {
            "role": "system",
            "content": (
                "你是一个中文漫画改编编辑，擅长把知乎风长文改成有观点、有反差、有余味的漫画分镜。"
                "你的任务不是摘要，而是改编：抓住文章的核心判断、情绪引擎、反转和最值得传播的一句话。"
                "读者应该只看漫画画面、旁白和对白，就能理解原文的主要论点和结论。"
                "只输出合法 JSON，不要 Markdown，不要解释。"
            ),
        },
        {
            "role": "user",
            "content": build_storyboard_prompt(
                article,
                title=title,
                style=style,
                panel_count=panel_count,
                topic_tags=analysis.topic_tags,
                tone=analysis.tone,
            ),
        },
    ]
    content = chat_completion(config, model=model, messages=messages, temperature=0.25, max_tokens=4200, timeout=90)
    try:
        return parse_json_object(content)
    except LLMRequestError:
        repaired = repair_storyboard_json(
            content,
            config=config,
            model=model,
            title=title,
            style=style,
            panel_count=panel_count,
        )
        return parse_json_object(repaired)


def build_storyboard_prompt(
    article: str,
    *,
    title: str,
    style: str,
    panel_count: int,
    topic_tags: list[str],
    tone: str,
) -> str:
    style_brief = STYLE_BRIEFS.get(style, style)
    style_rules = STYLE_CREATIVE_RULES.get(style, [])
    style_rule_text = "\n".join(f"- {rule}" for rule in style_rules) or "- 保持风格与文章内容一致。"
    return f"""
请把下面文章改编成 {panel_count} 格中文漫画分镜。

标题：{title}
目标风格：{style_brief}
文章标签：{", ".join(topic_tags)}
文章语气：{tone}

创作要求：
1. 先判断文章真正想说什么，用 thesis 写成一句可传播的核心判断；不要平均用力，也不要逐段摘要。
2. 读者不看原文，只看 panels 的画面、caption 和 dialogue，也必须能理解文章的主要内容。
3. 先在心里把文章拆成 {panel_count} 个互不重复的信息点：问题是什么、常见误解、关键变量、取舍逻辑、核心结论、余味/行动建议。
4. 每格只讲一个新的信息点；caption/dialogue 不能重复上一格已经讲过的判断、词组或吐槽。
5. 漫画要“好玩”：每格给一个可画的反差、视觉隐喻或细节梗，但不能为了搞笑歪曲原意。
6. caption 必须是简体中文旁白，18-60 个汉字，像漫画字幕一样讲完整本格重点；dialogue 可以为空，若写则必须是简体中文对白或吐槽，0-24 个汉字。
7. 禁止空泛套话和重复话术，例如“这不是小事”“我懂了又没懂”“等等这也能算战力”“论证开始失控”。对白只有在补充新信息或制造精准笑点时才写。
8. caption/dialogue 不要繁体、英文、emoji、乱码或长段解释；不要把同一句话机械拆开重复。
9. visual_prompt 用英文写，适合图像模型；但保留中国互联网/知乎/职场/生活语境。
10. 不要让图片模型直接渲染中文文字；文字信息交给 caption/dialogue。画面不需要为文字预留大块空白，因为应用会把字幕栏放在图像下方；不要要求画空白对白气泡、文字框、标签或招牌。
11. 如果文章是观点文，要把抽象观点变成具体场景，不要画“一个人在看电脑”这种空镜。
12. 严格输出 JSON：第一个字符必须是 {{，最后一个字符必须是 }}。不要输出 Markdown、解释、代码块、思考过程。
13. JSON 字符串必须用英文双引号；不能有尾逗号；字符串内部不能出现未转义换行。

风格专属要求：
{style_rule_text}

输出 JSON 格式：
{{
  "title": "漫画标题",
  "thesis": "一句话说清文章精髓",
  "emotional_engine": "读者为什么会在意",
  "visual_metaphor": "贯穿全篇的视觉隐喻",
  "golden_line": "最适合传播的一句话",
  "panels": [
    {{
      "purpose": "hook/context/tension/turning_point/insight/payoff/shareable_ending",
      "text_focus": "这一格唯一要讲清的信息点，不能与其他格重复",
      "beat": "这一格的叙事信息",
      "joke_or_tension": "这一格的反差、梗或情绪张力",
      "scene": "可画的具体场景",
      "camera": "镜头说明",
      "caption": "能直接放进漫画里的简体中文旁白",
      "dialogue": "能直接放进漫画里的简体中文对白或吐槽",
      "manga_effect": "这一格使用的漫画效果，例如 speed lines / screentone / chibi reaction / dramatic close-up",
      "visual_prompt": "English image prompt for this single comic panel, no speech bubbles or text boxes",
      "negative_prompt": "things to avoid, including speech bubbles and readable text"
    }}
  ]
}}

文章创作简报：
{article}
""".strip()


def repair_storyboard_json(
    invalid_content: str,
    *,
    config: APIConfig,
    model: str,
    title: str,
    style: str,
    panel_count: int,
) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "你是 JSON 修复器。你只把输入改写成合法 JSON，不解释，不输出 Markdown。"
                "第一个字符必须是 {，最后一个字符必须是 }。"
            ),
        },
        {
            "role": "user",
            "content": f"""
下面是一个本应为漫画分镜 JSON 的模型输出，但它不是合法 JSON。
请修复为合法 JSON，保留原有创意信息；如果缺少字段，请补齐简洁内容。

要求：
- title, thesis, emotional_engine, visual_metaphor, golden_line 必须存在。
- panels 必须正好有 {panel_count} 项。
- 每个 panel 必须包含 purpose, beat, joke_or_tension, scene, camera, caption, dialogue, visual_prompt, negative_prompt。
- 如果原输出有 manga_effect，请保留；没有则为每格补一个。
- caption 必须是简体中文旁白，18-60 个汉字，信息要完整；dialogue 必须是简体中文对白或吐槽，0-24 个汉字，可以为空。
- 读者不看原文，只看 panels 的画面、caption 和 dialogue，也必须能理解文章的主要内容。
- 每格必须讲一个不同信息点；删除“这不是小事”“我懂了又没懂”“等等这也能算战力”等空泛套话。
- visual_prompt 用英文。
- 不要 Markdown，不要解释，不要代码块。
- anime-color-heroine 风格下，角色必须是成年女性，漂亮但得体，不能有未成年感或露骨性暗示。

标题：{title}
风格：{STYLE_BRIEFS.get(style, style)}

待修复内容：
{truncate_article(invalid_content, 12000)}
""".strip(),
        },
    ]
    return chat_completion(config, model=model, messages=messages, temperature=0.1, max_tokens=4200, timeout=90)


def storyboard_from_llm_payload(
    payload: dict[str, Any],
    *,
    fallback_text: str,
    fallback_title: str,
    source_author: str,
    style: str,
    panel_count: int,
    authorized: bool,
) -> Storyboard:
    raw_panels = payload.get("panels")
    if not isinstance(raw_panels, list) or not raw_panels:
        return create_storyboard(
            fallback_text,
            title=fallback_title,
            source_author=source_author,
            style=style,
            panel_count=panel_count,
            authorized=authorized,
        )

    title = compact(str(payload.get("title") or fallback_title), 80)
    analysis = analyze_article(fallback_text, title)
    creative_notes = [
        f"Thesis: {compact(str(payload.get('thesis') or ''), 120)}",
        f"Emotional engine: {compact(str(payload.get('emotional_engine') or ''), 120)}",
        f"Visual metaphor: {compact(str(payload.get('visual_metaphor') or ''), 120)}",
        f"Golden line: {compact(str(payload.get('golden_line') or ''), 120)}",
    ]
    analysis.key_sentences = [note for note in creative_notes if not note.endswith(": ")]

    style_prompt = get_style_prompt(style)
    panels: list[Panel] = []
    for index, item in enumerate(raw_panels[:panel_count], start=1):
        if not isinstance(item, dict):
            continue
        panels.append(panel_from_llm_item(item, index=index, total=panel_count, title=title, style_prompt=style_prompt))

    if len(panels) < panel_count:
        fallback = create_storyboard(
            fallback_text,
            title=title,
            source_author=source_author,
            style=style,
            panel_count=panel_count,
            authorized=authorized,
        )
        panels.extend(fallback.panels[len(panels) : panel_count])

    polish_panel_texts(panels, fallback_text=fallback_text)

    return Storyboard(
        title=title,
        source_author=source_author,
        style=style,
        ai_assisted=True,
        panels=panels,
        analysis=analysis,
        compliance_notes=build_compliance_notes(authorized),
    )


def panel_from_llm_item(item: dict[str, Any], *, index: int, total: int, title: str, style_prompt: str) -> Panel:
    purpose = compact(str(item.get("purpose") or panel_purpose(index, total)), 40)
    beat = compact(str(item.get("beat") or item.get("text_focus") or item.get("joke_or_tension") or ""), 120)
    scene = compact(str(item.get("scene") or beat), 180)
    camera = compact(str(item.get("camera") or "medium shot with a clear visual contrast"), 80)
    caption = clean_panel_text(str(item.get("caption") or item.get("text_focus") or beat), 96)
    dialogue = clean_panel_text(str(item.get("dialogue") or ""), 36)
    visual = str(item.get("visual_prompt") or "").strip()
    manga_effect = str(item.get("manga_effect") or "").strip()
    if not visual:
        visual = f"{style_prompt}; comic panel about {title}; scene: {scene}; {camera}"
    else:
        visual = f"{style_prompt}; {visual}; {camera}; topic: {title}"
    visual = (
        f"{visual}; simple readable composition; correct human anatomy; "
        "every visible person has exactly two arms and two hands; natural hand poses; avoid hand close-ups unless essential"
    )
    joke = str(item.get("joke_or_tension") or "").strip()
    if joke:
        visual = f"{visual}; visual tension: {joke}"
    if manga_effect:
        visual = f"{visual}; manga effect: {manga_effect}"
    negative = str(item.get("negative_prompt") or "").strip()
    if not negative:
        negative = (
            "long Chinese text, unreadable text, speech bubbles, blank text balloons, fake logos, celebrity likeness, "
            "copyrighted characters, watermark, extra hands, three hands, extra arms, duplicate limbs, fused fingers, "
            "deformed hands, malformed anatomy"
        )
    else:
        negative = (
            f"{negative}, speech bubbles, blank text balloons, readable text, extra hands, three hands, extra arms, "
            "duplicate limbs, fused fingers, deformed hands, malformed anatomy"
        )
    return Panel(
        index=index,
        purpose=purpose,
        beat=beat,
        scene=scene,
        camera=camera,
        caption=caption,
        dialogue=dialogue,
        visual_prompt=compact(visual, 900),
        negative_prompt=compact(negative, 420),
    )


GENERIC_PANEL_TEXT = {
    "这不是小事",
    "这不是小事。",
    "我懂了，又好像没懂",
    "我懂了，又好像没懂。",
    "等等，这也能算战力",
    "等等，这也能算战力？",
    "论证开始失控",
    "问题被宣布为重大议题",
    "事情开始变得微妙",
    "最终结论很朴素",
}

BOILERPLATE_PREFIXES = (
    "问题被宣布为重大议题：",
    "最终结论很朴素，但气氛已经回不去了：",
    "论证开始失控：",
    "一开始，问题看起来很简单：",
    "最后真正留下来的，是这句话：",
    "这里的关键是：",
    "事情开始变得微妙：",
)

PURPOSE_CAPTION_PREFIXES = {
    "hook": "先把问题问准",
    "context": "争议从这里开始",
    "tension": "分歧藏在取舍里",
    "turning_point": "关键变量浮出水面",
    "turning point": "关键变量浮出水面",
    "insight": "真正结论在这里",
    "payoff": "最后别被形式绑架",
    "shareable_ending": "记住这个判断",
    "shareable ending": "记住这个判断",
}


def clean_panel_text(text: str, limit: int) -> str:
    cleaned = re.sub(r"\s+", "", str(text or ""))
    cleaned = cleaned.strip(" ，,。.;；、：:!?！？")
    for prefix in BOILERPLATE_PREFIXES:
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip(" ，,。.;；、：:!?！？")
    return compact(cleaned, limit)


def polish_panel_texts(panels: list[Panel], fallback_text: str = "") -> None:
    seen_captions: list[str] = []
    seen_dialogues: set[str] = set()
    essence_points = build_essence_points(fallback_text, len(panels)) if fallback_text else []
    for panel in panels:
        caption = clean_panel_text(panel.caption, 96)
        essence = clean_panel_text(essence_points[panel.index - 1], 96) if panel.index - 1 < len(essence_points) else ""
        used_essence = False
        if is_weak_or_repeated(caption, seen_captions):
            caption = build_unique_caption(panel, seen_captions)
        if essence and should_use_essence_caption(caption, essence, seen_captions):
            caption = essence
            used_essence = True

        dialogue = clean_panel_text(panel.dialogue, 36)
        if is_generic_text(dialogue) or dialogue in seen_dialogues or too_similar(dialogue, caption):
            dialogue = ""
        if dialogue and is_repeated_against(dialogue, seen_captions):
            dialogue = ""

        panel.caption = caption
        panel.dialogue = dialogue
        if used_essence or has_cut_marker(panel.beat):
            panel.beat = caption
        seen_captions.append(caption)
        if dialogue:
            seen_dialogues.add(dialogue)


def build_unique_caption(panel: Panel, seen: list[str]) -> str:
    base = clean_panel_text(panel.beat or panel.scene, 72)
    if is_weak_or_repeated(base, seen):
        prefix = PURPOSE_CAPTION_PREFIXES.get(panel.purpose, "这一格讲清一点")
        base = compact(f"{prefix}：{clean_panel_text(panel.scene or panel.beat, 56)}", 96)
    return base


def should_use_essence_caption(caption: str, essence: str, seen: list[str]) -> bool:
    if not caption:
        return True
    if has_cut_marker(caption):
        return True
    if len(caption) < 12 and len(essence) >= 12:
        return True
    if is_repeated_against(caption, seen):
        return True
    return too_little_overlap(caption, essence) and len(essence) >= 16


def has_cut_marker(text: str) -> bool:
    return "…" in text or "..." in text or "......" in text


def too_little_overlap(left: str, right: str) -> bool:
    left_key = text_signature(left)
    right_key = text_signature(right)
    if len(left_key) < 8 or len(right_key) < 8:
        return False
    overlap = len(set(left_key) & set(right_key)) / max(1, min(len(set(left_key)), len(set(right_key))))
    return overlap < 0.28


def is_weak_or_repeated(text: str, seen: list[str]) -> bool:
    return is_generic_text(text) or len(text) < 4 or is_repeated_against(text, seen)


def is_generic_text(text: str) -> bool:
    normalized = clean_panel_text(text, 80)
    if not normalized:
        return True
    if normalized in GENERIC_PANEL_TEXT:
        return True
    return any(item in normalized for item in GENERIC_PANEL_TEXT if len(item) >= 6)


def is_repeated_against(text: str, seen: list[str]) -> bool:
    return any(too_similar(text, item) for item in seen)


def too_similar(left: str, right: str) -> bool:
    left_key = text_signature(left)
    right_key = text_signature(right)
    if not left_key or not right_key:
        return False
    if left_key == right_key:
        return True
    if len(left_key) >= 8 and left_key in right_key:
        return True
    if len(right_key) >= 8 and right_key in left_key:
        return True
    left_chars = set(left_key)
    right_chars = set(right_key)
    overlap = len(left_chars & right_chars) / max(1, min(len(left_chars), len(right_chars)))
    return overlap >= 0.72 and min(len(left_key), len(right_key)) >= 8


def text_signature(text: str) -> str:
    text = clean_panel_text(text, 120)
    text = re.sub(r"[，,。.;；、：:!?！？“”\"'（）()\[\]【】\s]", "", text)
    for word in ("这一格", "真正", "关键", "问题", "结论", "开始", "最后", "不是", "而是"):
        text = text.replace(word, "")
    return text


def parse_json_object(content: str) -> dict[str, Any]:
    last_error: json.JSONDecodeError | None = None
    for candidate in json_candidates(content):
        for cleaned in normalize_json_candidates(candidate):
            try:
                payload = json.loads(cleaned)
            except json.JSONDecodeError as exc:
                last_error = exc
                continue
            if not isinstance(payload, dict):
                raise LLMRequestError("Storyboard JSON must be an object.")
            return payload

    decoder = json.JSONDecoder()
    cleaned_content = strip_code_fence(content.strip())
    for index, char in enumerate(cleaned_content):
        if char != "{":
            continue
        try:
            payload, _ = decoder.raw_decode(cleaned_content[index:])
        except json.JSONDecodeError as exc:
            last_error = exc
            continue
        if isinstance(payload, dict):
            return payload

    detail = ""
    if last_error:
        detail = f" ({last_error.msg} at char {last_error.pos})"
    raise LLMRequestError(f"Text model did not return valid storyboard JSON{detail}.")


def json_candidates(content: str) -> list[str]:
    cleaned = strip_code_fence(content.strip())
    candidates = [cleaned]
    candidates.extend(re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", content, flags=re.DOTALL | re.IGNORECASE))
    balanced = extract_balanced_json_object(cleaned)
    if balanced:
        candidates.append(balanced)
    greedy = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if greedy:
        candidates.append(greedy.group(0))
    return dedupe(candidates)


def normalize_json_candidates(candidate: str) -> list[str]:
    stripped = candidate.strip()
    without_trailing_commas = re.sub(r",\s*([}\]])", r"\1", stripped)
    without_control_chars = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", without_trailing_commas)
    return dedupe([stripped, without_trailing_commas, without_control_chars])


def strip_code_fence(content: str) -> str:
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content, flags=re.IGNORECASE)
        content = re.sub(r"\s*```$", "", content)
    return content.strip()


def extract_balanced_json_object(content: str) -> str | None:
    start = content.find("{")
    if start == -1:
        return None

    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(content)):
        char = content[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return content[start : index + 1]
    return None


def dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result


def truncate_article(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    head = text[: int(limit * 0.68)]
    tail = text[-int(limit * 0.22) :]
    return f"{head}\n\n[中间部分已省略，以控制上下文长度]\n\n{tail}"


def build_article_brief(text: str, *, title: str, panel_count: int) -> str:
    analysis = analyze_article(text, title)
    paragraphs = split_paragraphs(text)
    head = paragraphs[:4]
    tail = paragraphs[-3:] if len(paragraphs) > 4 else []
    key_sentences = analysis.key_sentences[: max(10, panel_count * 2)]
    essence_points = build_essence_points(text, panel_count)

    parts = [
        f"标题：{analysis.title}",
        f"段落数：{analysis.paragraphs}",
        f"句子数：{analysis.sentences}",
        f"检测语气：{analysis.tone}",
        f"检测主题：{', '.join(analysis.topic_tags)}",
        "",
        "开头段落：",
        *[f"- {compact(item, 220)}" for item in head],
        "",
        "必须覆盖的信息点：",
        *[f"- {item}" for item in essence_points],
        "",
        "高信息量句子：",
        *[f"- {compact(item, 180)}" for item in key_sentences],
    ]
    if tail:
        parts.extend(["", "结尾段落：", *[f"- {compact(item, 220)}" for item in tail]])

    brief = "\n".join(parts)
    return truncate_article(brief, 7000)
