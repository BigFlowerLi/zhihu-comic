from __future__ import annotations

from collections import Counter

from .models import ArticleAnalysis
from .text import compact, extract_title, split_paragraphs, split_sentences


TOPIC_KEYWORDS: dict[str, tuple[str, ...]] = {
    "ai": ("AI", "人工智能", "大模型", "模型", "Token", "算力", "Agent"),
    "career": ("职场", "老板", "公司", "同事", "面试", "裁员", "创业"),
    "relationship": ("关系", "恋爱", "婚姻", "朋友", "亲密", "家庭"),
    "consumer": ("消费", "价格", "便宜", "贵", "平台", "会员", "品牌"),
    "story": ("那天", "后来", "突然", "我说", "他说", "她说", "故事"),
    "knowledge": ("为什么", "原理", "数据", "研究", "机制", "系统", "方法"),
}


def analyze_article(text: str, title: str | None = None) -> ArticleAnalysis:
    paragraphs = split_paragraphs(text)
    sentences = split_sentences(text)
    resolved_title = title or extract_title(text)
    tags = detect_topics(text)
    tone = detect_tone(text, tags)
    key_sentences = select_key_sentences(sentences, 12)
    return ArticleAnalysis(
        title=resolved_title,
        tone=tone,
        topic_tags=tags,
        key_sentences=key_sentences,
        paragraphs=len(paragraphs),
        sentences=len(sentences),
    )


def detect_topics(text: str) -> list[str]:
    hits: Counter[str] = Counter()
    for topic, words in TOPIC_KEYWORDS.items():
        for word in words:
            if word in text:
                hits[topic] += 1
    if not hits:
        return ["general"]
    return [topic for topic, _ in hits.most_common(3)]


def detect_tone(text: str, tags: list[str]) -> str:
    if "knowledge" in tags or any(mark in text for mark in ("第一", "第二", "总结", "本质")):
        return "explainer"
    if "story" in tags or text.count("我") >= 5:
        return "narrative"
    if any(word in text for word in ("离谱", "荒诞", "尴尬", "微妙", "反转")):
        return "dry_humor"
    return "essay"


def select_key_sentences(sentences: list[str], limit: int) -> list[str]:
    if len(sentences) <= limit:
        return [compact(sentence, 110) for sentence in sentences]

    scored = []
    for index, sentence in enumerate(sentences):
        score = 0
        score += 3 if any(mark in sentence for mark in ("？", "!", "！")) else 0
        score += 2 if any(word in sentence for word in ("本质", "关键", "问题", "反转", "结果", "但是")) else 0
        score += 1 if 18 <= len(sentence) <= 80 else 0
        score += 1 if index in (0, len(sentences) - 1) else 0
        scored.append((score, index, sentence))

    chosen = sorted(scored, key=lambda item: (-item[0], item[1]))[:limit]
    return [compact(sentence, 110) for _, _, sentence in sorted(chosen, key=lambda item: item[1])]
