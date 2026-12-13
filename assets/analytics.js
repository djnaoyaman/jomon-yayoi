/* One site-wide tracking bootstrap: GTM or direct GA4, never both. */
(() => {
  'use strict';
  if (window.minaAnalytics) return;

  const script = document.currentScript;
  const measurementId = script ? script.getAttribute('data-measurement-id') : null;
  const containerId = script ? script.getAttribute('data-gtm-container-id') : null;
  const origin = 'https://djnaoyaman.github.io';
  const path = '/jomon-yayoi/';
  let enabled = false;
  let pageLocation = '';

  function track(name, parameters = {}) {
    if (!enabled || !parameters || typeof parameters !== 'object') return false;
    let values;
    if (name === 'share' && parameters.method === 'native') {
      values = { method: 'native', location: 'page_tools', content_type: 'page' };
    } else if (name === 'copy_link' && parameters.method === 'clipboard') {
      values = { method: 'clipboard', location: 'page_tools' };
    } else if (name === 'site_search' && ['home', 'library'].includes(parameters.location)
               && Number.isInteger(parameters.result_count) && parameters.result_count >= 0
               && parameters.result_count <= 10000) {
      values = { location: parameters.location, result_count: parameters.result_count };
    } else {
      return false;
    }
    // Keep routing and URL selection internal. Never forward arbitrary input text.
    if (containerId) window.dataLayer.push({ event: name, ...values });
    else window.gtag('event', name, { ...values, send_to: measurementId, page_location: pageLocation });
    return true;
  }

  window.minaAnalytics = Object.freeze({ track, get enabled() { return enabled; } });
  if (location.origin !== origin || !location.pathname.startsWith(path)) return;
  if (containerId) {
    if (measurementId || !/^GTM-[A-Z0-9]{6,10}$/.test(containerId)) return;
    if (document.querySelector('script[src*="googletagmanager.com/gtm.js"], script[src*="googletagmanager.com/gtag/js"]')) return;
    if (window.dataLayer !== undefined && !Array.isArray(window.dataLayer)) return;
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });
    const loader = document.createElement('script');
    loader.async = true;
    loader.src = `https://www.googletagmanager.com/gtm.js?id=${encodeURIComponent(containerId)}`;
    loader.onerror = () => { enabled = false; };
    enabled = true;
    document.head.append(loader);
    return;
  }

  if (!/^G-[A-Z0-9]{10}$/.test(measurementId || '')
      || ['G-XXXXXXXXXX', 'G-0000000000', 'G-YYYYYYYYYY'].includes(measurementId)
      || location.origin !== origin || !location.pathname.startsWith(path)) return;
  // Refuse to layer this integration over a separately installed Google tag.
  if (window.gtag || window.dataLayer
      || document.querySelector('script[src*="googletagmanager.com/gtag/js"], script[src*="googletagmanager.com/gtm.js"]')) return;

  const canonical = document.querySelector('link[rel="canonical"]');
  if (!canonical) return;
  try {
    const url = new URL(canonical.href);
    if (url.origin !== origin || !url.pathname.startsWith(path)) return;
    url.search = '';
    url.hash = '';
    pageLocation = url.href;
  } catch (_) {
    return;
  }

  let referrer = '';
  try {
    const url = new URL(document.referrer);
    if (['https:', 'http:'].includes(url.protocol)) referrer = `${url.origin}/`;
  } catch (_) {
    // Direct visits have no referrer. Do not send a query or fragment from it.
  }

  window.dataLayer = [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag('js', new Date());
  window.gtag('config', measurementId, {
    send_page_view: false,
    allow_google_signals: false,
    allow_ad_personalization_signals: false,
    cookie_path: path,
    cookie_prefix: 'mina_jomon_yayoi',
    page_location: pageLocation,
    page_referrer: referrer
  });
  window.gtag('event', 'page_view', {
    send_to: measurementId, page_location: pageLocation,
    page_title: document.title, page_referrer: referrer
  });
  const loader = document.createElement('script');
  loader.async = true;
  loader.src = `https://www.googletagmanager.com/gtag/js?id=${measurementId}`;
  loader.onerror = () => { enabled = false; };
  enabled = true;
  document.head.append(loader);
})();
