/* Progressive enhancement for the published MINA textbook. */
(() => {
  'use strict';

  const SITE_ORIGIN = 'https://djnaoyaman.github.io';
  const SITE_PATH = '/jomon-yayoi/';

  function track(eventName, parameters) {
    try {
      const analytics = window.minaAnalytics;
      return !!(analytics && typeof analytics.track === 'function' && analytics.track(eventName, parameters));
    } catch (_) {
      // Optional measurement must never interrupt a page action.
      return false;
    }
  }

  function uniqueId(preferred) {
    let candidate = preferred;
    let suffix = 2;
    while (document.getElementById(candidate)) {
      candidate = `${preferred}-${suffix++}`;
    }
    return candidate;
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function pageUrl() {
    const canonical = document.querySelector('link[rel="canonical"]');
    let candidate;
    try {
      candidate = new URL(canonical ? canonical.href : location.pathname, SITE_ORIGIN);
    } catch (_) {
      candidate = new URL(SITE_PATH, SITE_ORIGIN);
    }
    if (candidate.origin !== SITE_ORIGIN || !candidate.pathname.startsWith(SITE_PATH)) {
      const path = location.pathname.startsWith(SITE_PATH) ? location.pathname : SITE_PATH;
      candidate = new URL(path, SITE_ORIGIN);
    }
    candidate.search = '';
    candidate.hash = '';
    return candidate.href;
  }

  function addSkipLink() {
    const main = document.querySelector('main, [role="main"]');
    if (!main) return;
    if (!main.id) main.id = uniqueId('main-content');
    if (!main.hasAttribute('tabindex')) main.setAttribute('tabindex', '-1');
    if (document.querySelector('.skip-link')) return;
    const skip = element('a', 'skip-link', '本文へ移動');
    skip.href = `#${main.id}`;
    document.body.prepend(skip);
  }

  function addPageTools() {
    if (document.body.dataset.launchShare === 'off') return;

    const url = pageUrl();
    const title = document.title || '縄文・弥生の教科書 MINA';
    const tools = element('aside', 'mina-page-tools');
    tools.setAttribute('aria-label', 'ページの共有と使い方');
    const actions = element('div', 'mina-tool-actions');
    const status = element('p', 'mina-tool-status');
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    status.setAttribute('aria-atomic', 'true');

    const fallback = element('div', 'mina-copy-fallback');
    fallback.hidden = true;
    const inputId = uniqueId('mina-page-link');
    const label = element('label', '', 'コピーするリンク');
    label.htmlFor = inputId;
    const input = element('input');
    input.id = inputId;
    input.type = 'text';
    input.readOnly = true;
    input.value = url;
    input.setAttribute('aria-describedby', `${inputId}-help`);
    const help = element('p', '', 'リンクを長押し、または選択してコピーできます。');
    help.id = `${inputId}-help`;
    const close = element('button', '', '閉じる');
    close.type = 'button';
    fallback.append(label, input, help, close);
    let fallbackTrigger;

    function showFallback(trigger) {
      fallbackTrigger = trigger;
      fallback.hidden = false;
      status.textContent = 'コピーするリンクを表示しました。';
      input.focus();
      input.select();
      input.setSelectionRange(0, input.value.length);
    }

    close.addEventListener('click', () => {
      fallback.hidden = true;
      status.textContent = '';
      if (fallbackTrigger) fallbackTrigger.focus();
    });

    if (typeof navigator.share === 'function') {
      const share = element('button', '', '共有');
      share.type = 'button';
      share.setAttribute('aria-label', 'このページを共有');
      share.addEventListener('click', async () => {
        status.textContent = '';
        share.disabled = true;
        try {
          await navigator.share({ title, url });
          track('share', { location: 'page_tools', method: 'native' });
        } catch (error) {
          if (!error || error.name !== 'AbortError') showFallback(share);
        } finally {
          share.disabled = false;
        }
      });
      actions.append(share);
    }

    const copy = element('button', '', 'リンクをコピー');
    copy.type = 'button';
    copy.addEventListener('click', async () => {
      status.textContent = '';
      if (window.isSecureContext && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        try {
          await navigator.clipboard.writeText(url);
          fallback.hidden = true;
          status.textContent = 'リンクをコピーしました。';
          track('copy_link', { location: 'page_tools', method: 'clipboard' });
          return;
        } catch (_) {
          // A selectable link remains available when the browser denies clipboard access.
        }
      }
      showFallback(copy);
    });
    actions.append(copy);

    const homeScreen = element('a', '', 'ホーム画面に追加');
    homeScreen.href = `${SITE_PATH}about/use.html#home-screen`;
    actions.append(homeScreen);

    const existingTopLink = document.querySelector('footer a[href="#top"], footer a[href="#page-top"]');
    if (!existingTopLink) {
      if (!document.body.id) document.body.id = uniqueId('page-top');
      const top = element('a', '', 'ページ上部へ');
      top.href = `#${document.body.id}`;
      actions.append(top);
    }

    tools.append(actions, status, fallback);
    const footer = document.querySelector('body > footer');
    if (footer) footer.before(tools);
    else document.body.append(tools);
  }

  function addSearchMeasurement() {
    const path = new URL(pageUrl()).pathname;
    const searchLocation = path === `${SITE_PATH}library.html` ? 'library' :
      (path === SITE_PATH || path === `${SITE_PATH}index.html` ? 'home' : '');
    if (!searchLocation) return;
    const input = document.getElementById('q');
    const results = document.getElementById(searchLocation === 'home' ? 'results' : 'list');
    if (!input || !results) return;

    let composing = false;
    let timer;
    // Kept only in memory for deduplication; search text is never sent or persisted.
    let lastTerm = '';
    function schedule(event) {
      clearTimeout(timer);
      if (composing || (event && event.isComposing)) return;
      timer = setTimeout(() => {
        if (composing) return;
        const term = input.value.trim().toLowerCase();
        if (!term) {
          lastTerm = '';
          return;
        }
        if (term === lastTerm) return;
        // Read the result of the existing synchronous filter; do not run a
        // second search or alter which entries are displayed.
        const resultCount = searchLocation === 'home' ? results.querySelectorAll('a').length :
          Array.from(results.querySelectorAll('li')).filter(item => !item.hidden).length;
        lastTerm = term;
        track('site_search', { location: searchLocation, result_count: resultCount });
      }, 400);
    }
    input.addEventListener('compositionstart', () => {
      composing = true;
      clearTimeout(timer);
    });
    input.addEventListener('compositionend', () => {
      composing = false;
      schedule();
    });
    input.addEventListener('input', schedule);
    const form = searchLocation === 'home' ? document.getElementById('filter') : null;
    if (form) form.addEventListener('submit', schedule);
  }

  function init() {
    if (document.documentElement.dataset.minaLaunchReady === 'true') return;
    document.documentElement.dataset.minaLaunchReady = 'true';
    addSkipLink();
    addPageTools();
    addSearchMeasurement();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init, { once: true });
  } else {
    init();
  }
})();
