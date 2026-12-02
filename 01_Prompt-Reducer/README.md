# Prompt Reducer — Chrome Extension (Viketh's Build)

> **Author:** Viketh (`071`)  
> **Project:** `01_Prompt-Reducer` — Offline Manifest V3 Chrome Extension for LLM Prompt Optimization

A lightweight, 100% offline Chrome Extension (Manifest V3) customized by **Viketh** to make LLM prompts shorter, cleaner, and cheaper. It corrects spelling typos, expands shorthand abbreviations, strips conversational filler, normalizes corporate jargon, detects prompt intent, and reports token savings in real time with zero external API calls.

---

## Viketh's Customizations

- **Author Attribution & Metadata**:
  - Added Viketh (`071`) headers and `AUTHOR = "Viketh"` metadata in [`reducer.js`](./reducer.js) and [`popup.js`](./popup.js).
  - Exposed `PromptReducer.author` and `reducedBy` on every reduction result, updated [`manifest.json`](./manifest.json) to v`1.3.1` (`"Prompt Reducer by Viketh"`), and branded [`popup.html`](./popup.html).
- **AI/LLM Engineering Typo Additions**:
  - Extended `TYPO_MAP` in [`reducer.js`](./reducer.js) with common AI/LLM typos (`langchian` → `langchain`, `langgrph` → `langgraph`, `pydntic` → `pydantic`, `promts` → `prompts`, `documntation` → `documentation`, `tokenz` → `tokens`).
- **Custom Sample Prompt**:
  - Added a Viketh AI-lab prompt into `SAMPLE_PROMPTS` in [`popup.js`](./popup.js) to demo typo repair + filler stripping immediately.

---

## Project Structure

```text
01_Prompt-Reducer/
├── manifest.json   # Manifest V3 config (v1.3.1, popup, icons, "storage" permission)
├── popup.html      # Popup UI (draft canvas, 4 tone modes, diff tab, history drawer)
├── popup.css       # Studio Dark & Warm Paper themes
├── popup.js        # UI controller (live stats, typo badges, clipboard, local history)
├── reducer.js      # Core offline NLP engine (typo map, Damerau-Levenshtein, filler/jargon rules)
├── icons/          # Extension icons (16x16, 48x48, 128x128)
└── README.md       # Custom documentation
```

---

## Pipeline (`reducer.js`)

1. **Typo Correction (`correctAllTypos`)**: Protects `KNOWN_WORDS`, checks `TYPO_MAP`, and runs distance-1 Damerau-Levenshtein matching against `VOCAB_TARGETS`.
2. **Abbreviation Expansion (`expandAbbreviations`)**: Expands shorthand like `pls` → `please`, `w/` → `with`, `tbh` → `to be honest`.
3. **Filler Stripping (`stripFluff`)**: Removes conversational fluff (`can you please help me`, `at this point in time` → `now`, `due to the fact that` → `because`).
4. **Jargon Normalization (`normalizeJargon`)**: Replaces verbose terms (`utilize` / `leverage` → `use`, `facilitate` → `enable`).
5. **Token Estimation & Intent Detection**: Estimates tokens (`chars / 4`) and tags prompt intent (`Code & Dev`, `Debug`, `Summary`, etc.).

---

## Modes

| Mode | Behavior |
| :--- | :--- |
| ⚡ **Crisp** (default) | Maximum token reduction: typos + filler + jargon removal |
| ✍️ **Natural** | Cleans grammar while keeping a natural tone |
| 🤝 **Friendly** | Preserves a warm, polite tone |
| ✏️ **Typo Fix** | Fixes spelling only; preserves original wording |

---

## Install & Verify

### Load in Chrome
1. Open `chrome://extensions` in Google Chrome.
2. Enable **Developer mode** (top right).
3. Click **Load unpacked** and select this `01_Prompt-Reducer/` folder.
4. Pin **Prompt Reducer by Viketh** and click the toolbar icon.

### Quick Node.js Sanity Check
```bash
node -e "const r = require('./reducer.js'); console.log(r.reduce('can u pls help me optmize my langchian propmt', 'concise'))"
```
