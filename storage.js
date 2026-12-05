/*
 * AppStorage – one small persistence layer for the website and the native apps.
 *
 *  • Website (any browser): plain localStorage, exactly as before.
 *  • iOS / Android app (Capacitor): @capacitor/preferences (UserDefaults / SharedPreferences),
 *    which the OS does not evict like WebView localStorage and which survives restarts and app updates.
 *
 * The API is synchronous for reads (values are loaded into memory once, before the app starts)
 * so the app code stays simple:
 *
 *   AppStorage.init(['key-a', 'key-b']).then(start);
 *   AppStorage.getItem('key-a');            // string | null
 *   AppStorage.setItem('key-a', 'value');   // persisted in the background, writes are serialised
 *
 * Compatibility: in the app, a key that is missing from Preferences but present in the WebView's
 * localStorage (same storage environment) is imported once. Nothing is ever deleted from localStorage,
 * and website data is not assumed to reach the installed app (they are separate storage environments).
 * No network, no server, no accounts.
 */
(function (global) {
  'use strict';

  const cap = global.Capacitor;
  const isNative = !!(cap && typeof cap.isNativePlatform === 'function' && cap.isNativePlatform());
  // Capacitor injects native plugins into Capacitor.Plugins (no bundler needed)
  const Prefs = isNative && cap.Plugins && cap.Plugins.Preferences ? cap.Plugins.Preferences : null;
  const INIT_TIMEOUT_MS = 4000;

  function lsGet(key) { try { return global.localStorage.getItem(key); } catch (e) { return null; } }
  function lsSet(key, value) { try { global.localStorage.setItem(key, value); } catch (e) { /* quota / private mode */ } }
  function lsRemove(key) { try { global.localStorage.removeItem(key); } catch (e) {} }

  const cache = new Map();          // native: key → value (strings)
  let useNative = !!Prefs;          // switches to localStorage if Preferences turns out to be unusable
  let initPromise = null;

  // ---- serialised, coalesced background writes to Preferences ----
  const pending = new Map();        // key → value | null (null = remove)
  let chain = Promise.resolve();
  let scheduled = false;
  function scheduleFlush() {
    if (scheduled) return chain;
    scheduled = true;
    chain = chain.then(async () => {
      scheduled = false;
      const batch = [...pending]; pending.clear();
      for (const [key, value] of batch) {
        try {
          if (value === null) await Prefs.remove({ key });
          else await Prefs.set({ key, value });
        } catch (e) {
          console.warn('[AppStorage] Preferences write failed, kept in localStorage', key, e);
        }
      }
    });
    return chain;
  }

  function withTimeout(promise, ms) {
    return Promise.race([promise, new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), ms))]);
  }

  async function loadNative(keys) {
    for (const key of keys) {
      const res = await Prefs.get({ key });
      let value = res && typeof res.value === 'string' ? res.value : null;
      if (value === null) {
        // one-time import of data that already exists in this app's WebView localStorage (never deleted there)
        const legacy = lsGet(key);
        if (legacy !== null) { value = legacy; await Prefs.set({ key, value }); }
      }
      if (value !== null) cache.set(key, value);
    }
  }

  const AppStorage = {
    /** true when running inside the iOS/Android app and Preferences is in use */
    get isNative() { return useNative; },
    platform: isNative && typeof cap.getPlatform === 'function' ? cap.getPlatform() : 'web',

    /** Load the given keys before the app starts. Always resolves (falls back to localStorage on error). */
    init(keys) {
      if (initPromise) return initPromise;
      if (!useNative) return (initPromise = Promise.resolve());
      initPromise = withTimeout(loadNative(keys || []), INIT_TIMEOUT_MS).catch(err => {
        console.warn('[AppStorage] Preferences unavailable, using localStorage', err);
        useNative = false;
      });
      return initPromise;
    },

    getItem(key) {
      if (!useNative) return lsGet(key);
      return cache.has(key) ? cache.get(key) : lsGet(key);
    },

    setItem(key, value) {
      value = String(value);
      lsSet(key, value);              // mirror (web store; harmless fallback in the app)
      if (!useNative) return;
      if (cache.get(key) === value) return;
      cache.set(key, value);
      pending.set(key, value);
      scheduleFlush();
    },

    removeItem(key) {
      lsRemove(key);
      if (!useNative) return;
      cache.delete(key);
      pending.set(key, null);
      scheduleFlush();
    },

    /** Resolves when every queued write has reached native storage. */
    flush() { return useNative && pending.size ? scheduleFlush() : chain; }
  };

  global.AppStorage = AppStorage;
})(window);
