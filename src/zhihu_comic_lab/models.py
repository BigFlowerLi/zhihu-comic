from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class ArticleAnalysis:
    title: str
    tone: str
    topic_tags: list[str]
    key_sentences: list[str]
    paragraphs: int
    sentences: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Panel:
    index: int
    purpose: str
    beat: str
    scene: str
    camera: str
    caption: str
    dialogue: str
    visual_prompt: str
    negative_prompt: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ComplianceNote:
    label: str
    status: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Storyboard:
    title: str
    source_author: str
    style: str
    ai_assisted: bool
    panels: list[Panel]
    analysis: ArticleAnalysis
    compliance_notes: list[ComplianceNote] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "source_author": self.source_author,
            "style": self.style,
            "ai_assisted": self.ai_assisted,
            "analysis": self.analysis.to_dict(),
            "compliance_notes": [note.to_dict() for note in self.compliance_notes],
            "panels": [panel.to_dict() for panel in self.panels],
        }
