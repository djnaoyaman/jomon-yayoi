/* The existing table and SVG are the single source of site data. */
(function () {
  'use strict';

  function initAtlas() {
    const root = document.getElementById('page-atlas');
    if (!root || root.dataset.atlasReady === 'true') return;

    const prefecture = document.getElementById('page-atlas--pref');
    const count = document.getElementById('page-atlas--count');
    const map = document.getElementById('page-atlas--map');
    const status = document.getElementById('page-atlas--selected');
    const clear = document.getElementById('page-atlas--clear');
    if (!prefecture || !count || !map || !status || !clear) return;

    const pins = new Map(Array.from(map.querySelectorAll('.pin[data-id]'), function (pin) {
      return [pin.dataset.id, pin];
    }));
    const sites = Array.from(root.querySelectorAll('tbody tr[data-id]'), function (row) {
      const button = row.querySelector('.site-select');
      return {
        id: row.dataset.id,
        prefecture: row.dataset.pref,
        name: button ? button.textContent.trim() : '',
        row: row,
        button: button,
        pin: pins.get(row.dataset.id)
      };
    });
    if (!sites.length || sites.some(function (site) { return !site.button || !site.pin; })) return;
    root.dataset.atlasReady = 'true';

    let selectedId = null;
    const instruction = '一覧の遺跡を選択すると位置を強調します。';
    const ring = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    ring.setAttribute('r', '13');
    ring.setAttribute('fill', 'none');
    ring.setAttribute('stroke', '#111');
    ring.setAttribute('stroke-width', '2');
    ring.setAttribute('vector-effect', 'non-scaling-stroke');
    ring.setAttribute('pointer-events', 'none');
    ring.setAttribute('aria-hidden', 'true');
    ring.setAttribute('display', 'none');
    map.appendChild(ring);

    function updateSelection(message) {
      let selected = null;
      sites.forEach(function (site) {
        const active = site.id === selectedId && !site.row.hidden;
        site.row.classList.toggle('is-selected', active);
        site.button.setAttribute('aria-pressed', String(active));
        site.pin.setAttribute('r', active ? '8' : '5');
        site.pin.setAttribute('fill', active ? '#111' : '#d00091');
        site.pin.setAttribute('stroke', active ? '#ff49c6' : 'white');
        site.pin.setAttribute('stroke-width', active ? '2' : '1.4');
        if (active) selected = site;
      });

      if (selected) {
        // Nearby sites may overlap. Bring the selected marker forward without
        // changing either its coordinates or the positions of other sites.
        map.appendChild(selected.pin);
        ring.setAttribute('cx', selected.pin.getAttribute('cx'));
        ring.setAttribute('cy', selected.pin.getAttribute('cy'));
        ring.setAttribute('display', 'inline');
        map.appendChild(ring);
      } else {
        ring.setAttribute('display', 'none');
      }

      const visibleCount = sites.filter(function (site) { return !site.row.hidden; }).length;
      const selectedText = selected ? selected.name + '（' + selected.prefecture + '）の位置を強調しています。' : '';
      const nextStatus = message || selectedText || instruction;
      if (status.textContent !== nextStatus) status.textContent = nextStatus;
      map.setAttribute('aria-label', (prefecture.value || '北海道・北東北') + 'の遺跡' + visibleCount + '件の位置図。' + selectedText);
    }

    function filterSites() {
      let visibleCount = 0;
      let selectionHidden = false;
      sites.forEach(function (site) {
        const visible = !prefecture.value || site.prefecture === prefecture.value;
        site.row.hidden = !visible;
        site.pin.setAttribute('display', visible ? 'inline' : 'none');
        if (visible) visibleCount += 1;
        if (!visible && selectedId === site.id) selectionHidden = true;
      });
      count.textContent = (prefecture.value ? prefecture.value + ' ' : '') + visibleCount + '件 / 全' + sites.length + '件';
      if (selectionHidden) selectedId = null;
      updateSelection(selectionHidden ? '絞り込みにより選択を解除しました。' + instruction : '');
    }

    sites.forEach(function (site) {
      site.button.setAttribute('aria-controls', 'page-atlas--map page-atlas--selected');
      site.button.addEventListener('click', function () {
        if (site.row.hidden) return;
        selectedId = selectedId === site.id ? null : site.id;
        updateSelection(selectedId ? '' : '選択を解除しました。' + instruction);
      });
    });
    prefecture.addEventListener('change', filterSites);
    clear.addEventListener('click', function () {
      prefecture.value = '';
      selectedId = null;
      filterSites();
      updateSelection('絞り込みと選択を解除しました。' + instruction);
    });
    filterSites();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAtlas, { once: true });
  } else {
    initAtlas();
  }
})();
