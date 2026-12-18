(() => {
  "use strict";

  const HISTORY_KEY = "imagineflow_history_v2";
  const THEME_KEY = "imagineflow_theme_v2";
  const MAX_HISTORY = 12;
  const telegram = window.Telegram?.WebApp ?? null;
  const isTelegram = Boolean(
    telegram && (telegram.initData?.length > 0 || (telegram.platform && telegram.platform !== "unknown"))
  );
  const state = {
    noLogo: true,
    enhance: false,
    currentUrl: "",
    currentItem: null,
    isFullscreen: false,
    isLoading: false,
    timer: null,
    startedAt: 0,
    history: [],
    lightTheme: false,
    requestId: 0
  };
  const $ = (id) => document.getElementById(id);
  const elements = {
    envBadge: $("envBadge"),
    banner: $("tgHalfBanner"),
    expandInline: $("tgExpandInlineBtn"),
    fullscreen: $("fullscreenBtn"),
    fullscreenIcon: $("fullscreenIcon"),
    fullscreenLabel: $("fullscreenLabel"),
    theme: $("themeToggleBtn"),
    themeIcon: $("themeIcon"),
    prompt: $("promptInput"),
    promptCount: $("promptCount"),
    clearPrompt: $("clearPromptBtn"),
    model: $("modelSelect"),
    modelHint: $("modelHint"),
    width: $("widthInput"),
    height: $("heightInput"),
    size: $("sizeReadout"),
    noLogo: $("noLogoToggle"),
    noLogoTrack: $("noLogoTrack"),
    enhance: $("enhanceToggle"),
    enhanceTrack: $("enhanceTrack"),
    seed: $("seedInput"),
    randomSeed: $("randomSeedBtn"),
    generate: $("generateBtn"),
    generateLabel: $("generateLabel"),
    urlPreview: $("urlPreview"),
    copyUrl: $("copyUrlBtn"),
    status: $("statusBadge"),
    empty: $("emptyState"),
    loading: $("loadingState"),
    timerText: $("timerText"),
    error: $("errorState"),
    retry: $("retryBtn"),
    image: $("resultImage"),
    actions: $("actionBar"),
    download: $("downloadBtn"),
    open: $("openNewBtn"),
    copyResult: $("copyResultUrlBtn"),
    regenerate: $("regenBtn"),
    metadata: $("metaRow"),
    metaModel: $("metaModel"),
    metaSize: $("metaSize"),
    metaLogo: $("metaLogo"),
    metaSeed: $("metaSeed"),
    historySection: $("historySection"),
    history: $("historyStrip"),
    clearHistory: $("clearHistoryBtn"),
    toast: $("toast")
  };

  function showToast(message) {
    elements.toast.textContent = message;
    elements.toast.classList.remove("hidden");
    clearTimeout(showToast.timeout);
    showToast.timeout = setTimeout(() => elements.toast.classList.add("hidden"), 2400);
  }

  function copyText(text) {
    if (!text) return;
    if (navigator.clipboard?.writeText) {
      navigator.clipboard.writeText(text)
        .then(() => showToast("Copied to clipboard"))
        .catch(() => fallbackCopy(text));
      return;
    }
    fallbackCopy(text);
  }

  function fallbackCopy(text) {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();
    try {
      if (!document.execCommand("copy")) throw new Error("Copy command was rejected");
      showToast("Copied to clipboard");
    } catch {
      showToast("Unable to copy");
    } finally {
      textarea.remove();
    }
  }

  function loadHistory() {
    try {
      const saved = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
      return Array.isArray(saved)
        ? saved.filter((item) => item && typeof item.url === "string" && typeof item.prompt === "string").slice(0, MAX_HISTORY)
        : [];
    } catch {
      return [];
    }
  }

  function saveHistory() {
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(state.history.slice(0, MAX_HISTORY)));
    } catch {
      showToast("Browser storage is full");
    }
  }

  function dimension(value, fallback) {
    const parsed = Number.parseInt(value, 10);
    return Number.isFinite(parsed) ? Math.min(2048, Math.max(64, Math.round(parsed / 16) * 16)) : fallback;
  }

  function getOptions(seedOverride) {
    return {
      prompt: elements.prompt.value.trim(),
      model: elements.model.value,
      width: dimension(elements.width.value, 768),
      height: dimension(elements.height.value, 768),
      noLogo: state.noLogo,
      enhance: state.enhance,
      seed: seedOverride !== undefined ? String(seedOverride) : elements.seed.value.trim()
    };
  }

  function createImageUrl(options) {
    const params = new URLSearchParams({
      width: String(options.width),
      height: String(options.height),
      model: options.model,
      nologo: String(options.noLogo)
    });
    if (options.enhance) params.set("enhance", "true");
    if (options.seed !== "") params.set("seed", options.seed);
    return `https://image.pollinations.ai/prompt/${encodeURIComponent(options.prompt || "beautiful landscape")}?${params}`;
  }

  function syncRatioButtons() {
    const width = String(dimension(elements.width.value, 768));
    const height = String(dimension(elements.height.value, 768));
    document.querySelectorAll("[data-w][data-h]").forEach((button) => {
      button.classList.toggle("active", button.dataset.w === width && button.dataset.h === height);
    });
  }

  function syncPreview() {
    const options = getOptions();
    elements.size.textContent = `${options.width} × ${options.height}`;
    elements.urlPreview.textContent = options.prompt ? createImageUrl(options) : "Your image URL preview appears here";
    elements.promptCount.textContent = `${elements.prompt.value.length} / 1500`;
    syncRatioButtons();
  }

  function renderIcons() {
    window.lucide?.createIcons();
  }

  function setTheme(isLight) {
    state.lightTheme = isLight;
    document.documentElement.classList.toggle("light-theme", isLight);
    document.documentElement.classList.toggle("dark", !isLight);
    elements.themeIcon.setAttribute("data-lucide", isLight ? "moon" : "sun");
    try {
      localStorage.setItem(THEME_KEY, isLight ? "light" : "dark");
    } catch {
      // Theme selection remains active for this page view.
    }
    renderIcons();
  }

  function syncToggles() {
    elements.noLogo.setAttribute("aria-checked", String(state.noLogo));
    elements.noLogoTrack.classList.toggle("on", state.noLogo);
    elements.enhance.setAttribute("aria-checked", String(state.enhance));
    elements.enhanceTrack.classList.toggle("on", state.enhance);
  }

  function syncFullscreenUi() {
    const shouldShow = isTelegram && !state.isFullscreen;
    elements.fullscreen.classList.toggle("visible", shouldShow);
    elements.fullscreen.hidden = !shouldShow;
    elements.fullscreenLabel.textContent = "Expand";
    elements.fullscreenIcon.setAttribute("data-lucide", "maximize-2");
    elements.fullscreen.setAttribute("aria-label", "Enter fullscreen");
    elements.fullscreen.setAttribute("title", "Enter fullscreen");
    elements.banner.classList.toggle("hidden", !isTelegram || state.isFullscreen);
    renderIcons();
  }

  function initTelegram() {
    if (!isTelegram) {
      elements.envBadge.textContent = "WEB STUDIO";
      return;
    }

    try {
      telegram.ready();
      elements.envBadge.textContent = "TELEGRAM";
      if (telegram.colorScheme) setTheme(telegram.colorScheme === "light");
      const updateViewport = () => {
        state.isFullscreen = Boolean(telegram.isFullscreen || telegram.isExpanded);
        syncFullscreenUi();
      };
      updateViewport();
      telegram.onEvent?.("viewportChanged", updateViewport);
      telegram.onEvent?.("fullscreenChanged", updateViewport);
      telegram.onEvent?.("themeChanged", () => setTheme(telegram.colorScheme === "light"));
    } catch {
      elements.envBadge.textContent = "WEB STUDIO";
    }
  }

  async function toggleFullscreen() {
    if (isTelegram) {
      try {
        if (!state.isFullscreen) {
          telegram.expand?.();
          if (telegram.requestFullscreen && (!telegram.isVersionAtLeast || telegram.isVersionAtLeast("8.0"))) {
            await telegram.requestFullscreen();
          }
          state.isFullscreen = true;
          showToast("Expanded view enabled");
        } else {
          if (telegram.exitFullscreen && (!telegram.isVersionAtLeast || telegram.isVersionAtLeast("8.0"))) {
            await telegram.exitFullscreen();
          }
          state.isFullscreen = false;
        }
      } catch {
        telegram.expand?.();
        state.isFullscreen = true;
      }
      syncFullscreenUi();
      return;
    }

    if (!document.fullscreenElement) {
      const request = document.documentElement.requestFullscreen || document.documentElement.webkitRequestFullscreen;
      if (!request) {
        showToast("Fullscreen is not supported");
        return;
      }
      try {
        await request.call(document.documentElement);
      } catch {
        showToast("Fullscreen is unavailable in this browser");
      }
    } else {
      try {
        await (document.exitFullscreen || document.webkitExitFullscreen)?.call(document);
      } catch {
        showToast("Unable to exit fullscreen");
      }
    }
  }

  function updateStatus(text, type = "muted") {
    const styles = {
      muted: "background:var(--soft);color:var(--muted)",
      working: "background:var(--soft);color:var(--accent)",
      success: "background:rgba(16,185,129,.12);color:#10b981",
      error: "background:rgba(244,63,94,.12);color:#fb7185"
    };
    elements.status.textContent = text;
    elements.status.style.cssText = styles[type] || styles.muted;
  }

  function stopTimer() {
    if (state.timer) {
      clearInterval(state.timer);
      state.timer = null;
    }
  }

  function resetLoading() {
    state.isLoading = false;
    stopTimer();
    elements.generate.disabled = false;
    elements.generateLabel.textContent = "Generate image";
    elements.loading.classList.add("hidden");
  }

  function showMetadata(item) {
    elements.metaModel.textContent = `Model · ${item.model}`;
    elements.metaSize.textContent = `${item.width} × ${item.height}`;
    elements.metaLogo.textContent = item.noLogo ? "No watermark" : "Watermark allowed";
    elements.metaSeed.textContent = `Seed · ${item.seed || "auto"}`;
    elements.metadata.classList.remove("hidden");
  }

  function displayItem(item, status = "Loaded") {
    state.currentItem = item;
    state.currentUrl = item.url;
    elements.empty.classList.add("hidden");
    elements.error.classList.add("hidden");
    elements.loading.classList.add("hidden");
    elements.image.src = item.url;
    elements.image.classList.remove("hidden");
    elements.actions.classList.remove("hidden");
    showMetadata(item);
    updateStatus(status);
  }

  function randomSeed() {
    return String(Math.floor(Math.random() * 99999999));
  }

  function generate(useNewSeed = false) {
    const prompt = elements.prompt.value.trim();
    if (!prompt) {
      showToast("Please enter an image prompt first");
      elements.prompt.focus();
      return;
    }
    if (state.isLoading) return;

    let seed = elements.seed.value.trim();
    if (useNewSeed || !seed) {
      seed = randomSeed();
      if (useNewSeed) elements.seed.value = seed;
    }
    const options = getOptions(seed);
    const url = createImageUrl(options);
    const item = { ...options, url, createdAt: Date.now() };
    const requestId = ++state.requestId;
    state.currentItem = item;
    state.currentUrl = url;
    elements.urlPreview.textContent = url;
    state.isLoading = true;
    elements.generate.disabled = true;
    elements.generateLabel.textContent = "Generating…";
    elements.empty.classList.add("hidden");
    elements.error.classList.add("hidden");
    elements.image.classList.add("hidden");
    elements.actions.classList.add("hidden");
    elements.metadata.classList.add("hidden");
    elements.loading.classList.remove("hidden");
    updateStatus("Generating", "working");
    stopTimer();
    state.startedAt = performance.now();
    elements.timerText.textContent = "0.0s";
    state.timer = setInterval(() => {
      elements.timerText.textContent = `${((performance.now() - state.startedAt) / 1000).toFixed(1)}s`;
    }, 100);
    if (isTelegram) telegram.HapticFeedback?.impactOccurred("light");

    const image = new Image();
    image.onload = () => {
      if (requestId !== state.requestId) return;
      const duration = ((performance.now() - state.startedAt) / 1000).toFixed(1);
      resetLoading();
      displayItem(item, `Ready · ${duration}s`);
      state.history = [item, ...state.history.filter((entry) => entry.url !== url)].slice(0, MAX_HISTORY);
      saveHistory();
      renderHistory();
      if (isTelegram) telegram.HapticFeedback?.notificationOccurred("success");
    };
    image.onerror = () => {
      if (requestId !== state.requestId) return;
      resetLoading();
      elements.error.classList.remove("hidden");
      updateStatus("Generation failed", "error");
      if (isTelegram) telegram.HapticFeedback?.notificationOccurred("error");
    };
    image.src = url;
  }

  function renderHistory() {
    elements.history.replaceChildren();
    if (!state.history.length) {
      elements.historySection.classList.add("hidden");
      return;
    }
    elements.historySection.classList.remove("hidden");
    state.history.forEach((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "history-thumb";
      button.title = item.prompt;
      const image = document.createElement("img");
      image.src = item.url;
      image.alt = "Previously generated image";
      image.loading = "lazy";
      const label = document.createElement("span");
      label.className = "absolute bottom-0 inset-x-0 bg-black/70 text-white text-[9px] px-1.5 py-1 truncate";
      label.textContent = item.model;
      button.append(image, label);
      button.addEventListener("click", () => {
        elements.prompt.value = item.prompt;
        elements.model.value = item.model;
        elements.width.value = item.width;
        elements.height.value = item.height;
        elements.seed.value = item.seed || "";
        state.noLogo = Boolean(item.noLogo);
        state.enhance = Boolean(item.enhance);
        syncToggles();
        syncPreview();
        displayItem(item, "History item");
      });
      elements.history.appendChild(button);
    });
  }

  function openCurrent() {
    if (!state.currentUrl) return;
    if (isTelegram && telegram.openLink) telegram.openLink(state.currentUrl);
    else window.open(state.currentUrl, "_blank", "noopener,noreferrer");
  }

  async function downloadCurrent() {
    if (!state.currentUrl) return;
    try {
      showToast("Preparing download…");
      const response = await fetch(state.currentUrl);
      if (!response.ok) throw new Error(`Image download failed (${response.status})`);
      const objectUrl = URL.createObjectURL(await response.blob());
      const anchor = document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = `imagineflow-${Date.now()}.jpg`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      setTimeout(() => URL.revokeObjectURL(objectUrl), 3000);
      showToast("Download started");
    } catch {
      openCurrent();
      showToast("Opened image link — use Save image");
    }
  }

  function bindEvents() {
    elements.fullscreen.addEventListener("click", toggleFullscreen);
    elements.expandInline.addEventListener("click", toggleFullscreen);
    elements.theme.addEventListener("click", () => setTheme(!state.lightTheme));
    elements.prompt.addEventListener("input", syncPreview);
    elements.prompt.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") generate();
    });
    elements.clearPrompt.addEventListener("click", () => {
      elements.prompt.value = "";
      syncPreview();
      elements.prompt.focus();
    });
    document.querySelectorAll("[data-sample]").forEach((button) => {
      button.addEventListener("click", () => {
        elements.prompt.value = button.dataset.sample;
        syncPreview();
      });
    });
    elements.model.addEventListener("change", () => {
      elements.modelHint.textContent = elements.model.selectedOptions[0]?.dataset.hint || "";
      syncPreview();
    });
    document.querySelectorAll("[data-w][data-h]").forEach((button) => {
      button.addEventListener("click", () => {
        elements.width.value = button.dataset.w;
        elements.height.value = button.dataset.h;
        syncPreview();
      });
    });
    [elements.width, elements.height, elements.seed].forEach((input) => input.addEventListener("input", syncPreview));
    elements.noLogo.addEventListener("click", () => {
      state.noLogo = !state.noLogo;
      syncToggles();
      syncPreview();
    });
    elements.enhance.addEventListener("click", () => {
      state.enhance = !state.enhance;
      syncToggles();
      syncPreview();
    });
    elements.randomSeed.addEventListener("click", () => {
      elements.seed.value = randomSeed();
      syncPreview();
    });
    elements.generate.addEventListener("click", () => generate());
    elements.retry.addEventListener("click", () => generate());
    elements.regenerate.addEventListener("click", () => generate(true));
    elements.copyUrl.addEventListener("click", () => {
      if (!elements.prompt.value.trim()) return showToast("Enter a prompt first");
      copyText(createImageUrl(getOptions()));
    });
    elements.copyResult.addEventListener("click", () => copyText(state.currentUrl));
    elements.open.addEventListener("click", openCurrent);
    elements.download.addEventListener("click", downloadCurrent);
    elements.clearHistory.addEventListener("click", () => {
      state.history = [];
      saveHistory();
      renderHistory();
      showToast("History cleared");
    });
    document.addEventListener("fullscreenchange", () => {
      if (!isTelegram) {
        state.isFullscreen = Boolean(document.fullscreenElement);
        syncFullscreenUi();
      }
    });
  }

  function init() {
    try {
      state.lightTheme = localStorage.getItem(THEME_KEY) === "light";
    } catch {
      state.lightTheme = false;
    }
    state.history = loadHistory();
    if (state.lightTheme) setTheme(true);
    initTelegram();
    bindEvents();
    syncToggles();
    syncPreview();
    renderHistory();
    renderIcons();
  }

  init();
})();
