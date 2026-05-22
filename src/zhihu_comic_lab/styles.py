from __future__ import annotations


STYLE_PRESETS: dict[str, str] = {
    "zhihu-clean": (
        "clean Chinese editorial comic, restrained colors, crisp line art, "
        "readable facial expressions, realistic urban details, no clutter"
    ),
    "zhihu-dry-humor": (
        "dry humor Chinese webcomic, understated satire, office and city life, "
        "calm expressions with tiny emotional cracks, clean layout"
    ),
    "warm-story": (
        "warm narrative comic, soft natural light, everyday Chinese life, "
        "gentle colors, expressive but not exaggerated characters"
    ),
    "knowledge-card": (
        "knowledge explainer comic, clean diagrams, clear labels, minimal UI, "
        "editorial illustration, high readability"
    ),
    "manga-gag": (
        "Japanese-inspired black-and-white gag manga, expressive reaction faces, "
        "screentone shading, speed lines, dramatic close-ups, chibi cutaway reactions, "
        "absurd over-serious everyday comedy, no copyrighted characters"
    ),
    "anime-color-heroine": (
        "colorful Japanese anime-inspired comic illustration, beautiful adult heroine, "
        "glamorous mature woman or energetic young adult woman, expressive eyes, stylish outfit, "
        "polished lighting, clean cel shading, playful comedy, tasteful PG-13 charm, "
        "no explicit nudity, no minors, no copyrighted characters"
    ),
}


def get_style_prompt(style: str) -> str:
    try:
        return STYLE_PRESETS[style]
    except KeyError as exc:
        available = ", ".join(sorted(STYLE_PRESETS))
        raise ValueError(f"Unknown style '{style}'. Available styles: {available}") from exc
