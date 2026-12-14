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

  function onPage() {
    bindCopyChips();
    hardenExternalLinks();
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
