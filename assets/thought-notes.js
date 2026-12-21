/* One optional reader reflection, available only in the current tab/session.
   No network calls, analytics events, form submission or HTML insertion. */
(() => {
  'use strict';
  const keys = {first: 'mina.thought.first.v1', last: 'mina.thought.last.v1'};
  const fallback = Object.create(null);
  const get = k => { try { return sessionStorage.getItem(keys[k]) || ''; } catch (_) { return fallback[k] || ''; } };
  const put = (k, v) => {
    fallback[k] = v;
    try { if (v) sessionStorage.setItem(keys[k], v); else sessionStorage.removeItem(keys[k]); } catch (_) {}
  };
  const bind = () => {
    document.querySelectorAll('[data-thought-memo]').forEach(panel => {
      const k = panel.dataset.thoughtMemo;
      const field = panel.querySelector('input');
      const echo = panel.querySelector('#thought-first-echo');
      if (!keys[k] || !field) return;
      const refresh = () => {
        field.value = get(k);
        if (echo) echo.textContent = get('first') || '最初に浮かんだことを、思い出せますか。';
      };
      field.addEventListener('input', () => put(k, field.value.slice(0,60)));
      panel.querySelector('[data-thought-clear]')?.addEventListener('click', () => { put(k, ''); refresh(); field.focus(); });
      panel.querySelector('[data-thought-reset]')?.addEventListener('click', () => { put('first',''); put('last',''); refresh(); field.focus(); });
      window.addEventListener('pageshow', refresh);
      refresh(); panel.hidden = false;
    });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})();
