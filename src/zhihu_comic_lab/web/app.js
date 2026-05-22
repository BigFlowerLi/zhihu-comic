const form = document.querySelector("#storyboardForm");
const fileInput = document.querySelector("#fileInput");
const dropZone = document.querySelector("#dropZone");
const fileName = document.querySelector("#fileName");
const fileMeta = document.querySelector("#fileMeta");
const panelsInput = document.querySelector("#panelsInput");
const panelValue = document.querySelector("#panelValue");
const statusLine = document.querySelector("#statusLine");
const previewTitle = document.querySelector("#previewTitle");
const summaryStrip = document.querySelector("#summaryStrip");
const warningStrip = document.querySelector("#warningStrip");
const imageStage = document.querySelector("#imageStage");
const stageTitle = document.querySelector("#stageTitle");
const stageImage = document.querySelector("#stageImage");
const stageImageButton = document.querySelector("#stageImageButton");
const stageCaption = document.querySelector("#stageCaption");
const stageDialogue = document.querySelector("#stageDialogue");
const openImageButton = document.querySelector("#openImageButton");
const downloadImageButton = document.querySelector("#downloadImageButton");
const imageLightbox = document.querySelector("#imageLightbox");
const lightboxImage = document.querySelector("#lightboxImage");
const lightboxCaption = document.querySelector("#lightboxCaption");
const lightboxDialogue = document.querySelector("#lightboxDialogue");
const closeLightboxButton = document.querySelector("#closeLightboxButton");
const comicScroll = document.querySelector("#comicScroll");
const generateButton = document.querySelector("#generateButton");
const resetButton = document.querySelector("#resetButton");
const downloadJsonButton = document.querySelector("#downloadJsonButton");
const copyPromptButton = document.querySelector("#copyPromptButton");
const testApiButton = document.querySelector("#testApiButton");
const apiConfigInput = document.querySelector("#apiConfigInput");
const apiStatus = document.querySelector("#apiStatus");
const textModelInput = document.querySelector("#textModelInput");
const imageModelInput = document.querySelector("#imageModelInput");
const imageSizeInput = document.querySelector("#imageSizeInput");
const llmStoryboardInput = document.querySelector("#llmStoryboardInput");

let selectedFile = null;
let currentStoryboard = null;
let currentDocument = null;
let currentMode = null;
let featuredImage = null;
const generatedImages = new Map();

panelsInput.addEventListener("input", () => {
  panelValue.textContent = panelsInput.value;
});

fileInput.addEventListener("change", () => {
  setSelectedFile(fileInput.files[0] || null);
});

dropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropZone.classList.add("is-dragging");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("is-dragging");
});

dropZone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropZone.classList.remove("is-dragging");
  setSelectedFile(event.dataTransfer.files[0] || null);
});

resetButton.addEventListener("click", () => {
  form.reset();
  selectedFile = null;
  currentStoryboard = null;
  currentDocument = null;
  currentMode = null;
  featuredImage = null;
  generatedImages.clear();
  fileInput.value = "";
  fileName.textContent = "选择 .txt / .md / .docx";
  fileMeta.textContent = "未选择文件";
  panelValue.textContent = "6";
  statusLine.textContent = "上传文档生成漫画分镜";
  previewTitle.textContent = "等待文档";
  hideWarnings();
  hideImageStage();
  renderEmptyState();
  setActionButtons(false);
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selectedFile) {
    showToast("先选择一个文档。");
    return;
  }

  setLoading(true);
  try {
    const payload = {
      filename: selectedFile.name,
      content_base64: await fileToBase64(selectedFile),
      title: document.querySelector("#titleInput").value,
      author: document.querySelector("#authorInput").value,
      style: document.querySelector("#styleInput").value,
      panels: Number(panelsInput.value),
      authorized: document.querySelector("#authorizedInput").checked,
      api_config: apiConfigInput.value.trim(),
      text_model: textModelInput.value.trim(),
      use_llm_storyboard: llmStoryboardInput.checked && apiConfigInput.value.trim().length > 0,
    };

    const response = await fetch("/api/storyboard", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.error || "生成失败。");
    }

    currentStoryboard = result.storyboard;
    currentDocument = result.document;
    currentMode = result.mode;
    featuredImage = null;
    generatedImages.clear();
    hideImageStage();
    renderStoryboard(result);
    renderWarnings(result.warnings || []);
    setActionButtons(true);
    statusLine.textContent = result.mode === "llm" ? "AI 精修分镜已生成" : "预览已生成";
  } catch (error) {
    showToast(error.message);
    statusLine.textContent = "生成失败";
  } finally {
    setLoading(false);
  }
});

