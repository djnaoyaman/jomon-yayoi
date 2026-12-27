/* Large print viewer for the existing plates. All captions, sources and
   navigation are part of the static article. Nothing is persisted here. */
(() => {
  'use strict';
  if (!('HTMLDialogElement' in window) || !HTMLDialogElement.prototype.showModal) return;
  const lens = document.createElement('dialog');
  lens.className = 'plate-lens';
  lens.setAttribute('aria-labelledby', 'plate-label');
  lens.innerHTML = '<form method="dialog"><button type="button" aria-pressed="false">さらに拡大</button><button type="submit" autofocus>閉じる ×</button></form><div class="plate-window" tabindex="0" role="region" aria-label="拡大図。拡大中はスクロールできます"><img alt=""></div><div class="plate-label" id="plate-label"></div>';
  const frame = lens.querySelector('.plate-window');
  const picture = frame.querySelector('img');
  const toggle = lens.querySelector('button');
  const label = lens.querySelector('.plate-label');
  document.body.append(lens);
  function zoom(on) {
    frame.classList.toggle('zoom', on);
    toggle.setAttribute('aria-pressed', String(on));
    toggle.textContent = on ? '全体を表示' : 'さらに拡大';
    requestAnimationFrame(() => {
      if (!lens.open || on !== frame.classList.contains('zoom')) return;
      frame.scrollLeft = (frame.scrollWidth - frame.clientWidth) / 2;
      frame.scrollTop = (frame.scrollHeight - frame.clientHeight) / 2;
    });
  }
  toggle.addEventListener('click', () => zoom(!frame.classList.contains('zoom')));
  lens.addEventListener('click', event => {
    if (event.target !== lens) return;
    const r = lens.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) lens.close();
  });
  lens.addEventListener('close', () => { picture.removeAttribute('src'); label.textContent = ''; });
  document.querySelectorAll('.thought-edition figure img').forEach(img => {
    const open = () => {
      picture.src = img.src;
      picture.alt = img.alt;
      label.textContent = img.alt;
      lens.showModal();
      zoom(false);
    };
    const link = img.closest('a');
    if (link) {
      if (link.href === img.src) link.addEventListener('click', e => {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        open();
      });
      return;
    }
    const button = document.createElement('button');
    button.className = 'plate-open';
    button.type = 'button';
    button.setAttribute('aria-haspopup', 'dialog');
    button.setAttribute('aria-label', '拡大して見る　' + img.alt);
    const el = img.closest('picture') || img;
    el.replaceWith(button);
    button.append(el);
    button.addEventListener('click', open);
  });
})();
