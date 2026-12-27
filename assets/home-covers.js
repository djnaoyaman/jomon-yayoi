/* Move the question, both reading links and the two editions together. */
(() => {
  'use strict';
  const hero = document.getElementById('hero');
  if (!hero) return;
  const dialog = hero.querySelector('#portrait');
  const opener = hero.querySelector('#enlarge');
  const announce = hero.querySelector('#cover-update');
  const wide = [...hero.querySelectorAll('#home-cover-slides img')];
  const tall = [...hero.querySelectorAll('.upright img')];
  const stories = [...hero.querySelectorAll('.story')];
  const counters = hero.querySelectorAll('.cover-status');
  const count = stories.length;
  if (!count || wide.length !== count || tall.length !== count) return;
  let current = 0;

  function show(index) {
    const next = (index + count) % count;
    if (current === next) return;
    const focused = stories[current].contains(document.activeElement)
      ? document.activeElement.classList.contains('primary') ? '.primary' : '.related'
      : null;
    for (const list of [wide, tall, stories]) {
      list[current].hidden = true;
      list[next].hidden = false;
    }
    current = next;
    const story = stories[current];
    const number = '表紙 ' + (current + 1) + ' / ' + count;
    for (const counter of counters) {
      counter.querySelector('b').textContent = number;
      counter.querySelector('span').textContent = story.dataset.name;
    }
    opener.href = tall[current].src;
    if (focused) story.querySelector(focused).focus({preventScroll:true});
    if (!dialog.open) announce.textContent = number + '　' + story.dataset.name + '。' + story.querySelector('h2').textContent;
  }
  for (const control of hero.querySelectorAll('[data-turn]')) {
    control.addEventListener('click', () => show(current + Number(control.dataset.turn)));
  }
  hero.querySelector('.turns').hidden = false;
  hero.addEventListener('keydown', event => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    show(current + (event.key === 'ArrowRight' ? 1 : -1));
  });
  for (const art of hero.querySelectorAll('#home-cover-slides, .upright')) {
    let start;
    art.addEventListener('touchstart', e => {
      start = e.touches.length === 1 && (window.visualViewport?.scale || 1) <= 1 ? e.touches[0] : null;
    }, {passive:true});
    art.addEventListener('touchcancel', () => { start = null; }, {passive:true});
    art.addEventListener('touchend', e => {
      if (!start) return;
      const dx = e.changedTouches[0].clientX - start.clientX;
      const dy = e.changedTouches[0].clientY - start.clientY;
      start = null;
      if (Math.abs(dx) > Math.max(42, Math.abs(dy) * 1.5)) show(current + (dx < 0 ? 1 : -1));
    }, {passive:true});
  }
  if (typeof dialog.showModal === 'function') {
    let openedAt = 0;
    opener.setAttribute('aria-haspopup','dialog');
    opener.addEventListener('click', e => {
      if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      openedAt = current;
      dialog.showModal();
    });
    dialog.addEventListener('click', e => {
      if (e.target === dialog) dialog.close();
    });
    dialog.addEventListener('close', () => {
      show(openedAt);
      opener.focus({preventScroll:true});
    });
  }
})();

