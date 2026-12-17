// injector.js v1 - Antigravity Tieng Viet: dich chu tren giao dien, khong dong vao code/chat/terminal.
// Tu dien nap qua window.__AGVI_DICT__ (agvi.py gan vao). Khong gui du lieu di dau.
(() => {
  'use strict';
  const W = window;
  if (W.__AGVI__ && W.__AGVI__.v === 1) {
    if (W.__AGVI_DICT__) W.__AGVI__.setDict(W.__AGVI_DICT__);
    return;
  }

  // Vung KHONG dich (code, o nhap, terminal, tin nhan chat, ten file, lich su hoi thoai)
  const SKIP = [
    'code', 'pre', 'kbd', 'samp', 'script', 'style', 'noscript', 'textarea', 'input', 'select',
    '[contenteditable="true"]', '[contenteditable=""]',
    '.monaco-editor', '.monaco-diff-editor', '.explorer-folders-view',
    '.tabs-and-actions-container .tab-label', '.breadcrumbs-below-tabs', '#status\\.scm', '.xterm',
    '[data-testid="user-message-content"]',
    '[data-testid="conversation-row-sidebar"] a[href^="/c/"]',
    '[data-testid="conversation-row-sidebar"] span.truncate',
    '[data-testid="conversation-row-history"] a[href^="/c/"]',
    '[data-testid="conversation-row-history"] span.truncate',
    '[data-testid="conversation-navigator-turn"]',
    '[data-testid="breadcrumb-segment"]',
    '.prose', '.markdown', '[data-markdown-root]',
    '[data-agvi-ignore]'
  ].join(', ');
  // Vung khong thu thap "cau chua dich" (noi dung cua nguoi dung, khong phai chu giao dien)
  const SKIP_COLLECT = '[data-testid*="message"], [data-testid*="turn"], [data-testid*="terminal"], ' +
    '[data-testid*="history"], [data-testid="tab-file-tree-sidebar"], [aria-label="File path breadcrumbs"], [class*="xterm"]';
  const ATTRS = ['title', 'placeholder', 'aria-label'];
  const RE_ALPHA = /[A-Za-z]/;
  const RE_NOT_UI = /^(?:https?:\/\/|file:\/\/|vscode-file:\/\/|[A-Za-z]:\\|\/[\w.-]+\/|~\/|[@#][\w.-]+|\S+@\S+\.\S+|\d+(?:\.\d+)*%?$|v?\d+\.\d+\.\d+|[\w.-]+\.(?:md|json|m?js|cjs|tsx?|jsx|py|sh|cmd|bat|ps1|png|jpe?g|gif|webp|svg|mp[34]|wav|txt|ya?ml|toml|css|html|pdf|zip)$)/i;
  const RE_MODEL = /^(?:Gemini|Claude|GPT|Llama|Qwen|DeepSeek)\b/i;

  let dict = new Map();
  let tpls = [];                 // cau co bien so, vd "Showing {0} of {1}"
  const textState = new WeakMap(); // node -> {orig, out}
  const attrState = new WeakMap(); // el -> {attr: {orig, out}}
  const skipCache = new WeakMap();
  const missing = new Set();

  function escRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }

  function setDict(obj) {
    dict = new Map();
    tpls = [];
    for (const k of Object.keys(obj || {})) {
      const v = obj[k];
      if (typeof v !== 'string' || !v || k.startsWith('_')) continue;
      if (/\{\d+\}/.test(k)) {
        const re = new RegExp('^' + escRe(k).replace(/\\\{(\d+)\\\}/g, '(.+?)') + '$');
        const order = [...k.matchAll(/\{(\d+)\}/g)].map(m => +m[1]);
        tpls.push({ re, out: v, order });
      } else {
        dict.set(k, v);
      }
    }
    if (document.documentElement) walk(document.documentElement);
  }

  function translate(text) {
    const t = text.trim();
    if (!t || !RE_ALPHA.test(t)) return null;
    let v = dict.get(t);
    if (v === undefined) {
      for (const p of tpls) {
        const m = t.match(p.re);
        if (m) {
          const vals = {};
          p.order.forEach((idx, i) => { vals[idx] = m[i + 1]; });
          v = p.out.replace(/\{(\d+)\}/g, (_, i) => (vals[i] !== undefined ? vals[i] : ''));
          break;
        }
      }
    }
    if (v === undefined || v === t) return null;
    return text.replace(t, v); // giu nguyen khoang trang hai dau
  }

  function skipped(el) {
    if (!el || !el.closest) return true;
    let s = skipCache.get(el);
    if (s === undefined) { s = !!el.closest(SKIP); if (el.isConnected) skipCache.set(el, s); }
    return s;
  }

  function noteMissing(t, el) {
    if (missing.size >= 3000 || t.length < 2 || t.length > 160) return;
    if (RE_NOT_UI.test(t) || RE_MODEL.test(t) || !/[A-Za-z]{2}/.test(t)) return;
    if (el && el.closest && el.closest(SKIP_COLLECT)) return;
    missing.add(t);
  }

  function doText(n) {
    const p = n.parentElement;
    if (!p || skipped(p)) return;
    const cur = n.nodeValue;
    if (!cur) return;
    const st = textState.get(n);
    const base = st && cur === st.out ? st.orig : cur; // app tu doi chu -> lay chu moi lam goc
    const out = translate(base);
    if (out === null) {
      if (st && cur === st.out) { n.nodeValue = st.orig; textState.delete(n); } // tu dien bo cau nay -> tra lai
      else if (RE_ALPHA.test(base)) noteMissing(base.trim(), p);
      return;
    }
    if (out !== cur) { textState.set(n, { orig: base, out }); n.nodeValue = out; }
  }

  function doAttrs(el) {
    // o nhap: khong dong vao noi dung, nhung van dich chu goi y (placeholder/title)
    const host = (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') ? el.parentElement : el;
    if (skipped(host)) return;
    let states = attrState.get(el);
    for (const a of ATTRS) {
      const cur = el.getAttribute(a);
      if (cur === null) continue;
      const st = states && states[a];
      const base = st && cur === st.out ? st.orig : cur;
      const out = translate(base);
      if (out === null) {
        if (st && cur === st.out) { el.setAttribute(a, st.orig); delete states[a]; }
        continue;
      }
      if (out !== cur) {
        if (!states) { states = {}; attrState.set(el, states); }
        states[a] = { orig: base, out };
        el.setAttribute(a, out);
      }
    }
  }

  function walk(root) {
    if (!root) return;
    if (root.nodeType === 3) { doText(root); return; }
    if (root.nodeType !== 1) return;
    doAttrs(root);
    if (skipped(root)) return;
    const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode(n) {
        if (n.nodeType === 1) {
          if (!skipped(n)) return NodeFilter.FILTER_ACCEPT;
          if (n.tagName === 'INPUT' || n.tagName === 'TEXTAREA') doAttrs(n); // van dich placeholder
          return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    let n;
    while ((n = tw.nextNode())) {
      if (n.nodeType === 3) doText(n); else doAttrs(n);
    }
  }

  // Theo doi giao dien thay doi, gom lai xu ly moi khung hinh (nhe may)
  const queue = new Set();
  let scheduled = false;
  function flush() {
    scheduled = false;
    const items = [...queue];
    queue.clear();
    for (const n of items) { if (n.isConnected) walk(n); }
  }
  function enqueue(n) {
    queue.add(n);
    if (!scheduled) { scheduled = true; requestAnimationFrame(flush); }
  }
  function start() {
    new MutationObserver((muts) => {
      for (const m of muts) {
        if (m.type === 'childList') m.addedNodes.forEach(enqueue);
        else if (m.type === 'characterData') enqueue(m.target);
        else if (m.type === 'attributes') enqueue(m.target);
      }
    }).observe(document.documentElement, {
      childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS
    });
  }

  W.__AGVI__ = {
    v: 1,
    setDict,
    takeMissing() { const a = [...missing]; missing.clear(); return a; },
    size() { return dict.size + tpls.length; }
  };
  dict = new Map();
  const init = () => { setDict(W.__AGVI_DICT__ || {}); start(); };
  if (document.documentElement) init();
  else document.addEventListener('DOMContentLoaded', init, { once: true });
})();
