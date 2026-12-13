(() => {
  const root = document.querySelector('[data-ya-routes]');
  if (!root) return;
  const group = root.querySelector('.ya-route-choices');
  const buttons = [...group.querySelectorAll('button[data-ya-show]')];
  const panels = [...root.querySelectorAll('.ya-route-panel')];
  const status = root.querySelector('.ya-route-announcer');
  function select(button, announce) {
    const id = button.dataset.yaShow;
    if (!panels.some(p => p.id === id)) return;
    for (const b of buttons) b.setAttribute('aria-pressed', String(b === button));
    for (const p of panels) p.hidden = p.id !== id;
    if (announce) status.textContent = button.innerText + 'の図と解説を表示しました。';
  }
  for (const b of buttons) b.addEventListener('click', () => select(b, true));
  select(buttons[0], false);
  group.hidden = false;
  root.dataset.ready = '';
})();