testApiButton.addEventListener("click", async () => {
  const apiConfig = apiConfigInput.value.trim();
  if (!apiConfig) {
    showToast("先填 API 配置 JSON。");
    return;
  }
  testApiButton.disabled = true;
  apiStatus.textContent = "正在测试连接...";
  try {
    const result = await postJson("/api/test-connection", { api_config: apiConfig });
    const modelText = result.models && result.models.length ? `，模型示例：${result.models.slice(0, 3).join(", ")}` : "";
    apiStatus.textContent = `连接成功：${result.base_url}${modelText}`;
  } catch (error) {
    apiStatus.textContent = "连接失败";
    showToast(error.message);
  } finally {
    testApiButton.disabled = false;
  }
});

downloadJsonButton.addEventListener("click", () => {
  if (!currentStoryboard) return;
  const blob = new Blob([JSON.stringify(currentStoryboard, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "storyboard.json";
  link.click();
  URL.revokeObjectURL(link.href);
});

copyPromptButton.addEventListener("click", async () => {
  if (!currentStoryboard) return;
  const prompts = currentStoryboard.panels
    .map((panel) => `Panel ${panel.index}: ${panel.visual_prompt}\nAvoid: ${panel.negative_prompt}`)
    .join("\n\n");
  await navigator.clipboard.writeText(prompts);
  showToast("提示词已复制。");
});

function setSelectedFile(file) {
  selectedFile = file;
  if (!file) {
    fileName.textContent = "选择 .txt / .md / .docx";
    fileMeta.textContent = "未选择文件";
    return;
  }
  fileName.textContent = file.name;
  fileMeta.textContent = formatBytes(file.size);
}

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const value = String(reader.result || "");
      resolve(value.includes(",") ? value.split(",")[1] : value);
    };
    reader.onerror = () => reject(new Error("文件读取失败。"));
    reader.readAsDataURL(file);
  });
}

function renderStoryboard(result) {
  const storyboard = result.storyboard;
  const documentInfo = result.document || currentDocument || {};
  const mode = result.mode || currentMode || "heuristic";
  previewTitle.textContent = storyboard.title;
  summaryStrip.innerHTML = `
    <span>文档</span><strong>${escapeHtml(documentInfo.filename || "-")}</strong>
    <span>字数</span><strong>${escapeHtml(documentInfo.characters || "-")}</strong>
    <span>风格</span><strong>${escapeHtml(styleLabel(storyboard.style))}</strong>
    <span>格数</span><strong>${storyboard.panels.length}</strong>
    <span>模式</span><strong>${escapeHtml(mode)}</strong>
  `;
  comicScroll.innerHTML = `
    <div class="comic-grid">
      ${storyboard.panels.map(renderPanel).join("")}
    </div>
  `;
}

function renderWarnings(warnings) {
  if (!warnings.length) {
    hideWarnings();
    return;
  }
  warningStrip.hidden = false;
  warningStrip.innerHTML = warnings.map((item) => escapeHtml(item)).join("<br>");
}

function hideWarnings() {
  warningStrip.hidden = true;
  warningStrip.textContent = "";
}

