import {catalogs} from './catalogs.mjs';
import {ERROR, RETRY} from './registry.mjs';

// This is the actual finite protocol-to-message map, not a parallel completeness list.
export const ERROR_KEYS = Object.freeze({
  [ERROR.INVALID_REQUEST]: 'error.invalidRequest', [ERROR.CSRF_REQUIRED]: 'error.csrf', [ERROR.CONFLICT]: 'error.conflict',
  [ERROR.CONFIGURATION_REQUIRED]: 'error.configuration', [ERROR.UNAVAILABLE]: 'error.unavailable',
  [ERROR.NOT_FOUND]: 'error.unavailable', [ERROR.RESPONSE_TOO_LARGE]: 'error.unavailable',
});
export const RETRY_KEYS = Object.freeze({
  [RETRY.SAME_READ]: 'retry.same-read', [RETRY.EXACT_LOCAL_RESUME]: 'retry.exact-local-resume',
  [RETRY.NEW_HUMAN_REQUEST]: 'retry.new-human-request', [RETRY.OPERATOR_RECONCILIATION]: 'retry.operator-reconciliation',
  [RETRY.CONFIGURATION_REQUIRED]: 'retry.configuration-required', [RETRY.UNKNOWN_EXTERNAL_RESPONSE]: 'retry.unknown-external-response',
});

const placeholders = (text) => [...new Set([...text.matchAll(/\{([a-zA-Z][a-zA-Z0-9_]*)\}/g)].map(m => m[1]))].sort();
export function validateCatalogs(values, usedKeys = []) {
  if (!values || Object.keys(values).sort().join() !== 'en,ko') throw new Error('invalid_catalog');
  const keys = Object.keys(values.en).sort();
  if (keys.join() !== Object.keys(values.ko).sort().join()) throw new Error('incomplete_catalog');
  for (const key of keys) {
    for (const locale of ['en', 'ko']) {
      const value = values[locale][key];
      if (typeof value !== 'string' || !value.trim() || /[<>]/.test(value)) throw new Error('invalid_translation');
    }
    if (placeholders(values.en[key]).join() !== placeholders(values.ko[key]).join()) throw new Error('incomplete_placeholders');
  }
  for (const key of usedKeys) if (!Object.hasOwn(values.en, key)) throw new Error('unknown_message_key');
  return true;
}

export function createI18n(values = catalogs, initialLocale = 'en') {
  let locale = initialLocale;
  if (!['en', 'ko'].includes(locale)) throw new Error('invalid_locale');
  let valid = true;
  try { validateCatalogs(values); } catch { valid = false; }
  const listeners = new Set();
  const fallback = () => catalogs[locale]['error.unavailable'];
  return Object.freeze({
    get locale() { return locale; },
    t(key, params = {}) {
      if (!valid || !Object.hasOwn(values[locale], key)) return fallback();
      const text = values[locale][key];
      const names = placeholders(text);
      if (Object.keys(params).sort().join() !== [...new Set(names)].sort().join()) return fallback();
      return text.replace(/\{([a-zA-Z][a-zA-Z0-9_]*)\}/g, (_, name) => String(params[name]));
    },
    set(next) {
      if (!['en', 'ko'].includes(next)) throw new Error('invalid_locale');
      locale = next;
      for (const listener of listeners) listener(locale);
    },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  });
}

export function applyLocale(root, translator) {
  root.documentElement.lang = translator.locale;
  for (const element of root.querySelectorAll('[data-i18n]')) element.textContent = translator.t(element.dataset.i18n);
  for (const [marker, attribute] of [['label', 'aria-label'], ['title', 'title'], ['placeholder', 'placeholder']]) {
    for (const element of root.querySelectorAll(`[data-i18n-${marker}]`)) {
      element.setAttribute(attribute, translator.t(element.dataset[`i18n${marker[0].toUpperCase()}${marker.slice(1)}`]));
    }
  }
}

export function errorText(error, translator) {
  return translator.t(ERROR_KEYS[error?.code] ?? 'error.unavailable');
}
export function retryText(error, translator) {
  return translator.t(RETRY_KEYS[error?.retry_kind] ?? 'error.unavailable');
}
