(() => {
  'use strict';
  const list = document.querySelector('#chapter-articles');
  const fig = document.querySelector('.header-image-collection .header-illustration');
  const area = fig?.querySelector('.header-image-media');
  const current = area?.querySelector('img.header-image-main');
  const initial = area?.querySelector('.object-swipe-initial');
  const flag = 'minaObjectSwipe';
  if (!list || !area || !initial || !current || !window.PointerEvent) return;

  const root = new URL('../', location.href);
  const filename = /^objects\/object-\d{3}\.html$/;
  const webp = /^assets\/headers\/[a-z0-9_-]+\.webp$/i;
  const choices = new Map();
  for (const a of list.querySelectorAll('a[href]')) {
    const url = new URL(a.href);
    const path = url.pathname.slice(root.pathname.length);
    if (url.origin === root.origin && url.pathname.startsWith(root.pathname) && filename.test(path)) {
      choices.set(path, { href: url.href, title: a.textContent.trim() });
    }
  }

  const tag = (name, className) => {
    const el = document.createElement(name);
    el.className = className;
    return el;
  };
  const button = (label, symbol) => {
    const b = tag('button', 'object-swipe-button');
    b.type = 'button';
    b.setAttribute('aria-label', label);
    b.textContent = symbol;
    return b;
  };
  const r = matchMedia('(prefers-reduced-motion: reduce)');
  const wrap = (i, n) => (i + n) % n;

  async function start() {
    const url = new URL('data/header-images.json', root);
    const response = await fetch(url, { credentials:'same-origin' });
    if (!response.ok) return;
    const data = await response.json();
    const photos = new Map();
    for (const img of data.entries || []) {
      if (img.status !== 'ready' || !choices.has(img.page) || !webp.test(img.src) ||
          !img.alt || !Number.isInteger(img.width) || !Number.isInteger(img.height)) continue;
      const variants = (img.variants || []).filter(x => webp.test(x.src) && Number.isInteger(x.width) && x.width > 0);
      photos.set(img.page, { img, variants });
    }
    const paths = [...choices.keys()].sort().filter(path => photos.has(path));
    if (paths.length !== choices.size || paths.length < 3) return;
    const row = tag('div','object-swipe-row'), meta = tag('div','object-swipe-meta');
    const status = tag('span','object-swipe-status'), number = tag('span','object-swipe-number');
    const name = tag('span','object-swipe-title'), actions = tag('span','object-swipe-buttons');
    const hint = tag('p','object-swipe-hint');
    const prev = button('前の出土品を開く','‹'), next = button('次の出土品を開く','›');
    const pane = new Map();
    const cap = fig.querySelector('.header-image-caption');
    const refs = fig.querySelector('.header-image-sources ul');
    const size = current.getAttribute('sizes') || '383px';
    const initialAlt = current.alt;
    const fallbackRefs = refs?.cloneNode(true);
    const fallbackCap = cap?.textContent || '';
    let ix = paths.indexOf(history.state?.[flag]), dx = 0, pointer, busy = false, inhibitClick = false;
    if (ix < 0) ix = 0;

    const fillImage = (el, path, fallback = false) => {
      const entry = photos.get(path), img = entry.img;
      if (fallback && path.endsWith('-001.html')) return;
      const src = new URL(img.src, root).href;
      el.width = img.width; el.height = img.height;
      el.alt = fallback && path.endsWith('-001.html') ? initialAlt : img.alt;
      el.sizes = size;
      if (entry.variants.length) el.srcset = entry.variants.map(v => new URL(v.src, root).href+' '+v.width+'w').join(', ');
      else el.removeAttribute('srcset');
      el.src = src;
    };
    const apply = (index) => {
      ix = index;
      const path = paths[ix], item = choices.get(path);
      fillImage(current, path, current.dataset.original === 'yes');
      current.dataset.original = path.endsWith('-001.html') ? 'yes' : 'no';
      initial.href = item.href;
      initial.setAttribute('aria-label', item.title+'を読む');
      number.textContent = String(ix+1).padStart(2,'0')+' / '+paths.length;
      name.textContent = item.title;
      if(cap && path.endsWith('-001.html')) cap.textContent = fallbackCap;
      if (refs && fallbackRefs && path.endsWith('-001.html')) refs.replaceChildren(...[...fallbackRefs.children].map(e => e.cloneNode(true)));
      if(cap && !path.endsWith('-001.html')) cap.textContent = photos.get(path).img.caption || '';
      if(refs && !path.endsWith('-001.html')) {
        refs.replaceChildren();
        for (const s of photos.get(path).img.sources || []) {
          try {
            const u = new URL(s.url);
            if (u.protocol !== 'https:' && u.protocol !== 'http:') continue;
            const li = document.createElement('li'), a = document.createElement('a');
            a.href = u.href; a.textContent = s.label; li.append(a); refs.append(li);
          } catch (_) {}
        }
      }
      for(const dir of [-1,1]) fillImage(pane.get(dir).firstElementChild, paths[wrap(ix+dir,paths.length)]);
    };
    const shift = (px, ms) => {
      area.style.setProperty('--object-swipe-time', ms+'ms');
      area.style.setProperty('--object-swipe-shift', px+'px');
    };
    const reset = () => {
      busy = false; dx = 0; pointer = undefined; inhibitClick = false;
      area.classList.remove('is-dragging');shift(0,0);
    };
    const go = (dir) => {
      if (busy) return;
      const i = wrap(ix+dir, paths.length), path = paths[i], prevUrl = location.href;
      busy = true; inhibitClick = true; area.classList.remove('is-dragging');
      const ms = r.matches ? 0 : 235;
      let done = false;
      const finish = () => {
        if (done || location.href !== prevUrl) return;
        done = true;
        initial.removeEventListener('transitionend', end);
        history.replaceState({ ...(history.state || {}), [flag]: path }, '');
        location.assign(choices.get(path).href);
      };
      const end = (ev) => { if (ev.target === initial && ev.propertyName === 'transform') finish(); };
      if (ms) {
        initial.addEventListener('transitionend', end);
        shift(-dir*area.clientWidth, ms);
      }
      setTimeout(finish, ms ? ms+55 : 0);
    };

    area.classList.add('object-swipe-window');
    initial.classList.add('object-swipe-panel');
    current.dataset.original = 'yes';
    for(const dir of [-1,1]) {
      const el = tag('div','object-swipe-panel '+(dir < 0 ? 'is-prev':'is-next'));
      el.setAttribute('aria-hidden','true');
      const img = new Image(); img.decoding = 'async'; el.append(img);
      area.append(el); pane.set(dir,el);
    }
    status.append(number,name);
    actions.append(prev,next);row.append(status,actions);
    hint.textContent = '左右にスワイプすると、次の出土品を開きます。';
    meta.append(row,hint); fig.insertBefore(meta,fig.querySelector('figcaption'));
    apply(ix); reset();
    prev.onclick = () => go(-1);next.onclick = () => go(1);
    area.addEventListener('keydown', e => {
      if (e.altKey || e.ctrlKey || e.metaKey || !['ArrowLeft','ArrowRight'].includes(e.key)) return;
      e.preventDefault();go(e.key === 'ArrowLeft' ? -1 : 1);
    });
    area.addEventListener('dragstart', e => e.preventDefault());
    area.addEventListener('click', e => {
      if (inhibitClick && e.detail > 0) { e.preventDefault();if(!busy) inhibitClick=false; }
    }, true);
    area.addEventListener('pointerdown', e => {
      if (busy || pointer || !e.isPrimary || e.button !== 0) return;
      inhibitClick = false;
      pointer = { id:e.pointerId, x:e.clientX, y:e.clientY, t:performance.now(), drag:false };
    });
    area.addEventListener('pointermove', e => {
      if (!pointer || pointer.id !== e.pointerId || busy) return;
      const x = e.clientX-pointer.x, y=e.clientY-pointer.y;
      if(!pointer.drag){
        if(Math.abs(y)>12 && Math.abs(y)>Math.abs(x)) { pointer=undefined; return; }
        if(Math.abs(x)<10 || Math.abs(x)<Math.abs(y)*1.3) return;
        pointer.drag = true; inhibitClick = true;
        area.setPointerCapture(e.pointerId);area.classList.add('is-dragging');
      }
      dx=Math.max(-area.clientWidth,Math.min(area.clientWidth,x));
      if(!r.matches) shift(dx,0);
    });
    const back = () => { pointer=undefined;area.classList.remove('is-dragging');shift(0,r.matches?0:125); };
    area.addEventListener('pointerleave', e => { if(pointer?.id===e.pointerId && !pointer.drag) back(); });
    area.addEventListener('pointerup', e => {
      if(!pointer || pointer.id !== e.pointerId) return;
      const { x, y, t, drag }=pointer, amount=e.clientX-x;
      pointer=undefined;
      const distance=Math.abs(amount), dt=Math.max(1,performance.now()-t);
      if(drag && distance>Math.abs(e.clientY-y)*1.25 &&
         (distance>=Math.max(42,area.clientWidth*.15) || (distance>=25 && distance/dt>.55))) {
        go(amount < 0 ? 1 : -1); return;
      }
      back();
    });
    area.addEventListener('pointercancel',e=>{ if(pointer?.id===e.pointerId && !busy) back(); });
    area.addEventListener('lostpointercapture',e=>{ if(e.target===area && pointer?.id===e.pointerId && !busy) back(); });
    addEventListener('pageshow', e => {
      if(!e.persisted) return;
      const index=paths.indexOf(history.state?.[flag]);reset();if(index>=0) apply(index);
    });
  }
  start().catch(() => {});
})();
