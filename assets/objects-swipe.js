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
  const wrap = (i, n) => ((i % n) + n) % n;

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
    let ix = paths.indexOf(history.state?.[flag]), pointer, busy = false, inhibitClick = false;
    let position = 0, frame = 0, drawn = null, coasting = false;
    const previewCache = new Map();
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
    const previewUrl = (path) => {
      const p = photos.get(path);
      return new URL(p.variants.find(v => v.width >= 480)?.src || p.variants[0]?.src || p.img.src, root).href;
    };
    const preview = (img, path) => {
      const src = previewUrl(path);
      img.removeAttribute('srcset');
      if (img.src !== src) img.src = src;
      img.alt = photos.get(path).img.alt;
    };
    const warm = (step, dir) => {
      for (let k=1;k<=5;k++) {
        const url=previewUrl(paths[wrap(ix+step+k*dir,paths.length)]);
        if (!previewCache.has(url)) {
          const preload=new Image();preload.decoding='async';preload.src=url;previewCache.set(url,preload);
        }
      }
      while (previewCache.size>20) previewCache.delete(previewCache.keys().next().value);
    };
    // Shift the strip through a repeating catalog. Only the center and two adjacent
    // images are painted, regardless of how many records the flick passes.
    const paint = (p, dir) => {
      position=p;
      const center=Math.round(p);
      if (center!==drawn) {
        if (center===0) fillImage(current,paths[ix],false);
        else preview(current,paths[wrap(ix+center,paths.length)]);
        for(const side of [-1,1]) {
          preview(pane.get(side).firstElementChild,paths[wrap(ix+center+side,paths.length)]);
        }
        number.textContent=String(wrap(ix+center,paths.length)+1).padStart(2,'0')+' / '+paths.length;
        name.textContent=choices.get(paths[wrap(ix+center,paths.length)]).title;
        drawn=center;
        warm(center,dir);
      }
      shift((center-p)*area.clientWidth,0);
    };
    const reset = () => {
      cancelAnimationFrame(frame);
      busy=false;pointer=undefined;inhibitClick=false;position=0;drawn=null;coasting=false;
      area.classList.remove('is-dragging');shift(0,0);
    };
    const openAt = (steps) => {
      const path=paths[wrap(ix+steps,paths.length)];
      history.replaceState({ ...(history.state || {}), [flag]:path }, '');
      location.assign(choices.get(path).href);
    };
    const settle = (target, navigate) => {
      cancelAnimationFrame(frame);coasting=false;
      const from=position, t0=performance.now();
      const ms=r.matches?0:185;
      const draw=(t)=>{
        const f=ms?Math.max(0,Math.min(1,(t-t0)/ms)):1;
        paint(from+(target-from)*(1-Math.pow(1-f,3)), target<from?-1:1);
        if(f<1) {frame=requestAnimationFrame(draw);return;}
        if(navigate) openAt(target);
        else {
          reset();
          apply(ix);
          // Suppress the click synthesized by a short horizontal drag.
          inhibitClick=true;
        }
      };
      frame=requestAnimationFrame(draw);
    };
    const go = (dir) => {
      if(busy) return;
      busy=true;inhibitClick=true;area.classList.remove('is-dragging');
      settle(dir,true);
    };
    const coast = (dir, pxPerMs) => {
      busy=true;inhibitClick=true;coasting=true;area.classList.remove('is-dragging');
      const minSpeed=.12/1000;
      // Approximately 1% speed loss per 60 Hz frame. Continuous-time form
      // keeps the feel stable at 60/120 Hz and under occasional dropped frames.
      const decay=-Math.log(.99)/(1000/60);
      let v=dir*Math.min(3.25,pxPerMs*1.28)/Math.max(1,area.clientWidth);
      const started=performance.now();
      let last=started;
      const step=(t)=>{
        const dt=Math.max(0,Math.min(48,t-last));last=t;
        const retained=Math.exp(-decay*dt);
        paint(position+v*(1-retained)/decay,dir);
        v*=retained;
        if(Math.abs(v)<minSpeed || t-started>=6900) {
          const atLeast=dir>0?Math.max(1,Math.round(position)):Math.min(-1,Math.round(position));
          settle(atLeast,true);return;
        }
        frame=requestAnimationFrame(step);
      };
      frame=requestAnimationFrame(step);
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
    hint.textContent = '左右にスワイプ。強く弾くと何枚も回り、止まった出土品を開きます。';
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
      if (!e.isPrimary || e.button!==0 || pointer) return;
      if (busy) {
        if (coasting) {
          e.preventDefault();
          settle(Math.round(position),true);
        }
        return;
      }
      inhibitClick=false;
      pointer={id:e.pointerId,x:e.clientX,y:e.clientY,drag:false,samples:[[performance.now(),e.clientX]]};
      warm(0,1);warm(0,-1);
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
      const now=performance.now(),samples=pointer.samples;
      samples.push([now,e.clientX]);
      while(samples.length>2&&now-samples[0][0]>125) samples.shift();
      if(!r.matches) paint(Math.max(-1,Math.min(1,-x/area.clientWidth)),x<0?1:-1);
    });
    const back = () => {
      const wasDrag=pointer?.drag || position!==0;
      pointer=undefined;area.classList.remove('is-dragging');
      if(wasDrag){busy=true;settle(0,false);}else shift(0,0);
    };
    area.addEventListener('pointerleave', e => { if(pointer?.id===e.pointerId && !pointer.drag) back(); });
    area.addEventListener('pointerup', e => {
      if(!pointer || pointer.id!==e.pointerId) return;
      const {x,y,drag,samples}=pointer, amount=e.clientX-x, now=performance.now();
      const recent=samples.find(a=>now-a[0]<=125);
      const speed=recent?(e.clientX-recent[1])/Math.max(16,now-recent[0]):0;
      const distance=Math.abs(amount), dir=amount<0?1:-1;
      if(drag&&distance>Math.abs(e.clientY-y)*1.25&&
        (distance>=Math.max(42,area.clientWidth*.15)||(distance>=25&&speed*Math.sign(amount)>.55))){
        pointer=undefined;
        if(!r.matches&&speed*Math.sign(amount)>.55) coast(dir,Math.abs(speed));
        else go(dir);
        return;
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
