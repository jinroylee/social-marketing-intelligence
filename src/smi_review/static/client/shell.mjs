import {createApi} from './api.mjs';
import {createI18n, applyLocale, errorText} from './i18n.mjs';
import {createFreshness} from './freshness.mjs';

// `initialLocale` is the page's ?locale= value or null; without it the bootstrap returns the saved actor locale.
export async function startShell(root, {api = null, initialLocale = null, pathname = globalThis.location?.pathname ?? '/',
  events = globalThis.window, location = globalThis.location, history = globalThis.history} = {}) {
  let token = null;
  api = api ?? createApi({csrf: () => token});
  const response = await api.read(initialLocale === null ? '/bootstrap' : `/bootstrap?locale=${encodeURIComponent(initialLocale)}`);
  const translator = createI18n(undefined, ['en', 'ko'].includes(initialLocale) ? initialLocale : 'en');
  const status = root.querySelector('[data-client-status]');
  if (response.kind !== 'read' || response.content_state !== 'source_free') {
    if (status) status.textContent = errorText(response.error, translator);
    return Object.freeze({available: false});
  }
  const data = response.data;
  if (!['en', 'ko'].includes(data.locale) || !Array.isArray(data.navigation) || !data.presentation) {
    if (status) status.textContent = translator.t('error.unavailable');
    return Object.freeze({available: false});
  }
  token = typeof data.csrf_token === 'string' ? data.csrf_token : null;
  const freshness = createFreshness({maxAgeMs: data.presentation.display_max_age_seconds * 1000,
    intervalMs: data.presentation.revalidation_interval_seconds * 1000, events});
  const unsubscribe = translator.subscribe(() => applyLocale(root, translator));
  translator.set(data.locale);
  const notice = root.querySelector('[data-locale-status]');
  const setNotice = unsaved => {
    if (!notice) return;
    if (unsaved) { notice.dataset.i18n = 'locale.unsaved'; notice.textContent = translator.t('locale.unsaved'); }
    else { notice.removeAttribute('data-i18n'); notice.textContent = ''; }
  };
  // One save in flight; a later switch is sent after it with the newest head. The page language never waits.
  let head = Number.isSafeInteger(data.locale_preference?.version) ? data.locale_preference.version : null;
  let saving = false, pending = null;
  async function save(locale) {
    pending = locale;
    if (saving) return;
    saving = true;
    while (pending !== null) {
      const next = pending;
      pending = null;
      const result = await api.request(api.command('/preferences/locale', {expectedHead: head, payload: {locale: next}}));
      if (result.kind === 'command' && Number.isSafeInteger(result.receipt?.version)) { head = result.receipt.version; setNotice(false); }
      else setNotice(true);
    }
    saving = false;
  }
  const cleanups = [];
  for (const button of root.querySelectorAll('[data-locale]')) {
    const change = () => {
      const locale = button.dataset.locale;
      translator.set(locale);
      if (location?.href && history?.replaceState) {
        const url = new URL(location.href);
        if (url.searchParams.has('locale')) { url.searchParams.set('locale', locale); history.replaceState(history.state, '', url.pathname + url.search + url.hash); }
      }
      save(locale);
    };
    button.addEventListener('click', change);
    cleanups.push(() => button.removeEventListener('click', change));
  }
  for (const destination of data.navigation) {
    const link = root.querySelector(`[data-destination="${destination.id}"]`);
    if (!link) continue;
    const active = destination.id === 'campaigns' && pathname === '/' || destination.prefixes.some(prefix => pathname.startsWith(prefix));
    if (active) link.setAttribute('aria-current', 'page');
    const navigate = () => events?.dispatchEvent(new Event('smi:navigation'));
    link.addEventListener('click', navigate);
    cleanups.push(() => link.removeEventListener('click', navigate));
  }
  if (status) { status.textContent = ''; status.removeAttribute('data-i18n'); }
  return Object.freeze({available: true, api, locale: translator, freshness, saving: () => saving,
    close() { unsubscribe(); cleanups.forEach(cleanup => cleanup()); freshness.close(); }});
}
