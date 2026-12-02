/**
 * Viketh | PromptReducer - Core NLP, Token Counting, Typo Correction & Normalization Engine
 * Author: Viketh (071)
 * Designed for Chrome Extensions & LLM Prompt Optimization.
 */

(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.PromptReducer = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const AUTHOR = "Viketh";

  // =========================================================================
  // 1. KNOWN VALID WORDS (Never alter these)
  // =========================================================================
  const KNOWN_WORDS = new Set([
    "a", "about", "above", "across", "action", "actually", "add", "after", "again", "against",
    "all", "almost", "alone", "along", "already", "also", "always", "am", "an", "and", "another",
    "any", "anyone", "anything", "anywhere", "apply", "are", "aren't", "around", "as", "ask", "at",
    "back", "be", "became", "because", "become", "been", "before", "began", "begin", "behind",
    "being", "believe", "below", "best", "better", "between", "big", "bit", "both", "brief",
    "build", "built", "but", "by", "call", "came", "can", "can't", "case", "change", "check",
    "clean", "cleanly", "clear", "clearly", "close", "code", "coding", "come", "complete",
    "completely", "correct", "correctly", "could", "couldn't", "course", "create", "data", "database",
    "debug", "did", "didn't", "different", "do", "does", "doesn't", "doing", "done", "don't",
    "down", "each", "early", "easily", "easy", "either", "end", "enough", "error", "even",
    "every", "example", "explain", "face", "fact", "far", "fast", "faster", "feel", "few",
    "file", "find", "first", "fix", "fixed", "for", "format", "found", "from", "front",
    "full", "function", "general", "get", "gets", "give", "given", "giving", "go", "goes",
    "good", "got", "great", "group", "had", "hadn't", "has", "hasn't", "have", "haven't",
    "having", "he", "help", "helping", "her", "here", "high", "him", "his", "how", "however",
    "i", "if", "important", "in", "input", "instead", "into", "is", "isn't", "issue", "it",
    "item", "its", "it's", "itself", "just", "keep", "key", "kind", "knew", "know", "known",
    "large", "last", "later", "least", "leave", "left", "less", "let", "like", "likely",
    "line", "list", "little", "live", "long", "look", "made", "main", "make", "making",
    "many", "may", "maybe", "me", "mean", "might", "mode", "model", "more", "most", "move",
    "much", "must", "my", "myself", "name", "need", "needed", "never", "new", "next", "no",
    "not", "now", "number", "of", "off", "often", "old", "on", "once", "one", "only", "open",
    "optimize", "optimized", "optimizer", "or", "order", "original", "other", "others", "our",
    "out", "output", "over", "own", "part", "pass", "past", "per", "perfect", "perfectly",
    "place", "plan", "please", "point", "possible", "post", "problem", "process", "produce",
    "program", "prompt", "proper", "properly", "provide", "put", "query", "quick", "quickly",
    "quite", "rather", "read", "ready", "real", "really", "reduce", "reduced", "request",
    "require", "response", "result", "return", "right", "run", "said", "same", "say", "saying",
    "says", "second", "see", "seem", "seemed", "seems", "seen", "send", "sent", "set",
    "she", "should", "shouldn't", "show", "side", "simple", "simply", "since", "small", "so",
    "some", "someone", "something", "sometimes", "soon", "standard", "start", "state", "step",
    "still", "stop", "structure", "structured", "such", "sure", "system", "take", "tell",
    "test", "than", "thank", "thanks", "that", "that's", "the", "their", "them", "then",
    "there", "therefore", "these", "they", "thing", "things", "think", "this", "those",
    "though", "thought", "three", "through", "time", "to", "together", "told", "too", "took",
    "tool", "tools", "total", "true", "try", "two", "type", "under", "understand", "until",
    "up", "upon", "use", "used", "useful", "user", "using", "usually", "value", "various",
    "very", "view", "want", "wanted", "was", "wasn't", "way", "we", "well", "went", "were",
    "weren't", "what", "whatever", "when", "where", "which", "while", "who", "whole", "why",
    "will", "with", "within", "without", "word", "words", "work", "worker", "working", "works",
    "world", "would", "wouldn't", "write", "writer", "writing", "written", "wrong", "yes",
    "yet", "you", "young", "your", "you're", "yours"
  ]);

  // =========================================================================
  // 2. COMPREHENSIVE TYPO & SPELL CORRECTION DICTIONARY
  // =========================================================================
  const TYPO_MAP = {
    // Direct user-reported typos
    "wotk": "work",
    "wotking": "working",
    "wrok": "work",
    "wroking": "working",
    "workk": "work",
    "strcutre": "structure",
    "struture": "structure",
    "structur": "structure",
    "strucutre": "structure",
    "shound": "should",
    "shoundt": "shouldn't",
    "shoud": "should",
    "shoudl": "should",
    "reccomder": "recommender",
    "recomender": "recommender",
    "recomend": "recommend",
    "reccomend": "recommend",

    // Code & Dev Typos
    "functoin": "function",
    "funtion": "function",
    "funciton": "function",
    "functin": "function",
    "retun": "return",
    "retrun": "return",
    "reutrn": "return",
    "impliment": "implement",
    "implemnt": "implement",
    "craete": "create",
    "generat": "generate",
    "genrate": "generate",
    "execut": "execute",
    "excuted": "executed",
    "optmize": "optimize",
    "optmise": "optimize",
    "optmized": "optimized",
    "wrtie": "write",
    "writting": "writing",
    "algoritm": "algorithm",
    "algortihm": "algorithm",
    "databse": "database",
    "datbase": "database",
    "variabl": "variable",
    "varible": "variable",
    "paramater": "parameter",
    "paramter": "parameter",
    "arguement": "argument",
    "statemnt": "statement",
    "packge": "package",
    "dependancy": "dependency",
    "librery": "library",
    "exampel": "example",
    "exmaple": "example",
    "lenght": "length",
    "widht": "width",
    "heigth": "height",
    "interfac": "interface",
    "propmt": "prompt",
    "prmpt": "prompt",
    "promt": "prompt",
    "respons": "response",
    "responce": "response",
    "requst": "request",
    "reqeust": "request",
    "messge": "message",
    "connetion": "connection",
    "conect": "connect",
    "pyhton": "python",
    "pyton": "python",
    "javascrip": "javascript",
    "javasript": "javascript",
    "typscript": "typescript",
    "enviroment": "environment",
    "environmnt": "environment",
    "servr": "server",
    "cleint": "client",
    "aplication": "application",
    "applacation": "application",

    // Everyday English Typos
    "teh": "the",
    "taht": "that",
    "thsi": "this",
    "htis": "this",
    "waht": "what",
    "whta": "what",
    "wiht": "with",
    "whit": "with",
    "fro": "for",
    "adn": "and",
    "nad": "and",
    "becuase": "because",
    "becasue": "because",
    "untill": "until",
    "occured": "occurred",
    "ocurred": "occurred",
    "seperate": "separate",
    "definatly": "definitely",
    "definately": "definitely",
    "recieve": "receive",
    "recive": "receive",
    "beleive": "believe",
    "wierd": "weird",
    "neccessary": "necessary",
    "necesary": "necessary",
    "neccesary": "necessary",
    "truely": "truly",
    "completly": "completely",
    "goverment": "government",
    "differnt": "different",
    "diffrent": "different",
    "immediatly": "immediately",
    "imediately": "immediately",
    "succesful": "successful",
    "begining": "beginning",
    "tommorrow": "tomorrow",
    "tomorow": "tomorrow",
    "defualt": "default",
    "flase": "false",
    "ture": "true",
    "eror": "error",
    "erorr": "error",
    "erors": "errors",

    // Additional Async & Web Dev Typos
    "awiat": "await",
    "waiat": "await",
    "propely": "properly",
    "properli": "properly",
    "cleen": "clean",
    "clene": "clean",
    "modren": "modern",
    "mordern": "modern",
    "navbaar": "navbar",
    "navbr": "navbar",
    "hovr": "hover",
    "hoover": "hover",
    "animatoin": "animation",
    "animaton": "animation",
    "autentication": "authentication",
    "authintication": "authentication",
    "leek": "leak",
    "leeking": "leaking",
    "querys": "queries",

    // Science, Academic & Articles
    "quantm": "quantum",
    "quantam": "quantum",
    "computng": "computing",
    "computin": "computing",
    "fiv": "five",
    "exampels": "examples",
    "summarise": "summarize",
    "reserch": "research",
    "reaserch": "research",
    "artical": "article",
    "takeawys": "takeaways",
    "meetng": "meeting",

    // Algorithms & Debugging
    "recusive": "recursive",
    "recurisve": "recursive",
    "becaus": "because",
    "ovrflow": "overflow",
    "exseption": "exception",
    "excaption": "exception",

    // Professional & ML
    "professoinal": "professional",
    "profesional": "professional",
    "explaneing": "explaining",
    "explaning": "explaining",
    "deelay": "delay",
    "dely": "delay",
    "recomended": "recommended",
    "libreries": "libraries",
    "buildng": "building",
    "learnng": "learning",

    // LLM & AI Engineering Typos (Viketh's Custom Additions)
    "langchian": "langchain",
    "langgrph": "langgraph",
    "pydntic": "pydantic",
    "promts": "prompts",
    "documntation": "documentation",
    "tokenz": "tokens"
  };

  const VOCAB_TARGETS = [
    "work", "worker", "working", "world", "write", "writing",
    "should", "could", "would", "might", "shall", "must",
    "structure", "structured", "strict", "string", "stream",
    "function", "feature", "format", "filter", "finish",
    "python", "program", "process", "project", "prompt",
    "optimize", "optimizer", "optimal", "option",
    "recommend", "recommender", "require", "request", "response",
    "database", "debugger", "developer", "development",
    "algorithm", "application", "argument", "parameter",
    "connection", "constant", "environment", "execute",
    "package", "reference", "server", "system", "variable"
  ];

  function getDamerauLevenshtein(a, b) {
    if (Math.abs(a.length - b.length) > 1) return 99;
    const al = a.length;
    const bl = b.length;
    const matrix = [];
    for (let i = 0; i <= al; i++) matrix[i] = [i];
    for (let j = 0; j <= bl; j++) matrix[0][j] = j;

    for (let i = 1; i <= al; i++) {
      for (let j = 1; j <= bl; j++) {
        const cost = a[i - 1] === b[j - 1] ? 0 : 1;
        matrix[i][j] = Math.min(
          matrix[i - 1][j] + 1,
          matrix[i][j - 1] + 1,
          matrix[i - 1][j - 1] + cost
        );
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
          matrix[i][j] = Math.min(matrix[i][j], matrix[i - 2][j - 2] + 1);
        }
      }
    }
    return matrix[al][bl];
  }

  function collapseRepeatedLetters(word) {
    return word.replace(/(.)\1{2,}/g, "$1");
  }

  function correctSingleWord(token) {
    const match = token.match(/^([^a-zA-Z0-9]*)([a-zA-Z0-9'-]+)([^a-zA-Z0-9]*)$/);
    if (!match) return { original: token, corrected: token, wasFixed: false };

    const prefix = match[1];
    const core = match[2];
    const suffix = match[3];

    const lower = collapseRepeatedLetters(core.toLowerCase());

    // 1. If it's already a known valid word, DO NOT touch it!
    if (KNOWN_WORDS.has(lower)) {
      return { original: core, corrected: token, wasFixed: false };
    }

    let replacement = null;

    // 2. Direct Typo Map lookup
    if (TYPO_MAP[lower]) {
      replacement = TYPO_MAP[lower];
    }
    // 3. Fuzzy Levenshtein match for unknown words >= 4 chars
    else if (lower.length >= 4) {
      for (const vocab of VOCAB_TARGETS) {
        if (getDamerauLevenshtein(lower, vocab) === 1) {
          replacement = vocab;
          break;
        }
      }
    }

    if (replacement && replacement !== lower) {
      let finalWord = replacement;
      if (core === core.toUpperCase() && core.length > 1) {
        finalWord = replacement.toUpperCase();
      } else if (core[0] === core[0].toUpperCase()) {
        finalWord = replacement.charAt(0).toUpperCase() + replacement.slice(1);
      }
      return {
        original: core,
        corrected: prefix + finalWord + suffix,
        wasFixed: true
      };
    }

    return { original: core, corrected: token, wasFixed: false };
  }

  function correctAllTypos(text) {
    if (!text) return { text: "", fixes: [] };
    const tokens = text.split(/(\s+)/);
    const fixes = [];

    const correctedTokens = tokens.map((token) => {
      if (/^\s+$/.test(token)) return token;
      const res = correctSingleWord(token);
      if (res.wasFixed) {
        fixes.push({ from: res.original, to: res.corrected });
      }
      return res.corrected;
    });

    return {
      text: correctedTokens.join(""),
      fixes
    };
  }

  // =========================================================================
  // 3. DICTIONARIES & MAPPINGS (Slang, Jargon, Fluff)
  // =========================================================================
  const ABBREVIATIONS = {
    "pls": "please",
    "plz": "please",
    "u": "you",
    "ur": "your",
    "r": "are",
    "rn": "right now",
    "idk": "I do not know",
    "tbh": "to be honest",
    "imo": "in my opinion",
    "imho": "in my humble opinion",
    "asap": "as soon as possible",
    "tldr": "summary",
    "tl;dr": "summary",
    "w/": "with",
    "w/o": "without",
    "b/c": "because",
    "bc": "because",
    "btw": "by the way",
    "fyi": "for your information",
    "poc": "proof of concept",
    "mvp": "minimum viable product",
    "pr": "pull request",
    "ui": "UI",
    "ux": "UX",
    "api": "API",
    "db": "database",
    "cfg": "config",
    "env": "environment",
    "repo": "repository",
    "specs": "specifications",
    "stats": "statistics",
    "approx": "approximately",
    "algo": "algorithm",
    "diff": "difference",
    "calc": "calculate",
    "auth": "authentication",
    "dev": "developer",
    "doc": "documentation",
    "docs": "documentation"
  };

  const FLUFF_PATTERNS = [
    { pattern: /\b(could you|can you|would you mind|would you|will you)\s+(please\s+)?(help me\s+)?(to\s+)?/gi, replacement: "" },
    { pattern: /\bi (was wondering|wondered|am wondering) if you (could|can|might)\s+/gi, replacement: "" },
    { pattern: /\bi (want|need|would like) you to (please\s+)?/gi, replacement: "" },
    { pattern: /\bi'm looking for (a way to|some help to)\s+/gi, replacement: "" },
    { pattern: /\bact as an? expert (in|at)\s+/gi, replacement: "As an expert in " },
    { pattern: /\bkindly\s+/gi, replacement: "" },
    { pattern: /\bplease\s+/gi, replacement: "" },
    { pattern: /\bat this (point in time|moment in time)\b/gi, replacement: "now" },
    { pattern: /\bin order to\b/gi, replacement: "to" },
    { pattern: /\bdue to the fact that\b/gi, replacement: "because" },
    { pattern: /\bfor the purpose of\b/gi, replacement: "for" },
    { pattern: /\bwith regard to\b/gi, replacement: "regarding" },
    { pattern: /\bin the event that\b/gi, replacement: "if" },
    { pattern: /\bas a matter of fact\b/gi, replacement: "actually" },
    { pattern: /\bneedless to say\b/gi, replacement: "" },
    { pattern: /\ball things considered\b/gi, replacement: "" },
    { pattern: /\bat the end of the day\b/gi, replacement: "" },
    { pattern: /\bfirst and foremost\b/gi, replacement: "first" },
    { pattern: /\bin today's world\b/gi, replacement: "" },
    { pattern: /\bwithout further ado\b/gi, replacement: "" },
    { pattern: /\blet me know what you think\b/gi, replacement: "" },
    { pattern: /\bthank you (very much|so much)?\b/gi, replacement: "" },
    { pattern: /\bthanks in advance\b/gi, replacement: "" },
    { pattern: /\bi hope this helps\b/gi, replacement: "" }
  ];

  const JARGON_MAPPINGS = {
    "leverage": "use",
    "utilize": "use",
    "utilization": "use",
    "facilitate": "enable",
    "expedite": "hasten",
    "synergize": "combine",
    "actionable": "concrete",
    "paradigm shift": "major change",
    "bandwidth": "capacity",
    "circle back": "follow up",
    "touch base": "contact",
    "low-hanging fruit": "easy tasks",
    "boil the ocean": "overcomplicate",
    "move the needle": "make progress",
    "deep dive into": "analyze",
    "flesh out": "detail",
    "unpack": "explain",
    "holistic approach": "complete approach"
  };

  const CONVERSATIONAL_STOPWORDS = new Set([
    "basically", "literally", "honestly", "actually", "frankly",
    "essentially", "obviously", "just", "really", "very"
  ]);

  // Clean Intent Classification (Zero movie references)
  const INTENT_RULES = [
    {
      type: "CODE",
      label: "Code & Dev",
      icon: "💻",
      color: "#6366f1",
      keywords: ["code", "function", "api", "script", "python", "javascript", "bug", "sql", "css", "html", "react", "class", "refactor", "algorithm", "regex", "endpoint", "backend", "frontend", "docker"]
    },
    {
      type: "DEBUG",
      label: "Troubleshooting",
      icon: "🐞",
      color: "#ef4444",
      keywords: ["error", "fix", "debug", "issue", "crash", "traceback", "not working", "exception", "failed", "broken", "syntaxerror"]
    },
    {
      type: "EXPLANATION",
      label: "Explanation",
      icon: "💡",
      color: "#eab308",
      keywords: ["explain", "how does", "what is", "why does", "concept", "teach me", "difference between", "overview", "definition", "meaning of"]
    },
    {
      type: "WRITING",
      label: "Writing & Copy",
      icon: "✍️",
      color: "#ec4899",
      keywords: ["write", "essay", "article", "email", "blog", "story", "copywriting", "rewrite", "letter", "draft", "tone", "caption"]
    },
    {
      type: "SUMMARY",
      label: "Summarization",
      icon: "📋",
      color: "#10b981",
      keywords: ["summarize", "summary", "tldr", "key points", "bullet points", "recap", "shorten", "condense", "brief"]
    },
    {
      type: "SUGGESTIONS",
      label: "Suggestions & Picks",
      icon: "🎯",
      color: "#8b5cf6",
      keywords: ["recommend", "suggest", "best", "top", "tools", "options", "alternatives", "picks", "compare"]
    },
    {
      type: "TRANSLATION",
      label: "Translation",
      icon: "🌐",
      color: "#06b6d4",
      keywords: ["translate", "spanish", "french", "german", "hindi", "japanese", "chinese", "translation", "language"]
    }
  ];

  // =========================================================================
  // 4. TOKEN ESTIMATOR
  // =========================================================================
  function estimateTokens(text) {
    if (!text || typeof text !== "string") return 0;
    const trimmed = text.trim();
    if (!trimmed) return 0;

    const tokens = trimmed.match(/[\w]+|[^\s\w]/g);
    if (!tokens) return Math.ceil(trimmed.length / 4);

    let count = 0;
    for (let i = 0; i < tokens.length; i++) {
      const tok = tokens[i];
      if (tok.length > 6) {
        count += Math.ceil(tok.length / 4);
      } else {
        count += 1;
      }
    }
    return Math.max(1, count);
  }

  function getStats(text) {
    const chars = text.length;
    const words = text.trim() ? text.trim().split(/\s+/).length : 0;
    const tokens = estimateTokens(text);
    return { chars, words, tokens };
  }

  // =========================================================================
  // 5. INTENT CLASSIFICATION
  // =========================================================================
  function detectIntent(text) {
    if (!text) return { type: "GENERAL", label: "General", icon: "⚡", color: "#64748b", confidence: 0 };
    const lower = text.toLowerCase();

    let bestMatch = null;
    let maxScore = 0;

    for (const rule of INTENT_RULES) {
      let score = 0;
      for (const kw of rule.keywords) {
        const regex = new RegExp(`\\b${kw}\\b`, "i");
        if (regex.test(lower)) {
          score += kw.length > 5 ? 2 : 1;
        }
      }
      if (score > maxScore) {
        maxScore = score;
        bestMatch = rule;
      }
    }

    if (bestMatch && maxScore > 0) {
      return {
        type: bestMatch.type,
        label: bestMatch.label,
        icon: bestMatch.icon,
        color: bestMatch.color,
        confidence: Math.min(1, maxScore / 3)
      };
    }

    return { type: "GENERAL", label: "General Query", icon: "⚡", color: "#64748b", confidence: 0.5 };
  }

  // =========================================================================
  // 6. MAPPERS & NORMALIZERS
  // =========================================================================
  function expandAbbreviations(text) {
    let result = text;
    for (const [abbr, expansion] of Object.entries(ABBREVIATIONS)) {
      const escaped = abbr.replace(/[/\\^$*+?.()|[\]{}]/g, "\\$&");
      const regex = new RegExp(`\\b${escaped}\\b`, "gi");
      result = result.replace(regex, (match) => {
        if (match[0] === match[0].toUpperCase()) {
          return expansion.charAt(0).toUpperCase() + expansion.slice(1);
        }
        return expansion;
      });
    }
    return result;
  }

  function stripFluff(text) {
    let result = text;
    for (const { pattern, replacement } of FLUFF_PATTERNS) {
      result = result.replace(pattern, replacement);
    }
    return result;
  }

  function normalizeJargon(text) {
    let result = text;
    for (const [jargon, simple] of Object.entries(JARGON_MAPPINGS)) {
      const regex = new RegExp(`\\b${jargon}\\b`, "gi");
      result = result.replace(regex, simple);
    }
    return result;
  }

  function removeFillerWords(text) {
    const words = text.split(/\s+/);
    const filtered = words.filter((w) => {
      const clean = w.toLowerCase().replace(/[^a-z]/g, "");
      return !CONVERSATIONAL_STOPWORDS.has(clean);
    });
    return filtered.join(" ");
  }

  function cleanSentenceFormatting(text) {
    let s = text
      .replace(/\s+/g, " ")
      .replace(/\s*([,.?!;:])\s*/g, "$1 ")
      .replace(/\s+\n/g, "\n")
      .trim();

    s = s.replace(/(^\w|\.\s+\w)/g, (c) => c.toUpperCase());
    return s;
  }

  // =========================================================================
  // 7. AUTHENTIC HUMAN STYLES & TYPO CORRECTION
  // =========================================================================
  function toConcise(text) {
    const typoResult = correctAllTypos(text);
    let out = expandAbbreviations(typoResult.text);
    out = stripFluff(out);
    out = normalizeJargon(out);
    out = removeFillerWords(out);
    out = cleanSentenceFormatting(out);
    return { text: out, fixes: typoResult.fixes };
  }

  function toNatural(text) {
    const typoResult = correctAllTypos(text);
    let out = typoResult.text;

    // Convert casual texting shortcuts to articulate human prose
    const naturalSlang = {
      "pls": "please",
      "plz": "please",
      "u": "you",
      "ur": "your",
      "r": "are",
      "tbh": "to be honest",
      "imo": "in my view",
      "imho": "in my opinion",
      "asap": "as soon as possible",
      "fyi": "for context",
      "idk": "I don't know",
      "atm": "currently"
    };

    for (const [slang, repl] of Object.entries(naturalSlang)) {
      const reg = new RegExp(`\\b${slang}\\b`, "gi");
      out = out.replace(reg, repl);
    }

    out = cleanSentenceFormatting(out);
    return { text: out, fixes: typoResult.fixes };
  }

  function toFriendly(text) {
    const typoResult = correctAllTypos(text);
    let out = toNatural(typoResult.text).text;

    // Soften abrupt commands into warm, polite requests
    if (/^(fix|make|write|create|update|optimize|check)\b/i.test(out)) {
      out = "Could you please " + out.charAt(0).toLowerCase() + out.slice(1);
    }
    out = cleanSentenceFormatting(out);
    return { text: out, fixes: typoResult.fixes };
  }

  function toStructuredHuman(text) {
    const typoResult = correctAllTypos(text);
    const cleanText = toConcise(typoResult.text).text;
    const intent = detectIntent(cleanText);

    // Human-style brief without cheesy [Role] robotic AI tags
    let category = "Focus";
    if (intent.type === "CODE") category = "Engineering Brief";
    else if (intent.type === "DEBUG") category = "Troubleshooting Objective";
    else if (intent.type === "SUMMARY") category = "Executive Summary";
    else if (intent.type === "EXPLANATION") category = "Key Topic";

    const lines = cleanText.split(/[.?!]\s+/).filter(Boolean);
    const mainAction = lines[0] || cleanText;
    const additional = lines.slice(1);

    let formatted = `Objective: ${mainAction.trim()}.`;
    if (additional.length > 0) {
      formatted += "\n\nKey Points:\n" + additional.map(l => `• ${l.trim()}`).join("\n");
    }

    return { text: formatted, fixes: typoResult.fixes };
  }

  function generateDiff(original, polished) {
    const origWords = (original || "").trim().split(/\s+/).filter(Boolean);
    const polishWords = (polished || "").trim().split(/\s+/).filter(Boolean);

    const diffs = [];
    let i = 0, j = 0;
    while (i < origWords.length || j < polishWords.length) {
      const orig = origWords[i];
      const pol = polishWords[j];

      if (orig && pol && orig.toLowerCase().replace(/[.,!?;:]/g, "") === pol.toLowerCase().replace(/[.,!?;:]/g, "")) {
        diffs.push({ type: "same", text: pol });
        i++;
        j++;
      } else if (pol && (!orig || !origWords.slice(i, i + 3).some(w => w.toLowerCase() === pol.toLowerCase()))) {
        diffs.push({ type: "added", text: pol });
        j++;
      } else if (orig && (!pol || !polishWords.slice(j, j + 3).some(w => w.toLowerCase() === orig.toLowerCase()))) {
        diffs.push({ type: "removed", text: orig });
        i++;
      } else {
        if (orig) diffs.push({ type: "removed", text: orig });
        if (pol) diffs.push({ type: "added", text: pol });
        i++;
        j++;
      }
    }
    return diffs;
  }

  // =========================================================================
  // 8. UNIFIED STATE & ENGINE API
  // =========================================================================
  class ReducerState {
    constructor() {
      this.lastResult = null;
      this.history = [];
    }

    process(rawPrompt, mode = "concise") {
      if (!rawPrompt || !rawPrompt.trim()) return null;

      const original = rawPrompt.trim();
      const origStats = getStats(original);
      const intent = detectIntent(original);

      let reduced = "";
      let typoFixes = [];

      if (mode === "concise") {
        const res = toConcise(original);
        reduced = res.text;
        typoFixes = res.fixes;
      } else if (mode === "natural" || mode === "clean") {
        const res = toNatural(original);
        reduced = res.text;
        typoFixes = res.fixes;
      } else if (mode === "friendly") {
        const res = toFriendly(original);
        reduced = res.text;
        typoFixes = res.fixes;
      } else if (mode === "structured") {
        const res = toStructuredHuman(original);
        reduced = res.text;
        typoFixes = res.fixes;
      } else {
        const res = correctAllTypos(original);
        reduced = res.text;
        typoFixes = res.fixes;
      }

      const reducedStats = getStats(reduced);
      const savedTokens = Math.max(0, origStats.tokens - reducedStats.tokens);
      const savingsPercent = origStats.tokens > 0 
        ? Math.round((savedTokens / origStats.tokens) * 100) 
        : 0;

      const result = {
        original,
        reduced,
        mode,
        intent,
        typoFixes,
        reducedBy: AUTHOR,
        stats: {
          originalChars: origStats.chars,
          reducedChars: reducedStats.chars,
          originalWords: origStats.words,
          reducedWords: reducedStats.words,
          originalTokens: origStats.tokens,
          reducedTokens: reducedStats.tokens,
          savedTokens,
          savingsPercent
        },
        timestamp: Date.now()
      };

      this.lastResult = result;
      this.history.unshift(result);
      if (this.history.length > 20) this.history.pop();

      return result;
    }
  }

  const globalState = new ReducerState();

  return {
    author: AUTHOR,
    state: globalState,
    reduce: (prompt, mode) => globalState.process(prompt, mode),
    correctAllTypos,
    estimateTokens,
    getStats,
    detectIntent,
    expandAbbreviations,
    stripFluff,
    normalizeJargon,
    toConcise,
    toNatural,
    toFriendly,
    toStructuredHuman,
    generateDiff,
    ABBREVIATIONS,
    JARGON_MAPPINGS,
    TYPO_MAP,
    KNOWN_WORDS
  };
});