function renderPanel(panel) {
  const image = getGeneratedImage(panel.index);
  return `
    <article class="comic-panel">
      <div class="panel-top">
        <span>Panel ${panel.index}</span>
        <span>${escapeHtml(panel.purpose)}</span>
      </div>
      <div class="panel-art ${image ? "has-generated-image" : "is-placeholder"}">
        ${image ? `<img class="generated-image" src="${escapeHtml(image.src)}" alt="Panel ${panel.index} finished comic image" data-image-panel-index="${panel.index}">` : ""}
      </div>
      ${image ? "" : renderPanelTextBlock(panel)}
      <div class="panel-copy">
        <p><strong>Beat</strong>${escapeHtml(panel.beat)}</p>
        <p><strong>Caption</strong>${escapeHtml(panel.caption)}</p>
        <p><strong>Dialogue</strong>${escapeHtml(panel.dialogue)}</p>
        <p class="prompt-line"><strong>Prompt</strong>${escapeHtml(panel.visual_prompt)}</p>
        <div class="panel-actions">
          <button class="image-button" type="button" data-panel-index="${panel.index}">生成此格</button>
          ${image ? `<button class="image-button" type="button" data-download-panel-index="${panel.index}">保存成品图</button>` : ""}
        </div>
      </div>
    </article>
  `;
}

function renderPanelTextBlock(panel) {
  const caption = String(panel.caption || "").trim();
  const dialogue = String(panel.dialogue || "").trim();
  return `
    <div class="panel-text-block">
      ${caption ? `<div class="panel-caption-line">${escapeHtml(caption)}</div>` : ""}
      ${dialogue ? `<div class="panel-dialogue-line">${escapeHtml(dialogue)}</div>` : ""}
    </div>
  `;
}

comicScroll.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-panel-index]");
  if (!button || !currentStoryboard) return;

  const panelIndex = Number(button.dataset.panelIndex);
  const panel = currentStoryboard.panels.find((item) => item.index === panelIndex);
  if (!panel) return;

  const apiConfig = apiConfigInput.value.trim();
  if (!apiConfig) {
    showToast("先填 API 配置 JSON。");
    return;
  }

  button.disabled = true;
  button.textContent = "生成中";
  try {
    const result = await postJson("/api/generate-image", {
      api_config: apiConfig,
      model: imageModelInput.value.trim() || "gpt-image-2",
      size: imageSizeInput.value,
      prompt: buildImagePrompt(panel),
    });
    const rawImageInfo = makeImageInfo(panel, result.image.value);
    const finishedSrc = await renderCompositeDataUrl(rawImageInfo);
    featuredImage = {
      ...rawImageInfo,
      rawSrc: result.image.value,
      src: finishedSrc,
      finishedSrc,
    };
    generatedImages.set(panel.index, featuredImage);
    renderStoryboard({
      document: currentDocument,
      mode: currentMode,
      storyboard: currentStoryboard,
    });
    renderImageStage();
    showToast(`第 ${panel.index} 格已生成。`);
  } catch (error) {
    showToast(error.message);
  } finally {
    button.disabled = false;
    button.textContent = "生成此格";
  }
});

comicScroll.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-download-panel-index]");
  if (!button || !currentStoryboard) return;

  const panelIndex = Number(button.dataset.downloadPanelIndex);
  const imageInfo = getGeneratedImage(panelIndex);
  if (!imageInfo) return;

  await withBusyButton(button, "保存中", () => downloadFinishedImage(imageInfo));
});

comicScroll.addEventListener("click", (event) => {
  const image = event.target.closest("[data-image-panel-index]");
  if (!image) return;
  const panelIndex = Number(image.dataset.imagePanelIndex);
  openLightbox(getGeneratedImage(panelIndex));
});

stageImageButton.addEventListener("click", () => {
  if (featuredImage) openLightbox(featuredImage);
});

openImageButton.addEventListener("click", () => {
  if (featuredImage) openLightbox(featuredImage);
});

downloadImageButton.addEventListener("click", async () => {
  if (!featuredImage) return;
  await withBusyButton(downloadImageButton, "保存中", () => downloadFinishedImage(featuredImage));
});

closeLightboxButton.addEventListener("click", closeLightbox);

imageLightbox.addEventListener("click", (event) => {
  if (event.target === imageLightbox) closeLightbox();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !imageLightbox.hidden) closeLightbox();
});

async function postJson(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.error || "请求失败。");
  }
  return result;
}