/* Use only the readers' existing bookmarks. Keep feature order, never infer recency. */
(() => {
  'use strict';
  const panel = document.querySelector('aside#resume');
  if (!panel) return;
  const keys = ['mina.yamatai.v2.current', 'mina.transition.v1.bookmark', 'mina.thought.chapter.v1'];

  // The first series was reordered without renaming its files.
  const firstFiles = [1, 6, 2, 3, 4, 9, 7, 8, 10, 5, 11, 14, 12, 13, 18, 19, 16, 17, 15, 20];
  const titles = [
    ['消えた女王の都', '卑弥呼と魏の皇帝', '『魏志倭人伝』を書いた人', '邪馬台国か、邪馬壹国か',
     '帯方郡から倭国へ', '対馬と壱岐を渡る', '一万二千余里の謎', '水行十日、陸行一月',
     '邪馬台国九州説', '壱岐・原の辻遺跡と古代の市場', '伊都国と奴国の時代', '吉野ヶ里遺跡',
     '邪馬台国畿内説', '纒向遺跡と巨大な建物', '箸墓古墳と卑弥呼の墓', '卑弥呼の使者はいつ海を渡ったか',
     '卑弥呼に贈られた百枚の鏡', '鉄器がたどった道', '邪馬台国は移動したのか', '邪馬台国はどこにあったのか？'],
    ['縄文時代と弥生時代の決定的な違い。', '年代をどう決めるか', '気候と環境', '狩猟・漁労・採集',
     '植物利用と栽培', '水田稲作の伝来', '食べ物と栄養', '住居と集落', '道具と生産技術', '保存と備蓄',
     '季節と労働時間', '土地と水の管理', '所有と分配', '交易と海の道', '人々の移動と遺伝的研究', '家族と共同体',
     '社会階層と権力', '争いと防御の証拠', '墓制と信仰の変化', '世界の農耕化と日本列島'],
    ['私たちは、縄文に何を見ているのか。', '資料から心を読むということ', '自然と資源の利用', '季節と時間',
     '命と死', '墓と埋葬', '環状列石と祭祀', '土偶をめぐる諸説', '縄文土器の造形', '装飾と身体',
     '共同体と相互扶助', '交換と分配', '食と保存の知恵', '縄文と民俗学', '縄文文化と後世の文化——連続性の検証',
     '岡本太郎と縄文土器論', '民藝・現代美術と縄文の受容', '『ユリイカ』縄文特集を読む', '環境思想・持続可能性との対話',
     '変わったものは戻せない——未来への問い']
  ];

  function read(key, i) {
    try {
      const raw = (i === 2 ? sessionStorage : localStorage).getItem(key);
      const n = i === 1 ? JSON.parse(raw)?.step : Number(raw);
      if (Number.isInteger(n) && n >= 1 && n <= titles[i].length) return n;
    } catch (_) { /* A blocked or invalid record does not hide the others. */ }
    return 0;
  }

  function link(i, n, only) {
    const a = document.createElement('a');
    const file = String(i === 0 ? firstFiles[n - 1] : n).padStart(2, '0');
    a.href = n === 1 && i > 0 ? (i === 1 ? 'features/transition.html' : 'features/thought.html')
                              : `chapters/0${i + 1}-${file}.html`;
    const number = document.createElement('span');
    number.textContent = `第${'一二三'[i]}特集　第${n}章`;
    const title = document.createElement('b');
    title.textContent = titles[i][n - 1];
    const action = document.createElement('span');
    if (only) {
      const label = document.createElement('span');
      label.textContent = '前に開いた章へ ';
      action.append(label);
    }
    const arrow = document.createElement('span');
    arrow.setAttribute('aria-hidden', 'true');
    arrow.textContent = '→';
    action.append(arrow);
    a.append(number, title, action);
    if (i !== 2) a.addEventListener('click', event => {
      // Let the two long-form readers restore only a matching, explicitly saved place.
      if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      try {
        const restore = JSON.parse(localStorage.getItem(i === 0 ? 'mina.yamatai.v2.place' : keys[1]));
        if (restore?.step !== n || !Number.isFinite(restore.y)) return;
        const key = i === 0 ? 'mina.yamatai.v2.navigate' : 'mina.transition.v1.intent';
        sessionStorage.setItem(key, JSON.stringify({to:a.href, time:Date.now(), restore}));
      } catch (_) { /* An ordinary link works without browser storage. */ }
    });
    return a;
  }

  let previous = '';
  function display() {
    const steps = keys.map(read);
    if (previous === steps.join()) return;
    previous = steps.join();
    const count = steps.filter(Boolean).length;
    let container = panel;
    const open = panel.querySelector('details')?.open;
    panel.replaceChildren();
    panel.hidden = !count;
    if (count > 1) {
      const summary = document.createElement('summary');
      summary.textContent = `前に開いた章　${count}件`;
      container = document.createElement('details');
      container.open = !!open;
      container.append(summary);
      panel.append(container);
    }
    steps.forEach((n, i) => { if (n) container.append(link(i, n, count === 1)); });
  }
  display();
  window.addEventListener('pageshow', display);
  window.addEventListener('storage', event => {
    if (event.key === null || keys.includes(event.key)) display();
  });
})();
