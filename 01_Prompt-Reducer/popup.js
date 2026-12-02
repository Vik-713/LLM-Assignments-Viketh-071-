// Viketh | Prompt Reducer - Popup UI Controller
const AUTHOR = "Viketh";
document.addEventListener("DOMContentLoaded", () => {
  const Reducer = window.PromptReducer;

  // DOM Elements
  const promptInput = document.getElementById("promptInput");
  const optimizeBtn = document.getElementById("optimizeBtn");
  const clearBtn = document.getElementById("clearBtn");
  const applyDraftBtn = document.getElementById("applyDraftBtn");
  const copyBtn = document.getElementById("copyBtn");
  const copyBtnText = document.getElementById("copyBtnText");
  const outputBox = document.getElementById("outputBox");
  const diffBox = document.getElementById("diffBox");
  const inputCounts = document.getElementById("inputCounts");
  const intentBadge = document.getElementById("intentBadge");
  const intentIcon = document.getElementById("intentIcon");
  const intentText = document.getElementById("intentText");
  const demoChipBtn = document.getElementById("demoChipBtn");
  const themeToggleBtn = document.getElementById("themeToggleBtn");
  const themeIcon = document.getElementById("themeIcon");

  // Typo Alert Elements
  const typoBadge = document.getElementById("typoBadge");
  const typoCountTitle = document.getElementById("typoCountTitle");
  const typoTagsGrid = document.getElementById("typoTagsGrid");
  const quickApplyBtn = document.getElementById("quickApplyBtn");

  // Metrics Elements
  const metricsCard = document.getElementById("metricsCard");
  const metricOrigTokens = document.getElementById("metricOrigTokens");
  const metricReducedTokens = document.getElementById("metricReducedTokens");
  const metricSavingsPercent = document.getElementById("metricSavingsPercent");

  // Controls & Navigation
  const modeButtons = document.querySelectorAll(".style-btn");
  const tabButtons = document.querySelectorAll(".tab-btn");
  const transformBar = document.getElementById("transformBar");
  const transformButtons = document.querySelectorAll(".case-btn");
  const toast = document.getElementById("toast");

  // History Drawer
  const historyToggle = document.getElementById("historyToggle");
  const historyBody = document.getElementById("historyBody");
  const historyList = document.getElementById("historyList");
  const historyCount = document.getElementById("historyCount");
  const headerHistoryCount = document.getElementById("headerHistoryCount");
  const historyIconBtn = document.getElementById("historyIconBtn");
  const clearHistoryBtn = document.getElementById("clearHistoryBtn");
  const toggleChevron = document.querySelector(".history-chevron");

  // App State - Default to Typo Fix Only as requested by user
  let currentMode = "concise";
  let activeTab = "reduced";
  let currentReduction = null;
  let formattedOutput = "";
  let historyItems = [];
  let currentTheme = "dark";

  // Persistent Storage Helper
  const Storage = {
    get: (key, cb) => {
      if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
        chrome.storage.local.get([key], (res) => cb(res[key]));
      } else {
        try {
          const val = localStorage.getItem(key);
          cb(val ? JSON.parse(val) : null);
        } catch {
          cb(null);
        }
      }
    },
    set: (key, val, cb) => {
      if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
        chrome.storage.local.set({ [key]: val }, () => cb && cb());
      } else {
        localStorage.setItem(key, JSON.stringify(val));
        if (cb) cb();
      }
    }
  };

  // Initialize Theme
  Storage.get("polishTheme", (savedTheme) => {
    if (savedTheme) {
      currentTheme = savedTheme;
      document.body.setAttribute("data-theme", currentTheme);
      themeIcon.textContent = currentTheme === "dark" ? "☀️" : "🌙";
    }
  });

  if (themeToggleBtn) {
    themeToggleBtn.addEventListener("click", () => {
      currentTheme = currentTheme === "dark" ? "light" : "dark";
      document.body.setAttribute("data-theme", currentTheme);
      themeIcon.textContent = currentTheme === "dark" ? "☀️" : "🌙";
      Storage.set("polishTheme", currentTheme);
    });
  }

  // Initialize History
  Storage.get("polishHistory", (data) => {
    historyItems = Array.isArray(data) ? data : [];
    renderHistory();
  });

  // Calculate Reading Time & Live Input Analysis
  function handleInputLive() {
    const text = promptInput.value;
    if (!text.trim()) {
      inputCounts.textContent = "0 words • 0 chars • ~0s read";
      intentIcon.textContent = "✍️";
      intentText.textContent = "General";
      if (applyDraftBtn) applyDraftBtn.style.display = "none";
      if (typoBadge) typoBadge.style.display = "none";
      return;
    }

    const words = text.trim().split(/\s+/).filter(Boolean).length;
    const chars = text.length;
    const readSecs = Math.max(1, Math.round(words / 3.3));
    inputCounts.textContent = `${words} word${words > 1 ? "s" : ""} • ${chars} chars • ~${readSecs}s read`;

    const intent = Reducer.detectIntent(text);
    intentIcon.textContent = intent.icon;
    intentText.textContent = intent.label;

    // Check for typos in real-time
    const typoCheck = Reducer.correctAllTypos(text);
    if (typoCheck.fixes && typoCheck.fixes.length > 0) {
      if (applyDraftBtn) applyDraftBtn.style.display = "inline-flex";
    } else {
      if (applyDraftBtn) applyDraftBtn.style.display = "none";
    }
  }

  promptInput.addEventListener("input", handleInputLive);

  // Dynamic Non-Repeating Sample Prompts (Different vocabularies & domains)
  const SAMPLE_PROMPTS = [
    "can u pls help me optmize my langchian & langgrph propmt for viketh's ai lab",
    "can u pls help me wotk on pyhton code to fix teh strcutre and make it fast tbh",
    "shoundt we be using async awiat here? its not wroking propely on nodejs",
    "pls wrtie a funtion to optmize database querys and retun json data",
    "craete a cleen modren responsive navbaar with hovr animatoin in css",
    "i need to impliment user autentication and fix memory leek in backend api",
    "explain quantm computng to me like im fiv years old with simple exampels",
    "summarise this reserch artical and highlight key takeawys for executive meetng",
    "debug this recusive algoritm becaus it gives stack ovrflow exseption",
    "draft a professoinal email to client explaneing project deelay politely",
    "recomended best libreries for buildng machine learnng models in jupyter"
  ];

  let sampleIndex = 0;

  // Quick Demo Chip (Rotates to a new prompt on every click with distinct words)
  if (demoChipBtn) {
    demoChipBtn.addEventListener("click", () => {
      promptInput.value = SAMPLE_PROMPTS[sampleIndex];
      sampleIndex = (sampleIndex + 1) % SAMPLE_PROMPTS.length;
      handleInputLive();
      runOptimization();
      showToast("Sample loaded!");
    });
  }

  // Main Optimization Pipeline
  function runOptimization() {
    const rawText = promptInput.value.trim();
    if (!rawText) {
      outputBox.style.display = "flex";
      diffBox.style.display = "none";
      outputBox.className = "output-content empty";
      outputBox.innerHTML = '<span class="placeholder-msg">Type a draft above to polish it.</span>';
      metricsCard.style.display = "none";
      transformBar.style.display = "none";
      if (typoBadge) typoBadge.style.display = "none";
      if (applyDraftBtn) applyDraftBtn.style.display = "none";
      promptInput.focus();
      return;
    }

    currentReduction = Reducer.reduce(rawText, currentMode);
    formattedOutput = currentReduction.reduced;

    // Render Typo Fixes Badge Grid
    if (typoBadge && typoTagsGrid) {
      const fixes = currentReduction.typoFixes || [];
      if (fixes.length > 0) {
        typoCountTitle.textContent = `Corrected Typos (${fixes.length}):`;
        typoTagsGrid.innerHTML = "";
        fixes.forEach(f => {
          const tag = document.createElement("span");
          tag.className = "typo-tag";
          tag.innerHTML = `<span class="typo-old">${f.from}</span><span class="typo-arrow">➔</span><span class="typo-new">${f.to}</span>`;
          typoTagsGrid.appendChild(tag);
        });
        typoBadge.style.display = "flex";
        if (applyDraftBtn) applyDraftBtn.style.display = "inline-flex";
      } else {
        typoBadge.style.display = "none";
        if (applyDraftBtn) applyDraftBtn.style.display = "none";
      }
    }

    // Render Metrics
    renderMetrics(currentReduction.stats);

    // Always reset view to Polished Output
    activeTab = "reduced";
    tabButtons.forEach(b => b.classList.remove("active"));
    const reducedBtn = document.querySelector('[data-tab="reduced"]');
    if (reducedBtn) reducedBtn.classList.add("active");

    renderOutput();

    // Show Casing Controls
    transformBar.style.display = "flex";
    resetTransformButtons();

    // Save to Local History
    saveToHistory(currentReduction);
  }

  function renderMetrics(stats) {
    metricsCard.style.display = "flex";
    metricOrigTokens.textContent = stats.originalTokens;
    metricReducedTokens.textContent = stats.reducedTokens;

    if (stats.savingsPercent > 0) {
      metricSavingsPercent.textContent = `-${stats.savingsPercent}% Shorter`;
      metricSavingsPercent.style.display = "inline-block";
    } else {
      metricSavingsPercent.style.display = "none";
    }
  }

  function renderOutput() {
    if (!currentReduction) return;

    if (activeTab === "diff") {
      outputBox.style.display = "none";
      diffBox.style.display = "block";
      renderDiff();
    } else {
      diffBox.style.display = "none";
      outputBox.style.display = "block";
      outputBox.className = "output-content";
      // ALWAYS display the polished, typo-corrected text
      outputBox.textContent = formattedOutput || currentReduction.reduced;
    }
  }

  function renderDiff() {
    if (!currentReduction) return;
    const diffs = Reducer.generateDiff(currentReduction.original, currentReduction.reduced);
    diffBox.innerHTML = "";

    diffs.forEach(part => {
      const span = document.createElement("span");
      span.className = `diff-word diff-${part.type}`;
      span.textContent = part.text;
      diffBox.appendChild(span);
      diffBox.appendChild(document.createTextNode(" "));
    });
  }

  // Keyboard Shortcuts: ⌘ + Enter or Ctrl + Enter
  optimizeBtn.addEventListener("click", runOptimization);

  promptInput.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      runOptimization();
    }
  });

  // Apply Corrections Directly into the Input Draft
  function applyToDraft() {
    if (!currentReduction) {
      const rawText = promptInput.value.trim();
      if (!rawText) return;
      currentReduction = Reducer.reduce(rawText, currentMode);
    }

    if (currentReduction && currentReduction.reduced) {
      promptInput.value = currentReduction.reduced;
      handleInputLive();
      runOptimization();
      showToast("Draft updated with corrected text!");
    }
  }

  if (applyDraftBtn) applyDraftBtn.addEventListener("click", applyToDraft);
  if (quickApplyBtn) quickApplyBtn.addEventListener("click", applyToDraft);

  // Clear Input Button
  clearBtn.addEventListener("click", () => {
    promptInput.value = "";
    promptInput.focus();
    handleInputLive();
    outputBox.style.display = "flex";
    diffBox.style.display = "none";
    outputBox.className = "output-content empty";
    outputBox.innerHTML = '<span class="placeholder-msg">Your polished draft will appear here.</span>';
    metricsCard.style.display = "none";
    transformBar.style.display = "none";
    if (typoBadge) typoBadge.style.display = "none";
    if (applyDraftBtn) applyDraftBtn.style.display = "none";
  });

  // Mode Selector Change
  modeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      modeButtons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      currentMode = btn.getAttribute("data-mode");

      if (promptInput.value.trim()) {
        runOptimization();
      }
    });
  });

  // Tab Switcher (Polished vs Diff)
  tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      tabButtons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeTab = btn.getAttribute("data-tab");
      renderOutput();
    });
  });

  // Text Case Transformations
  function resetTransformButtons() {
    transformButtons.forEach((b) => b.classList.remove("active"));
    const std = document.querySelector('[data-transform="default"]');
    if (std) std.classList.add("active");
  }

  transformButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!currentReduction) return;
      transformButtons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");

      const type = btn.getAttribute("data-transform");
      const base = currentReduction.reduced;

      if (type === "upper") {
        formattedOutput = base.toUpperCase();
      } else if (type === "lower") {
        formattedOutput = base.toLowerCase();
      } else if (type === "title") {
        formattedOutput = base.replace(
          /\w\S*/g,
          (txt) => txt.charAt(0).toUpperCase() + txt.substr(1).toLowerCase()
        );
      } else {
        formattedOutput = base;
      }

      if (activeTab === "diff") {
        activeTab = "reduced";
        tabButtons.forEach(b => b.classList.remove("active"));
        const redTab = document.querySelector('[data-tab="reduced"]');
        if (redTab) redTab.classList.add("active");
      }

      outputBox.style.display = "block";
      diffBox.style.display = "none";
      outputBox.textContent = formattedOutput;
    });
  });

  // Copy with Tactile Confirmation
  copyBtn.addEventListener("click", () => {
    const textToCopy = (activeTab === "diff" 
      ? (currentReduction ? currentReduction.reduced : "") 
      : outputBox.textContent
    ).trim();

    if (!textToCopy || outputBox.classList.contains("empty")) {
      showToast("Nothing to copy!");
      return;
    }

    navigator.clipboard.writeText(textToCopy).then(() => {
      copyBtn.classList.add("copied");
      copyBtnText.textContent = "Copied!";
      setTimeout(() => {
        copyBtn.classList.remove("copied");
        copyBtnText.textContent = "Copy";
      }, 1500);
      showToast("Copied to clipboard!");
    }).catch(() => {
      const ta = document.createElement("textarea");
      ta.value = textToCopy;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      copyBtnText.textContent = "Copied!";
      setTimeout(() => { copyBtnText.textContent = "Copy"; }, 1500);
      showToast("Copied to clipboard!");
    });
  });

  // Toast Notification
  function showToast(msg) {
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.add("show");
    setTimeout(() => {
      toast.classList.remove("show");
    }, 2000);
  }

  // History Drawer Functions
  function toggleHistoryDrawer() {
    const isHidden = historyBody.style.display === "none";
    historyBody.style.display = isHidden ? "flex" : "none";
    if (toggleChevron) {
      if (isHidden) {
        toggleChevron.classList.add("open");
      } else {
        toggleChevron.classList.remove("open");
      }
    }
    if (isHidden) {
      document.getElementById("historyCard")?.scrollIntoView({ behavior: "smooth" });
    }
  }

  historyToggle.addEventListener("click", toggleHistoryDrawer);
  if (historyIconBtn) historyIconBtn.addEventListener("click", toggleHistoryDrawer);

  function saveToHistory(reduction) {
    const newItem = {
      id: Date.now(),
      original: reduction.original,
      reduced: reduction.reduced,
      mode: reduction.mode,
      author: reduction.reducedBy || AUTHOR,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    historyItems.unshift(newItem);
    if (historyItems.length > 15) historyItems.pop();

    Storage.set("polishHistory", historyItems);
    renderHistory();
  }

  function renderHistory() {
    historyCount.textContent = historyItems.length;
    if (headerHistoryCount) headerHistoryCount.textContent = historyItems.length;
    if (historyItems.length === 0) {
      historyList.innerHTML = '<div class="history-empty">No previous drafts yet</div>';
      return;
    }

    historyList.innerHTML = "";
    historyItems.forEach((item) => {
      const div = document.createElement("div");
      div.className = "history-item";
      div.title = `Click to reload: "${item.reduced}"`;

      const textSpan = document.createElement("span");
      textSpan.className = "history-item-text";
      textSpan.textContent = item.reduced;

      const metaSpan = document.createElement("span");
      metaSpan.className = "history-item-meta";
      metaSpan.textContent = item.time;

      div.appendChild(textSpan);
      div.appendChild(metaSpan);

      div.addEventListener("click", () => {
        promptInput.value = item.original;
        handleInputLive();
        runOptimization();
        showToast("Loaded draft from history");
      });

      historyList.appendChild(div);
    });
  }

  clearHistoryBtn.addEventListener("click", () => {
    historyItems = [];
    Storage.set("polishHistory", []);
    renderHistory();
    showToast("History cleared");
  });
});
