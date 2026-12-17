(() => {
  if (window.yuheGuidesInitialized) return;
  window.yuheGuidesInitialized = true;

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(ta);
    return Boolean(ok);
  }

  function bindCopyChips() {
    for (const btn of document.querySelectorAll('.yh-copy-chip[data-copy]')) {
      if (btn.dataset.yhBound === '1') continue;
      btn.dataset.yhBound = '1';
      const codeEl = btn.querySelector('code');
      const original = codeEl ? codeEl.textContent : btn.getAttribute('data-copy') || '';
      btn.dataset.yhOriginal = original;
      let timerId = null;

      btn.addEventListener('click', async () => {
        const text = btn.getAttribute('data-copy');
        if (!text) return;
        try {
          const ok = await copyText(text);
          if (!ok) return;
          btn.classList.add('is-copied');
          if (codeEl) codeEl.textContent = '已复制 ✓';
          if (timerId !== null) window.clearTimeout(timerId);
          timerId = window.setTimeout(() => {
            btn.classList.remove('is-copied');
            if (codeEl) codeEl.textContent = btn.dataset.yhOriginal || text;
            timerId = null;
          }, 1400);
        } catch {
          // Ignore clipboard errors in restricted contexts.
        }
      });
    }
  }

  function hardenExternalLinks() {
    for (const link of document.querySelectorAll('a[href]')) {
      let parsed;
      try {
        parsed = new URL(link.href, location.href);
      } catch {
        continue;
      }
      if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') continue;
      if (parsed.origin !== location.origin) {
        const tokens = new Set((link.getAttribute('rel') || '').split(/\s+/).filter(Boolean));
        tokens.add('noopener');
        tokens.add('noreferrer');
        link.setAttribute('rel', Array.from(tokens).join(' '));
      }
    }
  }

  const ATTRIBUTION_STORAGE_KEY = 'yuhe:guides:attrib:v1';
  const ATTRIBUTION_KEYS = [
    'utm_source',
    'utm_medium',
    'utm_campaign',
    'utm_content',
    'ref',
    'acq',
  ];
  const ATTRIBUTION_TARGET_HOSTS = new Set(['www.yuhe.win', 'yuhe.win']);

  function sanitizeParamValue(raw) {
    if (typeof raw !== 'string') return '';
    const trimmed = raw.trim();
    if (!trimmed || trimmed.length > 128) return '';
    return /^[A-Za-z0-9._:@/+%-]+$/.test(trimmed) ? trimmed : '';
  }

  function loadStoredAttribution() {
    try {
      const raw = window.sessionStorage.getItem(ATTRIBUTION_STORAGE_KEY);
      if (!raw) return {};
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return {};
      const clean = {};
      for (const key of ATTRIBUTION_KEYS) {
        const val = sanitizeParamValue(parsed[key]);
        if (val) clean[key] = val;
      }
      return clean;
    } catch {
      return {};
    }
  }

  function captureAttributionParams() {
    const params = new URLSearchParams(window.location.search || '');
    const stored = loadStoredAttribution();
    let changed = false;
    for (const key of ATTRIBUTION_KEYS) {
      const val = sanitizeParamValue(params.get(key));
      if (val && stored[key] !== val) {
        stored[key] = val;
        changed = true;
      }
    }
    if (changed) {
      try {
        window.sessionStorage.setItem(ATTRIBUTION_STORAGE_KEY, JSON.stringify(stored));
      } catch {
        // Ignore storage errors in restricted privacy contexts.
      }
    }
    return stored;
  }

  function propagateAttributionLinks() {
    const attrib = captureAttributionParams();
    const entries = Object.entries(attrib);
    if (entries.length === 0) return;

    for (const link of document.querySelectorAll('a[href]')) {
      let parsed;
      try {
        parsed = new URL(link.href, location.href);
      } catch {
        continue;
      }
      if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') continue;
      if (!ATTRIBUTION_TARGET_HOSTS.has(parsed.hostname)) continue;
      if (parsed.pathname.startsWith('/guides')) continue;

      let updated = false;
      for (const [key, val] of entries) {
        if (!parsed.searchParams.has(key)) {
          parsed.searchParams.set(key, val);
          updated = true;
        }
      }
      if (updated) {
        link.href = parsed.toString();
      }
    }
  }

  function bindCopyMarkdownButtons() {
    for (const btn of document.querySelectorAll('.yh-copy-md-btn[data-copy-md]')) {
      if (btn.dataset.yhBound === '1') continue;
      btn.dataset.yhBound = '1';
      const originalLabel = btn.textContent || '复制 Markdown';
      btn.dataset.yhOriginal = originalLabel;
      let timerId = null;

      btn.addEventListener('click', async () => {
        const payloadEl = document.querySelector('script.yh-page-md');
        if (!payloadEl || !payloadEl.textContent) return;
        let markdown = '';
        try {
          markdown = JSON.parse(payloadEl.textContent);
        } catch {
          return;
        }
        if (typeof markdown !== 'string' || !markdown) return;
        try {
          const ok = await copyText(markdown);
          if (!ok) return;
          btn.classList.add('is-copied');
          btn.textContent = '已复制 Markdown ✓';
          if (timerId !== null) window.clearTimeout(timerId);
          timerId = window.setTimeout(() => {
            btn.classList.remove('is-copied');
            btn.textContent = btn.dataset.yhOriginal || originalLabel;
            timerId = null;
          }, 1600);
        } catch {
          // Ignore clipboard errors in restricted contexts.
        }
      });
    }
  }

  function onPage() {
    bindCopyChips();
    bindCopyMarkdownButtons();
    hardenExternalLinks();
    propagateAttributionLinks();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', onPage, { once: true });
  } else {
    onPage();
  }
  if (typeof document$ !== 'undefined') {
    document$.subscribe(onPage);
  }
})();
