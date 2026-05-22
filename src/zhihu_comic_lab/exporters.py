from __future__ import annotations

import json
from html import escape
from pathlib import Path

from .models import Storyboard


def write_json(storyboard: Storyboard, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(storyboard.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_html(storyboard: Storyboard, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_html(storyboard), encoding="utf-8")


def render_html(storyboard: Storyboard) -> str:
    notes = "\n".join(
        f"<li><strong>{escape(note.label)}</strong>: {escape(note.status)} - {escape(note.detail)}</li>"
        for note in storyboard.compliance_notes
    )
    panels = "\n".join(render_panel(panel) for panel in storyboard.panels)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(storyboard.title)} - Comic Storyboard</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #1f2933;
      --muted: #697386;
      --line: #d8dee9;
      --paper: #f7f4ed;
      --panel: #ffffff;
      --accent: #0f766e;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: var(--ink);
      background: var(--paper);
      line-height: 1.6;
    }}
    main {{
      width: min(1120px, calc(100vw - 32px));
      margin: 0 auto;
      padding: 32px 0 48px;
    }}
    header {{
      margin-bottom: 24px;
      border-bottom: 2px solid var(--ink);
      padding-bottom: 18px;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: clamp(28px, 5vw, 56px);
      line-height: 1.05;
      letter-spacing: 0;
    }}
    .meta, .notes {{
      color: var(--muted);
      font-size: 14px;
    }}
    .notes {{
      margin: 18px 0 28px;
      padding: 16px 18px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.55);
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 16px;
    }}
    article {{
      min-height: 420px;
      display: grid;
      grid-template-rows: auto 1fr auto;
      border: 2px solid var(--ink);
      background: var(--panel);
    }}
    .panel-head {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 10px 12px;
      border-bottom: 1px solid var(--ink);
      font-size: 13px;
      font-weight: 700;
      text-transform: uppercase;
    }}
    .visual {{
      display: grid;
      align-content: end;
      min-height: 190px;
      padding: 16px;
      background:
        linear-gradient(135deg, rgba(15,118,110,0.18), rgba(245,158,11,0.12)),
        repeating-linear-gradient(0deg, transparent, transparent 16px, rgba(31,41,51,0.05) 17px);
      border-bottom: 1px solid var(--ink);
    }}
    .caption {{
      display: inline;
      width: fit-content;
      max-width: 100%;
      padding: 7px 9px;
      background: #fffdf7;
      border: 1px solid var(--ink);
      font-weight: 700;
    }}
    .body {{
      padding: 14px;
      font-size: 14px;
    }}
    .body p {{ margin: 0 0 10px; }}
    .label {{
      color: var(--accent);
      font-weight: 800;
    }}
    code {{
      white-space: pre-wrap;
      word-break: break-word;
      font-size: 12px;
      color: #334155;
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>{escape(storyboard.title)}</h1>
      <div class="meta">Author: {escape(storyboard.source_author)} | Style: {escape(storyboard.style)} | AI-assisted: {storyboard.ai_assisted}</div>
    </header>
    <section class="notes">
      <strong>Publish checklist</strong>
      <ul>{notes}</ul>
    </section>
    <section class="grid">
      {panels}
    </section>
  </main>
</body>
</html>
"""


def render_panel(panel) -> str:
    return f"""<article>
  <div class="panel-head"><span>Panel {panel.index}</span><span>{escape(panel.purpose)}</span></div>
  <div class="visual"><span class="caption">{escape(panel.caption)}</span></div>
  <div class="body">
    <p><span class="label">Beat</span><br>{escape(panel.beat)}</p>
    <p><span class="label">Dialogue</span><br>{escape(panel.dialogue)}</p>
    <p><span class="label">Camera</span><br>{escape(panel.camera)}</p>
    <p><span class="label">Prompt</span><br><code>{escape(panel.visual_prompt)}</code></p>
  </div>
</article>"""
