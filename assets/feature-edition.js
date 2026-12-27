/* Reuse the first two readers' chapter numbers. Keep the third one in
   this tab, alongside its existing private notes. No text is read here. */
(() => {
  'use strict';
  const first = [1, 6, 2, 3, 4, 9, 7, 8, 10, 5, 11, 14, 12, 13, 18, 19, 16, 17, 15, 20];
  const key = 'mina.thought.chapter.v1';
  // Some earlier chapters keep their shorter article IDs for existing links.
  const here = document.querySelector('article[id^="page-chapters-03-"], article[id^="page-03-"]');
  const trail = document.getElementById(location.hash.slice(1))?.classList.contains('folio-via') || location.hash==='#trail-next';
  if (trail) {
    const route=document.getElementById('trail-next');
    if (route) route.open=true;
  }
  function chapter(i) {
    try {
      if (i===1) return Number(localStorage.getItem('mina.yamatai.v2.current'));
      if (i===2) return JSON.parse(localStorage.getItem('mina.transition.v1.bookmark'))?.step;
      return Number(sessionStorage.getItem(key));
    } catch (_) { return 0; }
  }
  function show() {
    if (here && !trail) {
      try { sessionStorage.setItem(key, Number(here.id.slice(-2))); } catch (_) {}
    }
    for (const a of document.querySelectorAll('a[data-last]')) {
      const i=Number(a.dataset.last), n=chapter(i);
      if (!Number.isInteger(n) || n<1 || n>20 || (i>1 && n===1)) { a.hidden=true; continue; }
      const file = String(i===1 ? first[n-1] : n).padStart(2,'0');
      a.href='/jomon-yayoi/chapters/0'+i+'-'+file+'.html';
      a.textContent='前に開いた第'+n+'章へ';
      a.hidden=false;
    }
  }
  show();
  addEventListener('pageshow',show);
  if (!here) addEventListener('storage',show);
})();
