import {startShell} from './shell.mjs';
import {createI18n} from './i18n.mjs';

const initialLocale = new URL(globalThis.location.href).searchParams.get('locale') ?? 'en';
startShell(document, {initialLocale}).then(shell => {
  globalThis.addEventListener('pagehide', event => {
    if (event.persisted) shell.freshness?.suspend();
    else shell.close?.();
  });
}).catch(() => {
  const status = document.querySelector('[data-client-status]');
  if (status) status.textContent = createI18n(undefined, initialLocale === 'ko' ? 'ko' : 'en').t('error.unavailable');
});
