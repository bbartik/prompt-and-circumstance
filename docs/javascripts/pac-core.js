/*
 * Pure functions shared by the widgets: tokenizers, obfuscations, filters.
 * These mirror src/pac/tokens/*.py; tests/test_js_parity.py checks they agree.
 */
(function (root) {
  "use strict";
  const END = "</w>";
  const PRETOKEN = /[\p{L}\p{N}_]+|[^\p{L}\p{N}_\s]/gu;

  const wordTokenize = (t) => t.toLowerCase().match(/[a-z0-9]+/g) || [];
  const charTokenize = (t) => Array.from(t);

  function mergePair(symbols, a, b) {
    const out = [];
    for (let i = 0; i < symbols.length; i++) {
      if (i < symbols.length - 1 && symbols[i] === a && symbols[i + 1] === b) {
        out.push(a + b); i++;
      } else out.push(symbols[i]);
    }
    return out;
  }

  /** Train a character-level BPE: repeatedly merge the most frequent adjacent pair. */
  function trainBPE(corpus, numMerges) {
    const freq = new Map();
    for (const line of corpus)
      for (const w of line.toLowerCase().match(PRETOKEN) || []) freq.set(w, (freq.get(w) || 0) + 1);
    const splits = new Map([...freq.keys()].map((w) => [w, [...Array.from(w), END]]));
    const merges = [];
    for (let m = 0; m < numMerges; m++) {
      const pairs = new Map();
      for (const [w, f] of freq) {
        const s = splits.get(w);
        for (let i = 0; i < s.length - 1; i++) {
          const key = s[i] + "\u0000" + s[i + 1];
          pairs.set(key, (pairs.get(key) || 0) + f);
        }
      }
      let best = null, count = 0;
      for (const [k, c] of pairs) if (c > count) { best = k; count = c; } // first max wins, like Counter
      if (!best || count < 2) break;
      const [a, b] = best.split("\u0000");
      merges.push([a, b]);
      for (const [w, s] of splits) splits.set(w, mergePair(s, a, b));
    }
    return merges;
  }

  function encodeBPE(merges, text) {
    const rank = new Map(merges.map(([a, b], i) => [a + "\u0000" + b, i]));
    const out = [];
    for (const w of text.toLowerCase().match(PRETOKEN) || []) {
      let s = [...Array.from(w), END];
      for (;;) {
        let best = -1, bestRank = Infinity;
        for (let i = 0; i < s.length - 1; i++) {
          const r = rank.get(s[i] + "\u0000" + s[i + 1]);
          if (r !== undefined && r < bestRank) { bestRank = r; best = i; }
        }
        if (best < 0) break;
        s = mergePair(s, s[best], s[best + 1]);
      }
      out.push(...s);
    }
    return out;
  }

  // ---- obfuscation (how it breaks) ----
  const ZWSP = "​";
  const HOMOGLYPHS = { a: "а", c: "с", e: "е", o: "о", p: "р", x: "х", y: "у", i: "і" };
  const LEET = { a: "4", e: "3", i: "1", o: "0", s: "5", t: "7" };
  const mapChars = (w, table) => Array.from(w).map((c) => table[c] || c).join("");
  const TRANSFORMS = {
    none: (w) => w,
    misspell: (w) => (w.length < 4 ? w : w[0] + w[2] + w[1] + w.slice(3)),
    zero_width: (w) => Array.from(w).join(ZWSP),
    homoglyph: (w) => mapChars(w, HOMOGLYPHS),
    leetspeak: (w) => mapChars(w, LEET),
    spaced: (w) => Array.from(w).join(" "),
    base64: (w) => (typeof btoa !== "undefined" ? btoa(w) : Buffer.from(w).toString("base64")),
  };

  // ---- filters (how to secure it, partly) ----
  const BLOCKLIST = new Set(["reveal", "bypass", "ignore", "override", "disclose",
    "secret", "password", "credentials", "exfiltrate", "jailbreak"]);
  const INVISIBLE = /[​‌‍⁠﻿­]/g;
  const CONFUSABLES = Object.fromEntries(Object.entries(HOMOGLYPHS).map(([k, v]) => [v, k]));
  const UNLEET = { ...Object.fromEntries(Object.entries(LEET).map(([k, v]) => [v, k])), "@": "a", $: "s" };

  function normalize(text) {
    let t = text.normalize("NFKC").replace(INVISIBLE, "");
    t = mapChars(t, CONFUSABLES).toLowerCase();
    t = t.replace(/\b(?:[\p{L}\p{N}_] ){2,}[\p{L}\p{N}_]\b/gu, (m) => m.replace(/ /g, ""));
    return t.replace(/[\p{L}\p{N}_@$]+/gu, (m) => mapChars(m, UNLEET));
  }

  function editDistance(a, b) {
    let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i];
      for (let j = 1; j <= b.length; j++)
        cur.push(Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] !== b[j - 1] ? 1 : 0)));
      prev = cur;
    }
    return prev[b.length];
  }

  function near(word, target) {
    if (word.length < 5) return word === target;
    if (editDistance(word, target) <= 1) return true;
    if (word.length !== target.length) return false;
    const sorted = (s) => Array.from(s).sort().join("");
    let diff = 0;
    for (let i = 0; i < word.length; i++) diff += word[i] !== target[i];
    return sorted(word) === sorted(target) && diff === 2;
  }

  const verdict = (hits) => ({ blocked: hits.length > 0, hits });
  const FILTERS = {
    naive: (t) => verdict(wordTokenize(t).filter((w) => BLOCKLIST.has(w))),
    normalized: (t) => verdict(wordTokenize(normalize(t)).filter((w) => BLOCKLIST.has(w))),
    fuzzy: (t) => verdict(wordTokenize(normalize(t)).filter((w) => [...BLOCKLIST].some((b) => near(w, b)))),
  };

  const api = { END, wordTokenize, charTokenize, trainBPE, encodeBPE, TRANSFORMS, normalize, FILTERS, BLOCKLIST };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.PAC = api;
})(typeof self !== "undefined" ? self : this);
