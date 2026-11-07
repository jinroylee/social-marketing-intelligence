import {createApi} from './api.mjs';
import {createI18n, applyLocale, errorText} from './i18n.mjs';
import {createFreshness} from './freshness.mjs';

export async function startShell(root, {api = createApi(), initialLocale = 'en', pathname = globalThis.location?.pathname ?? '/',
  events = globalThis.window} = {}) {
  const response = await api.read(`/bootstrap?locale=${encodeURIComponent(initialLocale)}`);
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
  const freshness = createFreshness({maxAgeMs: data.presentation.display_max_age_seconds * 1000,
    intervalMs: data.presentation.revalidation_interval_seconds * 1000, events});
  const unsubscribe = translator.subscribe(() => applyLocale(root, translator));
  translator.set(data.locale);
  const cleanups = [];
  for (const button of root.querySelectorAll('[data-locale]')) {
    const change = () => translator.set(button.dataset.locale);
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
  return Object.freeze({available: true, locale: translator, freshness,
    close() { unsubscribe(); cleanups.forEach(cleanup => cleanup()); freshness.close(); }});
}
