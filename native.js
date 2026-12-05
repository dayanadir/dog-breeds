/*
 * Native-app glue. Does nothing on the website (no Capacitor runtime there).
 *
 *  • adds .is-native / .platform-ios|android on <html> for app-only CSS
 *  • Android back button: dispatches a cancelable "app:back" event; the app closes the open sheet /
 *    hides the revealed info and calls preventDefault(). Otherwise the app goes to the background
 *    (state is kept), which is the standard behaviour for a root screen.
 *  • flushes pending storage writes when the app goes to the background
 *  • blocks the browser-style long-press menu on images
 *
 * External links: Capacitor itself opens any URL outside the app origin in the system browser
 * (Bridge.launchIntent on Android, WebViewDelegationHandler on iOS) – keep "allowNavigation" empty.
 */
(function (global) {
  'use strict';
  const cap = global.Capacitor;
  if (!cap || typeof cap.isNativePlatform !== 'function' || !cap.isNativePlatform()) return;

  const html = document.documentElement;
  html.classList.add('is-native', 'platform-' + cap.getPlatform());

  const App = cap.Plugins && cap.Plugins.App;
  if (App && typeof App.addListener === 'function') {
    App.addListener('backButton', () => {
      const ev = new CustomEvent('app:back', { cancelable: true });
      global.dispatchEvent(ev);
      if (!ev.defaultPrevented && typeof App.minimizeApp === 'function') App.minimizeApp();
    });
    App.addListener('pause', () => { if (global.AppStorage) global.AppStorage.flush(); });
  }

  document.addEventListener('contextmenu', e => {
    if (e.target && e.target.tagName === 'IMG') e.preventDefault();
  });
})(window);