function buildImagePrompt(panel) {
  const panelFocus = [panel.caption, panel.dialogue].filter(Boolean).join(" / ") || panel.beat || panel.scene;
  const styleAddOn = currentStoryboard?.style === "manga-gag"
    ? [
        "Style: Japanese-inspired black-and-white gag manga, screentone, bold ink, speed lines, dramatic reaction face, chibi cutaway if useful.",
        "Tone: absurdly over-serious battle manga parody about a mundane everyday problem.",
        "No copyrighted characters, no artist imitation, no gross bathroom content, no bodily waste.",
      ]
    : currentStoryboard?.style === "anime-color-heroine"
      ? [
          "Style: colorful Japanese anime-inspired comic illustration, polished cel shading, beautiful adult heroine, expressive eyes, stylish outfit, glossy lighting.",
          "Character: adult woman, 20s or older, charming and elegant or energetic, tasteful PG-13 appeal, confident comedic expression.",
          "Tone: pretty anime heroine seriously overanalyzes a mundane everyday problem; playful, glamorous, funny, not explicit.",
          "No minors, no school uniform, no explicit nudity, no fetish framing, no copyrighted characters, no named artist imitation, no gross bathroom content.",
        ]
      : [
        "Style: clean Chinese editorial webcomic, strong visual metaphor, small ironic details, clear emotion.",
      ];
  return [
    "Create one finished comic panel. Make it visually witty, specific, and non-generic.",
    ...styleAddOn,
    "Most important: the illustration must match the displayed caption/dialogue meaning. Ignore any unrelated earlier article detail.",
    "Composition: keep it simple, one main character or object-focused scene unless the storyboard explicitly needs more.",
    "Human anatomy: correct anatomy only; every visible person has exactly two arms and two hands; natural hand poses; hands may be cropped or hidden if not important.",
    `Panel focus to visualize: ${truncateForPrompt(panelFocus, 300)}`,
    `Storyboard visual instruction: ${truncateForPrompt(panel.visual_prompt, 650)}`,
    `Scene: ${truncateForPrompt(panel.scene || panel.beat, 420)}`,
    `Camera: ${truncateForPrompt(panel.camera, 120)}`,
    `Main gag/tension: ${truncateForPrompt(panelFocus, 220)}`,
    `Caption meaning, do not render as text: ${truncateForPrompt(panel.caption, 80)}`,
    `Dialogue meaning, do not render as text: ${truncateForPrompt(panel.dialogue, 80)}`,
    "Do not draw speech bubbles, caption boxes, signboards, labels, subtitles, or any readable text.",
    "Use the whole image for the illustration. The app will add a separate Simplified Chinese caption strip below the image later.",
    "One clear focal point, social-media comic panel composition.",
    `Avoid: ${panel.negative_prompt}, blank speech bubbles, empty text balloons, text boxes, readable text, fake Chinese characters, extra hands, three hands, extra arms, duplicate limbs, fused fingers, deformed hands, malformed anatomy`,
  ].join("\n");
}

function truncateForPrompt(value, limit) {
  const text = String(value || "").trim();
  return text.length <= limit ? text : `${text.slice(0, limit - 1)}…`;
}

function renderEmptyState() {
  summaryStrip.innerHTML = `
    <span>文档</span><strong>-</strong>
    <span>风格</span><strong>-</strong>
    <span>格数</span><strong>-</strong>
  `;
  comicScroll.innerHTML = `
    <div class="empty-state">
      <span aria-hidden="true">□</span>
      <p>选择一篇自己的文章开始。</p>
    </div>
  `;
}

function renderImageStage() {
  if (!featuredImage) {
    hideImageStage();
    return;
  }
  imageStage.hidden = false;
  stageTitle.textContent = featuredImage.title;
  stageImage.src = featuredImage.src;
  setOverlayText(stageCaption, "");
  setOverlayText(stageDialogue, "");
}

function hideImageStage() {
  imageStage.hidden = true;
  stageTitle.textContent = "Panel";
  stageImage.removeAttribute("src");
  setOverlayText(stageCaption, "");
  setOverlayText(stageDialogue, "");
}

function openLightbox(imageInfo) {
  if (!imageInfo) return;
  const normalized = typeof imageInfo === "string" ? { src: imageInfo } : imageInfo;
  if (!normalized.src) return;
  lightboxImage.src = normalized.src;
  setOverlayText(lightboxCaption, "");
  setOverlayText(lightboxDialogue, "");
  imageLightbox.hidden = false;
}

