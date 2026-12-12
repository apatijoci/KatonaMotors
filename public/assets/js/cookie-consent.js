/*
 * Katona Motors – saját cookie-sáv.
 * A Flowappz cookie-consent script helyett fut, a Webflow-ból exportált
 * (flowappz-* attribútumos) HTML-t és stílusokat használja, külső
 * licenc- vagy API-hívás nélkül.
 *
 * A Google Analytics csak akkor töltődik be, ha a látogató elfogadta a
 * „Használati statisztikák” kategóriát.
 */
(function () {
  'use strict';

  var GA_ID = 'G-35R4CNDEZ0';
  var STORE_KEY = 'km_cookie_consent';
  var STORE_DAYS = 180;
  var CATEGORIES = ['analytics', 'marketing', 'personalization'];

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }

  /* ---------- tárolás ---------- */

  function readConsent() {
    var match = document.cookie.match(new RegExp('(?:^|; )' + STORE_KEY + '=([^;]*)'));
    if (!match) return null;
    try {
      var data = JSON.parse(decodeURIComponent(match[1]));
      var out = {};
      CATEGORIES.forEach(function (c) { out[c] = data[c] === true; });
      return out;
    } catch (e) {
      return null;
    }
  }

  function writeConsent(prefs) {
    var expires = new Date(Date.now() + STORE_DAYS * 864e5).toUTCString();
    document.cookie = STORE_KEY + '=' + encodeURIComponent(JSON.stringify(prefs)) +
      '; expires=' + expires + '; path=/; SameSite=Lax' +
      (location.protocol === 'https:' ? '; Secure' : '');
  }

  /* ---------- Google Analytics ---------- */

  var gaLoaded = false;

  function loadAnalytics() {
    if (gaLoaded) return;
    gaLoaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', GA_ID);
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(s);
  }

  function removeAnalyticsCookies() {
    // A GA a legfelső beállítható domainre írja a sütit (pl. .katonamotors.hu,
    // előnézeten .katonamotors.pages.dev), ezért minden szülődomainen törlünk.
    var hosts = [''];
    var parts = location.hostname.split('.');
    for (var i = 0; i < parts.length - 1; i++) {
      var domain = parts.slice(i).join('.');
      hosts.push(domain, '.' + domain);
    }
    document.cookie.split(';').forEach(function (c) {
      var name = c.split('=')[0].trim();
      if (!/^_ga(_|$)|^_gid$|^_gat/.test(name)) return;
      hosts.forEach(function (h) {
        document.cookie = name + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' +
          (h ? '; domain=' + h : '');
      });
    });
  }

  function applyConsent(prefs) {
    if (prefs.analytics) {
      window['ga-disable-' + GA_ID] = false;
      loadAnalytics();
    } else {
      window['ga-disable-' + GA_ID] = true;
      removeAnalyticsCookies();
    }
  }

  /* ---------- felület ---------- */

  function init() {
    var popup = $('[flowappz-cookie-popup="true"]');
    if (!popup) return;

    var settings = $('[flowappz-cookie-settings-wrapper="true"]');
    var sticky = $('[flowappz-cookie-consent-sticky-cookie-button="true"]');
    if (sticky) sticky.style.zIndex = '998'; // a tartalom fölé, a sáv (999) alá
    var checkboxes = $all('[flowappz-cookie-choice]');

    function show(el, display) {
      if (!el) return;
      el.classList.remove('flowappz-hide-popup');
      el.style.display = display;
    }
    function hide(el) {
      if (!el) return;
      el.style.display = 'none';
    }

    function setCheckbox(input, checked) {
      input.checked = checked;
      var label = input.closest('label');
      var fake = label && $('.w-checkbox-input--inputType-custom', label);
      if (fake) fake.classList.toggle('w--redirected-checked', checked);
    }

    function fillCheckboxes(prefs) {
      checkboxes.forEach(function (input) {
        setCheckbox(input, !!prefs[input.getAttribute('flowappz-cookie-choice')]);
      });
    }

    function readCheckboxes() {
      var prefs = {};
      CATEGORIES.forEach(function (c) { prefs[c] = false; });
      checkboxes.forEach(function (input) {
        prefs[input.getAttribute('flowappz-cookie-choice')] = input.checked;
      });
      return prefs;
    }

    function openSettings() {
      fillCheckboxes(readConsent() || {});
      show(settings, 'flex');
    }

    function closeSettings() {
      hide(settings);
    }

    function save(prefs) {
      writeConsent(prefs);
      applyConsent(prefs);
      hide(popup);
      closeSettings();
      show(sticky, 'block');
    }

    function acceptAll() {
      var prefs = {};
      CATEGORIES.forEach(function (c) { prefs[c] = true; });
      save(prefs);
    }

    /* A beállítópanel „Összes elfogadás” gombja az exportban close-settings
       parancsot kapott; a felirata szerint kezeljük. */
    function isAcceptAllButton(el) {
      return el.getAttribute('flowappz-cookie-command') === 'accept-all' ||
        !!el.closest('[class*="flowappz-cookie-settings-button-wrapper"]');
    }

    document.addEventListener('click', function (event) {
      var el = event.target.closest('[flowappz-cookie-command]');
      if (!el) return;
      var command = el.getAttribute('flowappz-cookie-command');
      if (command === 'preferance-toggler') return; // natív checkbox működés
      event.preventDefault();

      if (command === 'manage-settings') openSettings();
      else if (command === 'accept-selected') save(readCheckboxes());
      else if (command === 'accept-all') acceptAll();
      else if (command === 'close-settings') {
        if (isAcceptAllButton(el)) acceptAll();
        else closeSettings();
      }
    });

    // Kattintás a panel melletti sötét háttérre bezárja a beállításokat.
    if (settings) {
      settings.addEventListener('click', function (event) {
        if (event.target === settings) closeSettings();
      });
    }
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') closeSettings();
    });

    // A beállítópanel űrlapja ne küldjön semmit.
    $all('form', settings).forEach(function (form) {
      form.addEventListener('submit', function (event) { event.preventDefault(); });
    });

    // A Webflow saját kezelője is átbillenti az egyedi jelölőt; utána igazítjuk
    // a checkbox tényleges állapotához, hogy a kettő biztosan egyezzen.
    checkboxes.forEach(function (input) {
      input.addEventListener('change', function () {
        setTimeout(function () { setCheckbox(input, input.checked); }, 0);
      });
    });

    initAccordion(settings);

    var stored = readConsent();
    if (stored) {
      fillCheckboxes(stored);
      show(sticky, 'block');
    } else {
      hide(sticky);
      show(popup, '');
    }
  }

  function initAccordion(root) {
    if (!root) return;
    $all('[data-accordion-header]', root).forEach(function (header) {
      var wrapper = header.closest('[class*="flowappz-cookie-setting-content-wrapper"]');
      var content = wrapper && $('[data-accordion-content]', wrapper);
      if (!content) return;
      content.style.overflow = 'hidden';
      content.style.maxHeight = '0px';
      content.style.transition = 'max-height 0.25s ease';
      header.style.cursor = 'pointer';
      header.setAttribute('aria-expanded', 'false');
      header.addEventListener('click', function () {
        var open = header.getAttribute('aria-expanded') === 'true';
        header.setAttribute('aria-expanded', open ? 'false' : 'true');
        content.style.maxHeight = open ? '0px' : content.scrollHeight + 'px';
      });
    });
  }

  // A korábbi döntés alapján az Analytics a lehető legkorábban indul.
  var initial = readConsent();
  if (initial) applyConsent(initial);

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
