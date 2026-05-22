# Zhihu Comic Lab

> Turn your own Chinese long-form articles into comic storyboards and AI-generated comic panels.

[中文 README](README.md) · [Compliance Checklist](docs/COMPLIANCE.md) · [Product Spec](docs/PRODUCT_SPEC.md)

Zhihu Comic Lab is a small creator tool for Chinese long-form content. Upload a `.txt`, `.md`, or `.docx` document, generate a 4-12 panel comic storyboard, then call an OpenAI-compatible / NewAPI-style image endpoint to create panels one by one.

The goal is not plain summarization. The tool tries to adapt dense Zhihu-style essays into comic-first drafts: clear beats, readable Simplified Chinese captions, visual jokes, and panel prompts that can be reviewed and edited by humans.

This project does not scrape Zhihu, bypass login walls, or grant adaptation rights. The safest workflow is to use your own articles or content with explicit permission.

## Preview

The local web app supports document upload, panel count control, style presets, API testing, storyboard preview, and per-panel image generation. Below is an example output from an authorized test article. The Chinese text is composited locally under the generated illustration, instead of asking the image model to render Chinese text directly.

<table>
  <tr>
    <td width="50%"><img src="examples/卫生纸使用白皮书：全人类刚需的严肃研究-panel-1-finished.png" alt="Comic example 1" width="100%"></td>
    <td width="50%"><img src="examples/卫生纸使用白皮书：全人类刚需的严肃研究-panel-2-finished.png" alt="Comic example 2" width="100%"></td>
  </tr>
  <tr>
    <td width="50%"><img src="examples/卫生纸使用白皮书：全人类刚需的严肃研究-panel-5-finished.png" alt="Comic example 5" width="100%"></td>
    <td width="50%"><img src="examples/卫生纸使用白皮书：全人类刚需的严肃研究-panel-6-finished.png" alt="Comic example 6" width="100%"></td>
  </tr>
</table>

## Features

- Parse `.txt`, `.md`, and `.docx` articles.
- Generate 4-12 panel storyboards with beats, captions, dialogue, camera notes, image prompts, and negative prompts.
- Run in fast local heuristic mode or LLM-refined storyboard mode.
- Use OpenAI-compatible / NewAPI-style text and image endpoints.
- Generate comic images panel by panel.
- Compose Simplified Chinese captions and dialogue onto the final image locally.
- Choose from Chinese-community-oriented presets: clean Zhihu editorial, dry humor, gag manga, colorful anime heroine, warm story, and knowledge card.
- Keep compliance reminders for authorization, AI labeling, and human review.

## Quick Start

```bash
git clone https://github.com/<your-name>/zhihu-comic-lab.git
cd zhihu-comic-lab
python -m pip install -e .
python scripts/run_web.py
```

Open:

```text
http://127.0.0.1:8765
```

Then upload your own `.txt`, `.md`, or `.docx` article.

On Windows PowerShell, you can also run it without installing the package:

```powershell
cd zhihu-comic-lab
$env:PYTHONPATH = "src"
python scripts\run_web.py
```

## API Config

The web app accepts OpenAI-compatible / NewAPI-style configuration:

```json
{"_type":"newapi_channel_conn","key":"your-api-key","url":"https://api.example.com"}
```

Use the "test connection" button before generating storyboards or images.

Notes:

- The key is used by your local server to call the configured model endpoint.
- Do not commit real API keys to GitHub.
- Text models are used for LLM-refined storyboards.
- Image models are used for per-panel comic generation.

## Recommended Workflow

1. Upload an article you are allowed to adapt.
2. Pick a style, such as `anime-color-heroine` or `manga-gag`.
3. Enable LLM refinement to extract the article's thesis and comic beats.
4. Review every caption and dialogue line.
5. Generate images panel by panel.
6. Save the finished images and do a final human review before publishing.

## CLI Usage

You can also generate JSON and HTML storyboards from the command line:

```bash
zcomic examples/self_authored_article.md \
  --style zhihu-dry-humor \
  --panels 6 \
  --authorized \
  --author "Demo Author"
```

Output is written to `dist/`:

- `storyboard.json`
- `storyboard.html`

Without installing the package:

```powershell
$env:PYTHONPATH = "src"
python -m zhihu_comic_lab examples/self_authored_article.md --panels 6 --authorized
```

## Style Presets

- `zhihu-clean`: clean editorial comic style for opinion pieces.
- `zhihu-dry-humor`: dry humor and light satire.
- `manga-gag`: black-and-white Japanese-inspired gag manga.
- `anime-color-heroine`: colorful anime-inspired adult heroine comedy style.
- `warm-story`: warm narrative style for personal stories.
- `knowledge-card`: explainer style for science, tech, and conceptual articles.

## Non-Goals

This project is not a crawler and not an auto-publishing tool.

It does not:

- bypass Zhihu login, paywalls, or platform access controls;
- rewrite other people's articles to avoid copyright;
- automatically publish generated content;
- replace human editorial and compliance review.

Think of it as a comic adaptation workbench: it turns long articles into editable storyboard drafts and generation prompts.

## Compliance

Before publishing generated comics:

- Confirm you own the source article or have explicit adaptation permission.
- Keep author/source attribution when required.
- Add AI-assisted creation labels according to platform rules.
- Review every panel for factual errors, privacy issues, sensitive content, and misleading visuals.
- Do not imitate a living artist's exact style or use copyrighted characters as shortcuts.

See [docs/COMPLIANCE.md](docs/COMPLIANCE.md).

## Roadmap

- More reliable article essence extraction.
- Long-image export for social platforms.
- Character consistency sheets.
- More Chinese-community-oriented comic styles.
- Better human review panels.
- More image model adapters.

## Contributing

Issues, prompt improvements, tests, and style presets are welcome. The project benefits most from people who understand Chinese internet writing, comic pacing, and the messy details of creator workflows.

## License

MIT