function closeLightbox() {
  imageLightbox.hidden = true;
  lightboxImage.removeAttribute("src");
  setOverlayText(lightboxCaption, "");
  setOverlayText(lightboxDialogue, "");
}

async function downloadCompositeImage(imageInfo) {
  if (!imageInfo?.src) return;
  const canvas = await renderCompositeCanvas(imageInfo);
  const blob = await canvasToBlob(canvas);
  const link = document.createElement("a");
  const panelPart = imageInfo.panelIndex ? `panel-${imageInfo.panelIndex}` : "panel";
  link.href = URL.createObjectURL(blob);
  link.download = safeFileName(`${currentStoryboard?.title || "comic"}-${panelPart}-with-text.png`);
  link.click();
  URL.revokeObjectURL(link.href);
  showToast("带字图已保存。");
}

async function downloadFinishedImage(imageInfo) {
  const src = imageInfo?.finishedSrc || imageInfo?.src;
  if (!src) return;
  const blob = await imageUrlToBlob(src);
  const link = document.createElement("a");
  const panelPart = imageInfo.panelIndex ? `panel-${imageInfo.panelIndex}` : "panel";
  link.href = URL.createObjectURL(blob);
  link.download = safeFileName(`${currentStoryboard?.title || "comic"}-${panelPart}-finished.png`);
  link.click();
  URL.revokeObjectURL(link.href);
  showToast("成品图已保存。");
}

async function renderCompositeDataUrl(imageInfo) {
  const canvas = await renderCompositeCanvas(imageInfo);
  return canvas.toDataURL("image/png");
}

async function renderCompositeCanvas(imageInfo) {
  const image = await loadImage(imageInfo.src);
  const width = image.naturalWidth || image.width || 1024;
  const height = image.naturalHeight || image.height || 1024;
  const textLayout = buildExportTextLayout(width, imageInfo.caption, imageInfo.dialogue);
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height + textLayout.height;
  const context = canvas.getContext("2d");
  context.drawImage(image, 0, 0, width, height);
  drawExportTextStrip(context, textLayout, 0, height, width);

  return canvas;
}

function buildExportTextLayout(width, caption, dialogue) {
  const measureCanvas = document.createElement("canvas");
  const context = measureCanvas.getContext("2d");
  const paddingX = clamp(Math.round(width * 0.038), 28, 56);
  const paddingY = clamp(Math.round(width * 0.024), 20, 42);
  const gap = clamp(Math.round(width * 0.014), 12, 24);
  const captionFont = clamp(Math.round(width * 0.032), 26, 44);
  const dialogueFont = clamp(Math.round(width * 0.028), 22, 38);
  const maxWidth = width - paddingX * 2;

  context.font = comicFont(captionFont);
  const captionLines = wrapTextLines(context, caption, maxWidth);
  context.font = comicFont(dialogueFont);
  const dialogueLines = wrapTextLines(context, dialogue, maxWidth);

  const captionLineHeight = Math.round(captionFont * 1.34);
  const dialogueLineHeight = Math.round(dialogueFont * 1.34);
  const contentHeight =
    captionLines.length * captionLineHeight +
    (dialogueLines.length ? gap + dialogueLines.length * dialogueLineHeight : 0);

  return {
    paddingX,
    paddingY,
    gap,
    captionFont,
    dialogueFont,
    captionLines,
    dialogueLines,
    captionLineHeight,
    dialogueLineHeight,
    height: Math.max(Math.round(width * 0.12), paddingY * 2 + contentHeight),
  };
}

