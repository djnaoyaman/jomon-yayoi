/* MINA Official • 2026-12-28. One explicitly opted-in stream, no automatic page views. */
(() => {
  'use strict';
  const host = 'https://djnaoyaman.github.io';
  const measurement = 'G-H8FLV1B8H1';
  const container = 'GTM-5C8NB8QH';
  const site = 'jomon_yayoi', category = 'history';
  // The generated marker is only present on indexable, sitemap-listed pages.
  const normalize = p => p.replace(/\/index\.html$/, '/');
  const prefix = '/jomon-yayoi/';
  const source = document.currentScript;
  const marker = source?.getAttribute('data-mina-page');
  const canonical = document.querySelector('link[rel="canonical"]')?.getAttribute('href');
  const path = marker || '';
  if (location.origin !== host || !/^\/jomon-yayoi\/(?:|(?:[a-z0-9-]+\/)?[A-Za-z0-9-]+\.html)$/.test(path) ||
      normalize(location.pathname) !== normalize(path) || canonical !== host+path ||
      source?.getAttribute('data-gtm-container-id') !== container ||
      ['404.html','about/use.html','library.html','search-v06.html'].includes(path.slice(prefix.length)) ||
      document.querySelector('meta[name="robots"]')?.getAttribute('content')?.toLowerCase().includes('noindex') ||
      window.top !== window.self || window.__minaOfficial || !document.body ||
      window.gtag || window.google_tag_manager || window.dataLayer !== undefined ||
      document.querySelector('script[src*="googletagmanager.com/"]')) return;
  const panel = document.createElement('section');
  panel.className = 'mina-analytics-consent';
  panel.setAttribute('aria-label','アクセス解析の設定');
  document.body.append(panel);
  window.__minaOfficial = true;
  const consent = 'mina:consent:' + site + ':v1';
  const disable = 'ga-disable-' + measurement;
  const internal = ['mina:production','mina:opt-out','mina_internal','mina_analytics_disabled',
                    'mina.kpp.internal','kpp_internal','mina.kikizake.internal','buncho.analytics.qa'];
  const relative = path.slice(prefix.length);
  const item = relative.replace(/\.html$/,'').replace(/\//g,'_') || 'index';
  const group = !relative ? 'home' : relative.startsWith('features/') ? 'feature' : relative.endsWith('/index.html') || relative==='atlas.html' ? 'collection' : relative==='about/editor.html' ? 'editorial' : 'article';
  const page = Object.freeze({
    site_id: site, site_category: category, content_group: group, content_id: item,
    page_location: host + path, page_title: 'MINA | Jomon Yayoi | ' + item, page_referrer: ''
  });
  let started = false, stopped = false, failed = false;
  const on = value => value === '1' || value === 'true';
  function choice() {
    try {
      const query = new URLSearchParams(location.search);
      if (['q','s','search','query','keyword'].some(k=>query.has(k))) return 'blocked';
      if (query.get('mina_no_track') === '1' || query.get('mina_internal') === '1') {
        localStorage.setItem('mina:production','1');
        return 'blocked';
      }
      if (location.origin !== host || normalize(location.pathname) !== normalize(path) || navigator.webdriver || /CodexBrowser|HeadlessChrome/i.test(navigator.userAgent || '') ||
          navigator.globalPrivacyControl || navigator.doNotTrack === '1' || window.doNotTrack === '1' ||
          window.minaOptOut || window.__MINA_INTERNAL__  ||
          (window[disable] && !stopped) ||
          Object.keys(window).some(k => k.startsWith('ga-disable-') && k !== disable && window[k]) ||
          internal.some(k => on(localStorage.getItem(k)) || on(sessionStorage.getItem(k))) ||
          localStorage.getItem('analytics_consent') === 'denied' ||
          /(?:^|;\s*)(?:(?:mina_internal|mina_analytics_disabled|kpp_internal|mina:production|mina:opt-out)=(?:1|true)|analytics_consent=denied)(?:;|$)/.test(document.cookie) ||
          [...query.keys()].some(k => /^(?:(?:qa|debug|preview|test|analytics|release|mina_preview|mina_internal|mina_no_track)(?:$|[_-])|gtm_)/i.test(k)) ||
          query.get('via') === 'test' || /^#(?:preview|debug|qa|test|gtm_)/i.test(location.hash)) return 'blocked';
      return localStorage.getItem(consent) === 'granted' ? 'granted' : 'denied';
    } catch { return 'blocked'; }
  }
  function stop() {
    if (started) {
      window[disable] = true;
      stopped = true;
    }
  }
  function tag() { window.dataLayer.push(arguments); }
  function publish(name, fields) {
    if (stopped || failed || document.prerendering || choice() !== 'granted') {
      if (started && choice() !== 'granted') stop();
      return false;
    }
    tag('event', name, {...page, ...fields, send_to:measurement});
    return true;
  }
  function track(name,fields={}) {
    // Preserve successful native share and clipboard share measurement; no text or search queries.
    if (!started || !fields || typeof fields !== 'object') return false;
    const method = name === 'share' && fields.method === 'native' ? 'native' :
      name === 'copy_link' && fields.method === 'clipboard' ? 'clipboard' : null;
    return method!==null && publish('share',{method,content_type:'page'});
  }
  window.minaAnalytics = Object.freeze({track, get enabled(){return started && !stopped && !failed && !document.prerendering && choice()==='granted';}});
  function start() {
    if (started || stopped || failed || document.prerendering || choice() !== 'granted') return;
    started = true;
    window.dataLayer = window.dataLayer || [];
    tag('consent','default',{analytics_storage:'granted', ad_storage:'denied',
      ad_user_data:'denied', ad_personalization:'denied', personalization_storage:'denied'});
    tag('set',{...page, send_page_view:false, allow_google_signals:false,
      allow_ad_personalization_signals:false, ads_data_redaction:true, url_passthrough:false});
    window.dataLayer.push({'gtm.start':Date.now(),event:'gtm.js'});
    const tagScript = document.createElement('script');
    tagScript.async = true;
    tagScript.referrerPolicy = 'no-referrer';
    tagScript.src = 'https://www.googletagmanager.com/gtm.js?id=' + container;
    tagScript.onerror = () => { failed = true; stop(); refresh(); };
    document.head.appendChild(tagScript);
    publish('page_view', {});
  }
  function button(label) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'mina-choice';
    b.textContent = label;
    return b;
  }
  const toggle = button('アクセス解析の設定');
  const details = document.createElement('span');
  details.className = 'mina-details';
  details.hidden = true;
  details.id = 'mina-analytics-details';
  toggle.setAttribute('aria-controls',details.id);
  toggle.setAttribute('aria-expanded','false');
  const yes = button('許可する'), no = button('許可しない');
  details.append(' この教科書の閲覧と共有の成功回数を、サイト改善のためGoogle アナリティクスで集計します。検索語や入力は送信せず、広告には利用しません。許可するとCookieを使います。18歳未満の方は保護者の方が選択してください。いつでも変更できます。 ',yes,' ',no);
  panel.append(toggle,details);
  function refresh() {
    const state = choice();
    if (state !== 'granted') stop();
    else try { start(); } catch { failed = true; stop(); }
    yes.disabled = state === 'blocked';
    toggle.setAttribute('aria-pressed',String(state === 'granted' && !failed && !stopped));
    toggle.textContent = 'アクセス解析の設定　' + (failed ? '読込失敗' : state !== 'granted' ? 'オフ' :
      stopped ? '次の表示からオン' : 'オン');
  }
  toggle.addEventListener('click', () => {
    details.hidden = !details.hidden;
    toggle.setAttribute('aria-expanded',String(!details.hidden));
    refresh();
  });
  function choose(value) {
    try {
      if (value === 'denied' || choice() !== 'blocked') localStorage.setItem(consent,value);
    } catch { stop(); }
    details.hidden = true;
    toggle.setAttribute('aria-expanded','false');
    refresh();
    toggle.focus();
  }
  yes.addEventListener('click', () => choose('granted'));
  no.addEventListener('click', () => choose('denied'));
  ['pageshow','storage','popstate','hashchange'].forEach(e => window.addEventListener(e,refresh));
  ['visibilitychange','prerenderingchange'].forEach(e => document.addEventListener(e,refresh));
  refresh();
})();
