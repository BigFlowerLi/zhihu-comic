# Zhihu Comic Lab

> 把你自己的知乎长文、科普文、故事文，改编成可预览、可生成图片的漫画分镜。

[English README](README.en.md) · [合规清单](docs/COMPLIANCE.md) · [产品说明](docs/PRODUCT_SPEC.md)

Zhihu Comic Lab 是一个面向中文内容创作者的小工具：上传 `.txt` / `.md` / `.docx` 文档，自动拆成 4-12 格漫画分镜，再调用 OpenAI-compatible / NewAPI 风格接口生成单格漫画图。它的目标不是“摘要文章”，而是把知乎长文里真正有意思的观点、反差、梗和结论，改编成不爱看长文的人也能看懂的漫画。

这个项目不爬取知乎、不绕过登录墙、不替你获得改编授权。最推荐的使用方式是：改编你自己写的文章，或者已经获得授权的内容。

## 效果预览

Web 界面支持上传文档、调整格数、选择风格、测试 API、预览分镜，并逐格生成图片。下面是基于一篇自有测试文章生成的彩色日漫女主风格示例。文字不是图片模型直接画出来的，而是应用在本地合成到成品图底部，所以可以稳定使用简体中文。

<table>
  <tr>
    <td width="50%"><img src="examples/卫生纸使用白皮书：全人类刚需的严肃研究-panel-1-finished.png" alt="漫画示例 1" width="100%"></td>
    <td width="50%"><img src="examples/卫生纸使用白皮书：全人类刚需的严肃研究-panel-2-finished.png" alt="漫画示例 2" width="100%"></td>
  </tr>
  <tr>
    <td width="50%"><img src="examples/卫生纸使用白皮书：全人类刚需的严肃研究-panel-5-finished.png" alt="漫画示例 5" width="100%"></td>
    <td width="50%"><img src="examples/卫生纸使用白皮书：全人类刚需的严肃研究-panel-6-finished.png" alt="漫画示例 6" width="100%"></td>
  </tr>
</table>

## 它能做什么

- 上传 `.txt`、`.md`、`.docx` 文档并自动解析正文。
- 生成 4-12 格漫画分镜，包括 `beat`、旁白、对白、镜头说明、图像提示词和负面提示词。
- 支持“快速本地模式”和“AI 精修分镜模式”。
- 支持 OpenAI-compatible / NewAPI 风格接口配置，例如中转站格式。
- 逐格生成漫画图片，并把简体中文旁白/对白合成到成品图底部。
- 内置几种内容风格：知乎清爽、冷幽默、日漫搞笑、彩色日漫女主、温暖故事、知识卡片。
- 给发布前的授权、AI 标注、人工审核留出合规提醒。

## 快速开始

```bash
git clone https://github.com/<your-name>/zhihu-comic-lab.git
cd zhihu-comic-lab
python -m pip install -e .
python scripts/run_web.py
```

打开：

```text
http://127.0.0.1:8765
```

然后上传你自己的 `.txt`、`.md` 或 `.docx` 文档。

Windows PowerShell 也可以直接这样跑：

```powershell
cd zhihu-comic-lab
$env:PYTHONPATH = "src"
python scripts\run_web.py
```

## API 配置

页面里的 API 配置支持 OpenAI-compatible / NewAPI 形式。示例：

```json
{"_type":"newapi_channel_conn","key":"your-api-key","url":"https://api.example.com"}
```

建议先点击“测试连接”，再生成分镜或图片。

说明：

- Key 只用于本地服务向模型接口发请求，不会写入仓库。
- 不要把真实 Key 提交到 GitHub。
- 文本模型用于“AI 精修分镜”，图片模型用于逐格生成漫画。

## 推荐工作流

1. 上传自己有权改编的文章。
2. 选择风格，例如“彩色日漫女主”或“日漫搞笑”。
3. 勾选“AI 精修分镜”，让文本模型先提炼文章精髓。
4. 检查每格旁白和对白，确认它们没有偏离原文。
5. 逐格生成图片。
6. 保存成品图，人工检查画面、事实、授权和平台 AI 标注。

## CLI 用法

除了 Web 界面，也可以直接用命令行生成 JSON 和 HTML 分镜稿：

```bash
zcomic examples/self_authored_article.md \
  --style zhihu-dry-humor \
  --panels 6 \
  --authorized \
  --author "Demo Author"
```

输出会写到 `dist/`：

- `storyboard.json`
- `storyboard.html`

不安装包时：

```powershell
$env:PYTHONPATH = "src"
python -m zhihu_comic_lab examples/self_authored_article.md --panels 6 --authorized
```

## 风格预设

- `zhihu-clean`：知乎清爽风，高信息密度，适合观点文。
- `zhihu-dry-humor`：冷幽默、轻讽刺，适合一本正经的小题大做。
- `manga-gag`：黑白日漫搞笑，把严肃论证改成荒诞分镜。
- `anime-color-heroine`：彩色日漫女主风，漂亮但得体，偏轻喜剧主持/研究员视角。
- `warm-story`：温暖叙事，适合个人经历、职业转折、关系故事。
- `knowledge-card`：知识卡片，适合科普、技术解释、概念拆解。

## 项目边界

这个项目现在不是自动发布工具，也不是爬虫工具。

它不会：

- 绕过知乎登录、付费墙或平台访问限制。
- 自动改写别人的文章来规避版权。
- 自动发布到知乎或其他平台。
- 替代人工审核。

它更像一个“漫画改编工作台”：先帮你把长文变成可讨论、可修改、可生成图片的分镜草稿。

## 合规提醒

发布到知乎或其他平台前，请确认：

- 你拥有原文，或者已经获得作者明确授权。
- 需要署名时保留作者和来源。
- 使用 AI 参与文字、图片、视频生成时，按平台要求添加 AI 标注。
- 人工检查事实错误、隐私信息、敏感内容和画面误导。
- 不模仿在世画师的具体风格，不使用受版权保护的角色当捷径。

详见 [docs/COMPLIANCE.md](docs/COMPLIANCE.md)。

## 路线图

- 更稳定的文章精髓提炼，减少“图文错位”。
- 成套漫画长图导出。
- 角色一致性设定卡。
- 更多中文社区偏好的画风模板。
- 更细的人工审核面板。
- 更多图像模型适配器。

## 贡献

欢迎提 issue、改 prompt、补测试、加风格预设。这个项目最需要的不是“更玄的自动化”，而是更懂中文社区、更懂漫画节奏、更懂作者表达的细节。

## License

MIT