function drawExportTextStrip(context, layout, x, y, width) {
  context.save();
  context.fillStyle = "#fffdf8";
  context.fillRect(x, y, width, layout.height);
  context.strokeStyle = "#111318";
  context.lineWidth = Math.max(3, Math.round(width * 0.004));
  context.beginPath();
  context.moveTo(x, y);
  context.lineTo(x + width, y);
  context.stroke();

  const accentWidth = clamp(Math.round(width * 0.01), 8, 14);
  context.fillStyle = "#f7d791";
  context.fillRect(x + layout.paddingX, y + layout.paddingY, accentWidth, layout.height - layout.paddingY * 2);

  let cursorY = y + layout.paddingY;
  const textX = x + layout.paddingX + accentWidth + clamp(Math.round(width * 0.018), 14, 28);
  context.fillStyle = "#111318";
  context.font = comicFont(layout.captionFont);
  context.textBaseline = "top";
  layout.captionLines.forEach((line) => {
    context.fillText(line, textX, cursorY);
    cursorY += layout.captionLineHeight;
  });

  if (layout.dialogueLines.length) {
    cursorY += layout.gap;
    context.font = comicFont(layout.dialogueFont);
    context.fillStyle = "#3a414b";
    layout.dialogueLines.forEach((line) => {
      context.fillText(`「${line}」`, textX, cursorY);
      cursorY += layout.dialogueLineHeight;
    });
  }
  context.restore();
}

function drawTextBox(context, options) {
  const lineHeight = Math.round(options.fontSize * 1.32);
  const paddingX = Math.round(options.fontSize * 0.5);
  const paddingY = Math.round(options.fontSize * 0.36);
  context.font = comicFont(options.fontSize);

  const lines = wrapTextLines(context, options.text, options.maxWidth - paddingX * 2, options.maxLines);
  if (!lines.length) return;

  const textWidth = Math.max(...lines.map((line) => context.measureText(line).width));
  const boxWidth = Math.min(options.maxWidth, Math.ceil(textWidth + paddingX * 2));
  const boxHeight = Math.ceil(lines.length * lineHeight + paddingY * 2);
  let x = options.x;
  let y = options.y;
  if (options.anchor === "bottom-right") {
    x -= boxWidth;
    y -= boxHeight;
  }

  context.save();
  context.shadowColor = "rgba(0, 0, 0, 0.32)";
  context.shadowBlur = Math.round(options.fontSize * 0.2);
  context.shadowOffsetY = Math.round(options.fontSize * 0.12);
  context.lineWidth = Math.max(3, Math.round(options.fontSize * 0.09));
  context.strokeStyle = "#111318";
  context.fillStyle = "rgba(255, 255, 255, 0.96)";

  if (options.variant === "dialogue") {
    roundRect(context, x, y, boxWidth, boxHeight, Math.round(options.fontSize * 0.7));
    context.fill();
    context.stroke();
    drawBubbleTail(context, x + boxWidth - Math.round(options.fontSize * 1.2), y + boxHeight - 2, options.fontSize);
  } else {
    context.beginPath();
    context.rect(x, y, boxWidth, boxHeight);
    context.fill();
    context.stroke();
  }

  context.shadowColor = "transparent";
  context.fillStyle = "#111318";
  context.font = comicFont(options.fontSize);
  context.textBaseline = "top";
  lines.forEach((line, index) => {
    context.fillText(line, x + paddingX, y + paddingY + index * lineHeight);
  });
  context.restore();
}

function wrapTextLines(context, text, maxWidth, maxLines = Number.POSITIVE_INFINITY) {
  const chars = Array.from(String(text || "").trim().replace(/\s+/g, " "));
  const lines = [];
  let line = "";
  let truncated = false;
  for (const char of chars) {
    const candidate = `${line}${char}`;
    if (line && context.measureText(candidate).width > maxWidth) {
      lines.push(line);
      line = char.trimStart();
      if (Number.isFinite(maxLines) && lines.length === maxLines) {
        truncated = true;
        break;
      }
    } else {
      line = candidate;
    }
  }
  if (line && lines.length < maxLines) lines.push(line);
  if (truncated && Number.isFinite(maxLines) && lines.length === maxLines) {
    while (context.measureText(`${lines[lines.length - 1]}…`).width > maxWidth && lines[lines.length - 1].length > 1) {
      lines[lines.length - 1] = lines[lines.length - 1].slice(0, -1);
    }
    if (!lines[lines.length - 1].endsWith("…")) lines[lines.length - 1] += "…";
  }
  return lines;
}

function drawBubbleTail(context, x, y, fontSize) {
  const size = Math.round(fontSize * 0.46);
  context.beginPath();
  context.moveTo(x, y);
  context.lineTo(x + size, y + size);
  context.lineTo(x + size * 1.3, y - Math.round(size * 0.2));
  context.closePath();
  context.fill();
  context.stroke();
}

