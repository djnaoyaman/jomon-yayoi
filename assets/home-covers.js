(() => {
  const root = document.querySelector('.cover-stage');
  if (!root) return;
  const viewport = root.querySelector('.cover-slides');
  const slides = Array.from(viewport.querySelectorAll('.cover-slide'));
  const controls = root.querySelector('.cover-controls');
  const number = root.querySelector('.cover-number');
  const name = root.querySelector('.cover-name');
  const dots = Array.from(root.querySelectorAll('[data-cover-index]'));
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  let index = 0;
  let settle;
  function update(next) {
    if (index === next && viewport.dataset.coverIndex === String(next)) return;
    index = next;
    viewport.dataset.coverIndex = String(next);
    number.textContent = String(next + 1).padStart(2, '0') + ' / ' + String(slides.length).padStart(2, '0');
    name.textContent = slides[next].dataset.name;
    dots.forEach((dot, i) => i === next ? dot.setAttribute('aria-current', 'true') : dot.removeAttribute('aria-current'));
  }
  function navigate(target, smooth = true) {
    const next = (target + slides.length) % slides.length;
    const near = Math.abs(next - index) < 2;
    update(next);
    viewport.scrollTo({left: slides[next].offsetLeft, behavior: smooth && near && !reduced.matches ? 'smooth' : 'auto'});
  }
  viewport.addEventListener('scroll', () => {
    clearTimeout(settle);
    settle = setTimeout(() => {
      const n = Math.round(viewport.scrollLeft / Math.max(1, slides[0].offsetWidth));
      update(Math.min(slides.length - 1, Math.max(0, n)));
    }, 125);
  }, {passive: true});
  controls.addEventListener('click', (ev) => {
    const btn = ev.target.closest('button');
    if (!btn) return;
    if (btn.hasAttribute('data-cover-dir')) navigate(index + Number(btn.dataset.coverDir));
    else if (btn.hasAttribute('data-cover-index')) navigate(Number(btn.dataset.coverIndex));
  });
  viewport.addEventListener('keydown', (ev) => {
    if (ev.altKey || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
    const destinations = {ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: slides.length - 1};
    if (!Object.hasOwn(destinations, ev.key)) return;
    ev.preventDefault();
    navigate(destinations[ev.key]);
  });
  let width = viewport.clientWidth;
  if ('ResizeObserver' in window) {
    new ResizeObserver(() => {
      if (width === viewport.clientWidth) return;
      width = viewport.clientWidth;
      navigate(index, false);
    }).observe(viewport);
  }
  update(0);
  viewport.dataset.enhanced = '';
  controls.hidden = false;
})();