function roundRect(context, x, y, width, height, radius) {
  const r = Math.min(radius, width / 2, height / 2);
  context.beginPath();
  context.moveTo(x + r, y);
  context.lineTo(x + width - r, y);
  context.quadraticCurveTo(x + width, y, x + width, y + r);
  context.lineTo(x + width, y + height - r);
  context.quadraticCurveTo(x + width, y + height, x + width - r, y + height);
  context.lineTo(x + r, y + height);
  context.quadraticCurveTo(x, y + height, x, y + height - r);
  context.lineTo(x, y + r);
  context.quadraticCurveTo(x, y, x + r, y);
  context.closePath();
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    if (!String(src).startsWith("data:")) image.crossOrigin = "anonymous";
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("图片载入失败，无法合成带字图。"));
    image.src = src;
  });
}

async function imageUrlToBlob(src) {
  if (String(src).startsWith("data:")) {
    const response = await fetch(src);
    return response.blob();
  }
  const image = await loadImage(src);
  const canvas = document.createElement("canvas");
  canvas.width = image.naturalWidth || image.width;
  canvas.height = image.naturalHeight || image.height;
  canvas.getContext("2d").drawImage(image, 0, 0);
  return canvasToBlob(canvas);
}

function canvasToBlob(canvas) {
  return new Promise((resolve, reject) => {
    try {
      canvas.toBlob((blob) => {
        if (blob) resolve(blob);
        else reject(new Error("图片导出失败。"));
      }, "image/png");
    } catch (error) {
      reject(new Error("图片导出失败，可能是远程图片不允许浏览器合成。"));
    }
  });
}

async function withBusyButton(button, busyText, action) {
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = busyText;
  try {
    await action();
  } catch (error) {
    showToast(error.message);
  } finally {
    button.disabled = false;
    button.textContent = originalText;
  }
}

function comicFont(size) {
  return `900 ${size}px "Microsoft YaHei", "Noto Sans SC", "PingFang SC", sans-serif`;
}

function safeFileName(value) {
  return String(value || "comic")
    .replace(/[\\/:*?"<>|]+/g, "-")
    .replace(/\s+/g, "-")
    .replace(/-+/g, "-")
    .slice(0, 120);
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function makeImageInfo(panel, src) {
  if (!panel) {
    return {
      panelIndex: null,
      src,
      title: "Panel",
      caption: "",
      dialogue: "",
    };
  }
  return {
    panelIndex: panel.index,
    src,
    title: `Panel ${panel.index}: ${panel.caption || panel.purpose}`,
    caption: panel.caption || "",
    dialogue: panel.dialogue || "",
  };
}

function getGeneratedImage(panelIndex) {
  const value = generatedImages.get(panelIndex);
  if (!value) return null;
  if (typeof value === "string") {
    const panel = findPanel(panelIndex);
    return makeImageInfo(panel, value);
  }
  return value;
}

function findPanel(panelIndex) {
  return currentStoryboard?.panels.find((item) => item.index === panelIndex) || null;
}

function setOverlayText(element, text) {
  if (!element) return;
  const value = String(text || "").trim();
  element.textContent = value;
  element.hidden = value.length === 0;
}

function setLoading(isLoading) {
  generateButton.disabled = isLoading;
  generateButton.innerHTML = isLoading
    ? '<span aria-hidden="true">◌</span>生成中'
    : '<span aria-hidden="true">▣</span>生成预览';
}

function setActionButtons(enabled) {
  downloadJsonButton.disabled = !enabled;
  copyPromptButton.disabled = !enabled;
}

function showToast(message) {
  const existing = document.querySelector(".toast");
  if (existing) existing.remove();
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.textContent = message;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 3200);
}

function styleLabel(style) {
  const labels = {
    "zhihu-clean": "知乎清爽",
    "zhihu-dry-humor": "冷幽默",
    "manga-gag": "日漫搞笑",
    "anime-color-heroine": "彩色日漫女主",
    "warm-story": "温暖故事",
    "knowledge-card": "知识卡片",
  };
  return labels[style] || style;
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
